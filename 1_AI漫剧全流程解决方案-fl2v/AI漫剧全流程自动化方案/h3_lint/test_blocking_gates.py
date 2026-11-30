#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""站位契约回归测试（最小 fixture，自包含，不依赖 ComfyUI / Pillow）。

覆盖 2026-11-30「人物站位经常不对」修复的 10 个回归点：

  1. blocking 契约解析：格式正确时解析出角色 + 画面位置 + 景深
  2. blocking 格式错误（非空但解析不出）→ 报 ERROR，不静默放过
  3. blocking 位置冲突（两人同占 LEFT）→ 报 ERROR
  4. 跨镜左右跳变 → 报 ERROR
  5. 跨镜站位稳定 → 不报 ERROR
  6. 双人镜判定：场景/道具板 Subject 不被误判成角色（单人镜不误伤）
  7. 出图 prompt 注入 [2 站位] 段，且左右写死
  8. 出图 prompt 无 blocking 时不注入空段（不产出空标签）
  9. 门禁：合法 CSV → PASS；缺 blocking 的双人镜 → FAIL（非 WARN）
 10. 站位底图 PNG 生成：产出真实 PNG 且尺寸正确

用法：python test_blocking_gates.py
退出码：0 = 全部通过；1 = 有失败。
"""
from __future__ import annotations

import csv
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent
sys.path.insert(0, str(PLAN))

import blocking as bk                    # noqa: E402
from frames_common import compose_prompt  # noqa: E402

CHECKS: list[tuple[str, bool, str]] = []


def record(name: str, ok: bool, detail: str = "") -> None:
    CHECKS.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  {detail}" if detail else ""))


VALID = "LUCHEN frame LEFT foreground; SUWAN frame RIGHT midground"


def main() -> int:
    print("=" * 60)
    print("站位契约回归测试")
    print("=" * 60)

    # 1) 解析
    items = bk.parse_blocking(VALID)
    record("1. blocking 解析出角色+位置+景深",
           len(items) == 2 and items[0].horiz == "LEFT" and items[0].depth == "foreground"
           and items[1].horiz == "RIGHT" and items[1].depth == "midground",
           str(items))

    # 2) 格式错误
    errs = bk.blocking_syntax_errors("两人面对面站着", "S001")
    record("2. 非空但无法解析 → 报 ERROR", len(errs) == 1, errs[0][:60] if errs else "无错误")

    # 3) 位置冲突
    errs = bk.blocking_syntax_errors("A frame LEFT foreground; B frame LEFT midground", "S002")
    record("3. 两人同占 LEFT → 报 ERROR",
           any("占用" in e for e in errs), errs[0][:60] if errs else "无错误")

    # 4) 跨镜跳变
    rows_jump = [
        {"shot_id": "S001", "continuity_group": "G01",
         "blocking": "A frame LEFT foreground; B frame RIGHT midground"},
        {"shot_id": "S002", "continuity_group": "G01",
         "blocking": "A frame RIGHT foreground; B frame LEFT midground"},
    ]
    jumps = bk.cross_shot_jumps(rows_jump)
    record("4. 跨镜左右跳变 → 报 ERROR", len(jumps) == 2, jumps[0][:70] if jumps else "无错误")

    # 5) 跨镜稳定
    rows_ok = [
        {"shot_id": "S001", "continuity_group": "G01",
         "blocking": "A frame LEFT foreground; B frame RIGHT midground"},
        {"shot_id": "S002", "continuity_group": "G01",
         "blocking": "A frame LEFT midground; B frame RIGHT foreground"},
    ]
    record("5. 跨镜站位稳定 → 不报 ERROR", len(bk.cross_shot_jumps(rows_ok)) == 0)

    # 6) 双人镜判定：场景/参考板 Subject 不算角色
    row_solo = {
        "shot_id": "S001",
        "subject_definitions": (
            "<Picture 1> is the opening composition anchor of [Shot 1].\n"
            "<Subject 1> is the swordsman\n"
            "<Subject 2> is the night bamboo grove\n"
            "<Subject 3> is the costume master reference\n"
        ),
        "summary": "<Subject 1> pours wine alone in <Subject 2>",
        "detailed_description": "a lone figure",
        "blocking": "",
    }
    row_duo = dict(row_solo)
    row_duo["subject_definitions"] = (
        "<Subject 1> is the qin player\n<Subject 2> is the xiao player\n"
        "<Subject 3> is the night lake in a small boat\n"
    )
    row_duo["summary"] = "<Subject 1> and <Subject 2> finish one piece together"
    record("6. 单人镜不误判为双人镜",
           bk.needs_blocking(row_solo) is False and bk.needs_blocking(row_duo) is True,
           f"solo={bk.needs_blocking(row_solo)} duo={bk.needs_blocking(row_duo)}")

    # 7) 出图 prompt 注入站位段
    inputs = {"style_sentence": "wuxia ink wash",
              "shots": {"S002": {"identity_block": "A, 28yo, white robe",
                                "frozen_keyframe": "two figures face each other"}}}
    errs: list[str] = []
    p = compose_prompt(inputs, "S002", errs, VALID)
    has_seg = "[2 站位]" in (p or "")
    has_left = "LEFT" in (p or "") and "RIGHT" in (p or "")
    record("7. 出图 prompt 注入 [2 站位] 且左右写死", has_seg and has_left,
           (p or "").split("[2 站位]")[-1][:60].replace("\n", " "))

    # 8) 无 blocking 不产出空段
    errs2: list[str] = []
    p2 = compose_prompt(inputs, "S002", errs2, "")
    record("8. 无 blocking 不产出空 [2 站位] 段", "[2 站位]" not in (p2 or ""))

    # 9) 门禁端到端
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        good = tdp / "good.csv"
        fields = ["shot_id", "continuity_group", "length_frames", "duration_sec",
                  "frame_key", "ref_role_sheet", "ref_scene_plate", "ref_costume_pair",
                  "ref_voice", "subject_definitions", "summary", "retention_analysis",
                  "detailed_description", "blocking", "overall_soundscape",
                  "non_diegetic_music", "audio_tag", "negative_prompt", "seed", "qc_status"]
        with good.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerow({
                "shot_id": "S002", "continuity_group": "G01", "length_frames": "102",
                "duration_sec": "4.25", "frame_key": "EP/frames/a.png",
                "ref_role_sheet": "EP/chars/a.png", "ref_scene_plate": "EP/scenes/a.png",
                "ref_costume_pair": "EP/props/a.png", "ref_voice": "EP/voices/a.wav",
                "subject_definitions": "<Subject 1> is the qin player\n<Subject 2> is the xiao player\n<Subject 3> is the lake",
                "summary": "<Subject 1> and <Subject 2> talk",
                "retention_analysis": "kept", "detailed_description": "two people face each other",
                "blocking": VALID, "overall_soundscape": "N/A", "non_diegetic_music": "N/A",
                "audio_tag": "none", "negative_prompt": "text", "seed": "42", "qc_status": "",
            })
        r = subprocess.run([sys.executable, str(HERE / "check_blocking.py"), str(good)],
                           capture_output=True, text=True)
        record("9a. 合法 CSV → 门禁 PASS", r.returncode == 0,
               (r.stdout.strip().splitlines() or [""])[-1][:60])

        bad = tdp / "bad.csv"
        rows = list(csv.DictReader(good.open("r", encoding="utf-8-sig", newline="")))
        rows[0]["blocking"] = ""
        with bad.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        r2 = subprocess.run([sys.executable, str(HERE / "check_blocking.py"), str(bad)],
                            capture_output=True, text=True)
        record("9b. 双人镜缺 blocking → 门禁 FAIL（非 WARN）", r2.returncode == 1,
               f"rc={r2.returncode}")

    # 10) 站位底图 PNG
    with tempfile.TemporaryDirectory() as td:
        png = Path(td) / "BLOCK-S002.png"
        from blocking_baseplate import draw_baseplate, write_png
        canvas = draw_baseplate(bk.parse_blocking(VALID))
        write_png(png, canvas)
        head = png.read_bytes()[:8]
        record("10. 站位底图生成真实 PNG",
               head == b"\x89PNG\r\n\x1a\n" and png.stat().st_size > 1000,
               f"{png.stat().st_size} bytes")

    print()
    passed = sum(1 for _, ok, _ in CHECKS if ok)
    print("=" * 60)
    print(f"汇总：{passed}/{len(CHECKS)} 通过")
    if passed == len(CHECKS):
        print("=== PASS：站位契约全部回归点通过 ===")
    else:
        print("=== FAIL：存在未通过的回归点 ===")
    return 0 if passed == len(CHECKS) else 1


if __name__ == "__main__":
    sys.exit(main())
