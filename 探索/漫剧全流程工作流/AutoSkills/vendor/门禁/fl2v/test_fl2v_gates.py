#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fl2v 门禁回归测试（最小 fixture，自包含，不依赖 ComfyUI）。

覆盖 2026-11-30 全量优化的 6 个回归点：
  1. check_fl2v_timeline.py 对合法产物 PASS
  2. 对结构破损产物 FAIL（timelineMode / taskType / 首帧路径 / 帧网格 / 尺寸 / 槽位）
  3. check_prompt_content.py --route fl2v 与默认 r2v 口径不同（fl2v 不查 Picture2）
  4. 镜号安全化：S006B / S006-B 不再与主镜 S006 撞名，门禁能识别字母后缀
  5. --official-prompt 生成官方三段式，门禁兼容
  6. is_valid_video 对不存在文件返回 False（ffprobe 回退边界）

用法：python test_fl2v_gates.py
退出码：0 = 全部通过；1 = 有失败。
"""
from __future__ import annotations
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent
sys.path.insert(0, str(PLAN))

import csv_to_timeline as ct          # noqa: E402
import render_submit as rs            # noqa: E402
from check_prompt_content import shot_num  # noqa: E402

TASK = "fl2v — 首尾帧生视频(First-Last Frame)"
CHECKS: list[tuple[str, bool, str]] = []


def record(name: str, ok: bool, detail: str = "") -> None:
    CHECKS.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  {detail}" if detail else ""))


def valid_td() -> dict:
    return {
        "timelineMode": "fl2v", "frameRate": 24.0,
        "width": 960, "height": 544, "totalFrames": 124,
        "global": {"taskType": TASK, "prompt": "first-frame lock",
                   "sourceWidth": 960, "sourceHeight": 544, "refAudios": []},
        "output": {"width": 960, "height": 544},
        "segments": [{
            "id": "seg_001", "start": 0, "length": 124, "frameCount": 124,
            "durationSec": 5.167, "taskType": TASK,
            "prompt": "[Shot 4] Jiang Chi stands and glances at her.\nAudio: none",
            "negativePrompt": "text, watermark",
            "genImage": {"imageFile": "EP001/frames/a.png"},
            "refs": [{"index": 0, "imageFile": "EP001/frames/a.png"}],
            "refAudios": [], "refVideos": [],
        }],
    }


def broken_td() -> dict:
    td = valid_td()
    td["timelineMode"] = "prompt_batch"
    td["global"]["taskType"] = "r2v — 参考主体生视频(Reference to Video)"
    td["width"], td["height"] = 1000, 500
    s = td["segments"][0]
    s["length"] = s["frameCount"] = 145
    s["taskType"] = ""
    s["genImage"]["imageFile"] = "D:/a.png"
    s["refs"].append({"index": 1, "imageFile": "EP001/chars/sheet.png"})
    s["refAudios"] = [{"index": 0, "audioFile": "x.wav"}]
    s["prompt"] = ""
    return td


def make_workflow(path: Path, td: dict) -> None:
    doc = {"nodes": [{
        "id": 5, "type": "MiniMaxH3Director",
        "widgets_values": ["", "", "", 1.0, 42, "", 24.0, 960, 544, "", 124,
                           json.dumps(td, ensure_ascii=False)],
    }]}
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def make_csv(path: Path) -> None:
    base = {
        "shot_id": "", "continuity_group": "G01", "length_frames": "124",
        "duration_sec": "5.167", "frame_key": "EP001/frames/a.png",
        "ref_role_sheet": "EP001/chars/sheet.png",
        "ref_scene_plate": "EP001/scenes/plate.png",
        "ref_costume_pair": "EP001/props/pair.png",
        "ref_voice": "EP001/voices/REF.wav",
        "subject_definitions": ("<Picture 1> is the opening composition of this shot；"
            "<Picture 2> is Jiang Chi, a 29-year-old East Asian man with short tousled "
            "black hair, white tee under a light-grey school jacket, standing still"),
        "summary": "He answers without looking at her",
        "retention_analysis": "<Picture 1> fully preserved - opening framing and light direction",
        "detailed_description": ("[Shot 4] Over her blurred shoulder, Jiang Chi stands with "
            "his weight on his back foot, glances at her, says 「让了。」 then moves his "
            "eyes to the window"),
        "overall_soundscape": "A short low answer；a light rustle of the bag",
        "non_diegetic_music": "N/A", "audio_tag": "reference",
        "negative_prompt": "text, subtitles, watermark",
        "seed": "42", "qc_status": "通过",
    }
    row2 = dict(base)
    row2.update({
        "shot_id": "S006B", "frame_key": "EP001/frames/b.png",
        "subject_definitions": "<Picture 1> opening；<Picture 2> identical to above",
        "summary": "She passes in front of him without speaking",
        "detailed_description": ("[Shot 6] She passes in front of him；his shoulder turns "
            "a few degrees to follow；the plastic bag swings once；no dialogue；lips closed"),
        "audio_tag": "none",
    })
    rows = [dict(base, shot_id="S004"), row2]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(base.keys()))
        w.writeheader()
        w.writerows(rows)


def run(script: Path, *args: str) -> tuple[int, str]:
    r = subprocess.run([sys.executable, str(script), *map(str, args)],
                       capture_output=True, text=True, timeout=120)
    return r.returncode, (r.stdout + r.stderr)


def main() -> int:
    print("fl2v 门禁回归测试")
    with tempfile.TemporaryDirectory(prefix="fl2v_regress_") as td:
        tmp = Path(td)
        valid = tmp / "valid.json"
        broken = tmp / "broken.json"
        csv_path = tmp / "shotlist.csv"
        make_workflow(valid, valid_td())
        make_workflow(broken, broken_td())
        make_csv(csv_path)

        print("\n[1] check_fl2v_timeline 结构门禁")
        rc, _ = run(HERE / "check_fl2v_timeline.py", valid)
        record("合法产物 PASS", rc == 0)
        rc, out = run(HERE / "check_fl2v_timeline.py", broken)
        n_err = out.count("  - ")
        record("破损产物 FAIL（多项错误）", rc == 1 and n_err >= 5, f"errors={n_err}")

        print("\n[2] check_prompt_content --route")
        rc, out = run(HERE / "check_prompt_content.py", csv_path, "--route", "fl2v")
        record("fl2v 口径 PASS（不查 Picture2）", rc == 0 and "FRAME" in out)
        rc, out = run(HERE / "check_prompt_content.py", csv_path)
        record("r2v 口径仍查 Picture2", rc == 0 and "PIC2" in out)

        print("\n[3] 镜号安全化")
        keys = [ct.safe_shot_key(s) for s in ("S006", "S006B", "S006-B")]
        record("S006B / S006-B 归一为 006B 且不撞 S006",
               keys == ["006", "006B", "006B"], str(keys))
        parsed = [rs.shot_key_from_name(s) for s in ("SHOT-006", "SHOT-006B", "SHOT-S006B")]
        record("render_submit 解析与装配器同规则",
               parsed == ["006", "006B", "006B"], str(parsed))
        record("门禁识别带字母后缀镜号", shot_num("S006B") == 6)

        print("\n[4] 官方三段式提示词")
        row = {"shot_id": "S004", "length_frames": "124", "duration_sec": "5.167",
               "detailed_description": "[Shot 4] Jiang Chi stands and glances at her",
               "overall_soundscape": "A low answer", "non_diegetic_music": "N/A"}
        p = ct.build_prompt(row, fl2v=True, official_prompt=True)
        ok = (p.startswith("For the target video, at 0.00 seconds")
              and "integrated_multimodal_description: [Shot 4] Jiang" in p
              and "overall_soundscape:" in p and "non_diegetic_music:" in p
              and "[Shot 4] [Shot 4]" not in p)
        record("I2VA 对齐句 + 三段式 + 无重复镜次", ok)

        print("\n[5] ffprobe 回退边界")
        record("不存在文件判为无效成片",
               rs.is_valid_video(tmp / "no-such.mp4") is False)

    fails = [n for n, ok, _ in CHECKS if not ok]
    print("\n" + "=" * 60)
    print(f"汇总：{len(CHECKS) - len(fails)}/{len(CHECKS)} 通过")
    if fails:
        print("失败项：" + ", ".join(fails))
        return 1
    print("=== PASS：fl2v 全量优化回归点全部通过 ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
