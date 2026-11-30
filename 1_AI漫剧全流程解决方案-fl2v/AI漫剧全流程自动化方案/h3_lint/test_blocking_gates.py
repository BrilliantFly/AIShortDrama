#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""站位契约回归测试（最小 fixture，自包含，不依赖 ComfyUI / Pillow）。

覆盖 2026-11-30「人物站位经常不对」修复（v1）的 10 个回归点，
以及同日 v2「多→单切换时人物相对场景的位置、方向也会变」修复的 10 个回归点。

v1 回归点：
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

v2 回归点（治「多→单切换时位置与方向也变」）：
  11. v2 契约解析：facing / anchor 字段正确读出
  12. v1 老格式仍可解析（向后兼容，不破坏已有 CSV）
  13. 出图 prompt 的 [2 站位] 段含朝向与场景地标
  14. 出图 prompt 约束段含「方向锁定」与「位置锁定」两句
  15. **单人镜不再豁免**：单人物镜缺站位契约 → 报 ERROR
  16. **多→单切镜继承**：单人镜缺 facing → 报 ERROR
  17. **多→单切镜继承**：单人镜缺 anchor → 报 ERROR
  18. **地标跳变**：同一角色相邻两镜 anchor 不同 → 报 ERROR
  19. **朝向跳变**：同一角色相邻两镜 facing 不同 → 报 ERROR
  20. 继承一致（facing/anchor 都承接）→ 不报 ERROR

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
VALID_V2 = ("LUCHEN frame LEFT foreground facing RIGHT anchor BOAT_BOW; "
            "SUWAN frame RIGHT midground facing LEFT anchor BOAT_STERN")

DUO_SUBJ = ("<Subject 1> is the qin player\n"
             "<Subject 2> is the xiao player\n"
             "<Subject 3> is the night lake in a small boat")
SOLO_SUBJ = ("<Subject 1> is the qin player\n"
             "<Subject 2> is the night lake in a small boat")


def _row(sid: str, blocking: str, subjects: str, group: str = "G01") -> dict:
    return {
        "shot_id": sid, "continuity_group": group, "blocking": blocking,
        "subject_definitions": subjects,
        "summary": "", "detailed_description": "",
    }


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
        _row("S001", "A frame LEFT foreground; B frame RIGHT midground", DUO_SUBJ),
        _row("S002", "A frame RIGHT foreground; B frame LEFT midground", DUO_SUBJ),
    ]
    jumps = bk.cross_shot_jumps(rows_jump)
    record("4. 跨镜左右跳变 → 报 ERROR", len(jumps) == 2, jumps[0][:70] if jumps else "无错误")

    # 5) 跨镜稳定
    rows_ok = [
        _row("S001", "A frame LEFT foreground; B frame RIGHT midground", DUO_SUBJ),
        _row("S002", "A frame LEFT midground; B frame RIGHT foreground", DUO_SUBJ),
    ]
    record("5. 跨镜站位稳定 → 不报 ERROR", len(bk.cross_shot_jumps(rows_ok)) == 0)

    # 6) 角色判定：场景/参考板 Subject 不被误判成角色
    # v2 语义变更：单人镜**也**要求写站位契约（不再豁免），
    # 所以 needs_blocking 对单人镜返回 True 是正确的新行为。
    # 这里改为验证"角色识别"本身没被污染——用 shot_roster 看识别出几个人。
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
    solo_roster = bk.shot_roster(row_solo)
    duo_roster = bk.shot_roster(row_duo)
    record("6. 场景/道具板 Subject 不被误判成角色",
           solo_roster == ["<Subject 1>"] and len(duo_roster) == 2,
           f"solo={solo_roster} duo={duo_roster}")

    # 6b) **专有名词人物**识别（EP001 同学会 CSV 写法）+ "the" 不误命中 "he"
    named = bk.subject_is_character("Jiang Chi in <Picture 2>：flat brow bones")
    scene_named = bk.subject_is_character("the third-floor corridor in <Picture 3>")
    the_grove = bk.subject_is_character("the night bamboo grove")
    record("6b. 专有名词人物被识别；'the' 不误命中 'he'",
           named is True and scene_named is False and the_grove is False,
           f"named={named} scene={scene_named} grove={the_grove}")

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

    # ================= v2 回归点 =================
    print("-" * 60)
    print("v2：多→单切镜继承（位置/方向）")

    # 11) v2 契约解析
    it2 = bk.parse_blocking(VALID_V2)
    record("11. v2 解析出 facing 与 anchor",
           len(it2) == 2
           and it2[0].facing == "RIGHT" and it2[0].anchor == "BOAT_BOW"
           and it2[1].facing == "LEFT" and it2[1].anchor == "BOAT_STERN",
           str(it2[0]) if it2 else "无")

    # 12) 向后兼容
    it1 = bk.parse_blocking(VALID)
    record("12. v1 老格式仍可解析（向后兼容）",
           len(it1) == 2 and all(b.facing == "" and b.anchor == "" for b in it1))

    # 13) prompt 含朝向与地标
    errs3: list[str] = []
    pv2 = compose_prompt(inputs, "S002", errs3, VALID_V2)
    seg = (pv2 or "").split("[2 站位]")[-1]
    has_facing = "turned toward" in seg or "facing the camera" in seg
    has_anchor = "positioned beside" in seg
    record("13. [2 站位] 段含朝向与场景地标", has_facing and has_anchor,
           seg.replace("\n", " ")[:70])

    # 14) 约束段含方向锁定与位置锁定
    has_dir = "facing direction exactly as stated" in (pv2 or "")
    has_anc = "beside the scene landmark stated" in (pv2 or "")
    record("14. 约束段含方向锁定 + 位置锁定", has_dir and has_anc)

    # 15) 单人镜不再豁免
    solo_no_blocking = _row("S010", "", SOLO_SUBJ)
    record("15. 单人镜不再豁免（缺契约 → 需写）",
           bk.needs_blocking(solo_no_blocking) is True)

    # 16) 多→单切镜缺 facing → ERROR
    rows_nofacing = [
        _row("S001", "<Subject 1> frame LEFT foreground facing RIGHT anchor BOAT_BOW; "
                     "<Subject 2> frame RIGHT midground facing LEFT anchor BOAT_STERN",
             DUO_SUBJ),
        _row("S002", "<Subject 1> frame CENTER foreground anchor BOAT_BOW", SOLO_SUBJ),
    ]
    errs16 = bk.cut_inheritance_errors(rows_nofacing)
    record("16. 多→单切镜缺 facing → 报 ERROR",
           any("facing" in e for e in errs16),
           errs16[0][:70] if errs16 else "无错误")

    # 17) 多→单切镜缺 anchor → ERROR
    rows_noanchor = [
        _row("S001", "<Subject 1> frame LEFT foreground facing RIGHT anchor BOAT_BOW; "
                     "<Subject 2> frame RIGHT midground facing LEFT anchor BOAT_STERN",
             DUO_SUBJ),
        _row("S002", "<Subject 1> frame CENTER foreground facing RIGHT", SOLO_SUBJ),
    ]
    errs17 = bk.cut_inheritance_errors(rows_noanchor)
    record("17. 多→单切镜缺 anchor → 报 ERROR",
           any("anchor" in e for e in errs17),
           errs17[0][:70] if errs17 else "无错误")

    # 18) 地标跳变 → ERROR
    rows_anchordrift = [
        _row("S001", "<Subject 1> frame LEFT foreground facing RIGHT anchor BOAT_BOW", SOLO_SUBJ),
        _row("S002", "<Subject 1> frame CENTER foreground facing RIGHT anchor BAMBOO_CLEARING",
             SOLO_SUBJ),
    ]
    errs18 = bk.cut_inheritance_errors(rows_anchordrift)
    record("18. 地标跳变（BOAT_BOW→BAMBOO_CLEARING）→ 报 ERROR",
           any("地标" in e for e in errs18),
           errs18[0][:70] if errs18 else "无错误")

    # 19) 朝向跳变 → ERROR
    rows_facingdrift = [
        _row("S001", "<Subject 1> frame LEFT foreground facing RIGHT anchor BOAT_BOW", SOLO_SUBJ),
        _row("S002", "<Subject 1> frame CENTER foreground facing LEFT anchor BOAT_BOW",
             SOLO_SUBJ),
    ]
    errs19 = bk.cut_inheritance_errors(rows_facingdrift)
    record("19. 朝向跳变（RIGHT→LEFT）→ 报 ERROR",
           any("朝向" in e for e in errs19),
           errs19[0][:70] if errs19 else "无错误")

    # 20) 继承一致 → 不报 ERROR
    rows_consistent = [
        _row("S001", "<Subject 1> frame LEFT foreground facing RIGHT anchor BOAT_BOW; "
                     "<Subject 2> frame RIGHT midground facing LEFT anchor BOAT_STERN",
             DUO_SUBJ),
        _row("S002", "<Subject 1> frame CENTER foreground facing RIGHT anchor BOAT_BOW",
             SOLO_SUBJ),
    ]
    errs20 = bk.cut_inheritance_errors(rows_consistent)
    record("20. 继承一致（facing/anchor 都承接）→ 不报 ERROR",
           len(errs20) == 0, errs20[0][:70] if errs20 else "")

    # 21) 单人物镜缺 anchor → ERROR（solo_missing_anchor）
    errs21 = bk.solo_missing_anchor([
        _row("S010", "<Subject 1> frame CENTER foreground facing CAMERA", SOLO_SUBJ),
    ])
    record("21. 单人物镜缺 anchor → 报 ERROR",
           any("anchor" in e for e in errs21),
           errs21[0][:70] if errs21 else "无错误")

    # 22) 门禁端到端：单人物镜缺契约 → FAIL
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        fields = ["shot_id", "continuity_group", "length_frames", "duration_sec",
                  "frame_key", "ref_role_sheet", "ref_scene_plate", "ref_costume_pair",
                  "ref_voice", "subject_definitions", "summary", "retention_analysis",
                  "detailed_description", "blocking", "overall_soundscape",
                  "non_diegetic_music", "audio_tag", "negative_prompt", "seed", "qc_status"]
        solo_csv = tdp / "solo.csv"
        with solo_csv.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerow({
                "shot_id": "S010", "continuity_group": "G01", "length_frames": "102",
                "duration_sec": "4.25", "frame_key": "EP/frames/s.png",
                "ref_role_sheet": "EP/chars/a.png", "ref_scene_plate": "EP/scenes/a.png",
                "ref_costume_pair": "EP/props/a.png", "ref_voice": "EP/voices/a.wav",
                "subject_definitions": "<Subject 1> is the qin player\n<Subject 2> is the lake",
                "summary": "<Subject 1> plays alone",
                "retention_analysis": "kept", "detailed_description": "a lone figure plays",
                "blocking": "", "overall_soundscape": "N/A", "non_diegetic_music": "N/A",
                "audio_tag": "none", "negative_prompt": "text", "seed": "42", "qc_status": "",
            })
        r3 = subprocess.run([sys.executable, str(HERE / "check_blocking.py"), str(solo_csv)],
                            capture_output=True, text=True)
        record("22. 门禁：单人物镜缺契约 → FAIL（非 WARN）", r3.returncode == 1,
               f"rc={r3.returncode}")

    # 23) **换场景不误报**：同组内换了场景 → 位置/朝向本就该重设，不报跳变
    #     （实测一个 continuity_group 内可跨 GROVE/LAKE/CLIFF/TRAIL 四个场景，
    #      不加场景限定会大量误报）
    def _sc_row(sid, blocking, plate):
        r = _row(sid, blocking, SOLO_SUBJ)
        r["ref_scene_plate"] = plate
        return r

    rows_scenechange = [
        _sc_row("S001", "<Subject 1> frame LEFT foreground facing RIGHT anchor BOAT_BOW",
                "EP/scenes/LAKE.png"),
        _sc_row("S002", "<Subject 1> frame RIGHT foreground facing LEFT anchor STONE_TERRACE",
                "EP/scenes/CLIFF.png"),
    ]
    errs23 = bk.cut_inheritance_errors(rows_scenechange)
    record("23. 换场景 → 不报跳变误报（场景板不同即重设）",
           len(errs23) == 0, errs23[0][:70] if errs23 else "")

    # 24) 同场景内位置互换 → 仍要报（左右跳变门禁的跨场景豁免不误伤）
    rows_samescene = [
        _sc_row("S001", "<Subject 1> frame LEFT foreground facing RIGHT anchor BOAT_BOW",
                "EP/scenes/CLIFF.png"),
        _sc_row("S002", "<Subject 1> frame RIGHT foreground facing RIGHT anchor BOAT_BOW",
                "EP/scenes/CLIFF.png"),
    ]
    errs24 = bk.cross_shot_jumps(rows_samescene)
    record("24. 同场景内位置互换 → 仍报跳变",
           len(errs24) >= 1, errs24[0][:70] if errs24 else "无错误")

    # 25) 跨场景位置互换 → 左右跳变门禁同样豁免（不误报）
    errs25 = bk.cross_shot_jumps(rows_scenechange)
    record("25. 跨场景位置互换 → 左右跳变门禁豁免",
           len(errs25) == 0, errs25[0][:70] if errs25 else "")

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
