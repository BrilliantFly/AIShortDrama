#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V2 全批：用导演台清单 v2 的纯 prompt（节拍词+C12-b）全批生成 35 镜。

与 gen_video_v2_trial.py 的区别：
  - 前缀独立为 <sid>-EP002-V2ALL-12step-576x1024，不覆盖 V2PACE 试跑 / v1 / C12B
  - 不带 --only 时跑全部 35 镜（按 S101..S135 顺序）；进度文件独立
  - API 组装逻辑完全复用 v2_trial.build_one（保证与试跑同一份 prompt/锚点）

用法：
  python gen_video_v2_all.py --dryrun
  python gen_video_v2_all.py --only S106,S120        # 单镜补跑
  python gen_video_v2_all.py                          # 全批 35 镜
  python gen_video_v2_all.py --force                  # 强制重跑（忽略已有产物）
"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_video_v2_trial as v2t
import render_submit as rs

OUT = v2t.OUT
VIDEO_OUT = v2t.VIDEO_OUT
PROGRESS = OUT / "V2全批进度.json"
PREFIX_TAG = "V2ALL"


def prefix(sid):
    return f"{sid}-EP002-{PREFIX_TAG}-12step-576x1024"


# build_one 内部写死调用 v2t.prefix()，monkey-patch 为 V2ALL 前缀，避免覆盖 V2PACE 试跑
v2t.prefix = prefix


def output_exists(sid):
    if not VIDEO_OUT.exists():
        return False
    return any(f.name.startswith(prefix(sid)) and f.suffix.lower() == ".mp4"
               for f in VIDEO_OUT.iterdir())


def load_progress():
    if PROGRESS.exists():
        try:
            return json.loads(PROGRESS.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"route": PREFIX_TAG, "started_at": time.strftime("%Y-%m-%d %H:%M:%S"), "shots": {}}


def save_progress(p):
    p["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    PROGRESS.write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="V2 全批：导演台 v2 纯 prompt + fl2v，独立前缀 V2ALL")
    ap.add_argument("--dryrun", action="store_true")
    ap.add_argument("--only", help="逗号分隔镜号（默认全批 35 镜）")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    prompt_by_sid, shot_by_sid = v2t.load_v2()
    all_sids = list(prompt_by_sid.keys())
    sids = [x.strip() for x in a.only.split(",") if x.strip()] if a.only else all_sids

    if a.dryrun:
        for sid in sids:
            api, meta = v2t.build_one(sid, prompt_by_sid, shot_by_sid)
            dk = next(k for k, v in api.items() if v["class_type"] == "MiniMaxH3Director")
            prompt = json.loads(api[dk]["inputs"]["timeline_data"])["segments"][0]["prompt"]
            anchors = {
                "beat": "A beat of silence" in prompt or "A beat of stillness" in prompt,
                "spoken": "speaks, in mandarin" in prompt.lower() or "voice-over is delivered in mandarin" in prompt.lower(),
                "no_onscreen": "no on-screen text" in prompt.lower(),
                "no_hexa": "subject_definitions" not in prompt and "<Picture" not in prompt,
                "no_zh": "台词逐字为" not in prompt,
            }
            ok = all(anchors.values())
            sp = next(k for k, v in api.items() if v["class_type"] == "SaveVideo")
            fn = api[sp]["inputs"]["filename_prefix"]
            print(f"[dryrun] {sid} [{meta['kind']}] {meta['dur']}s 帧{meta['frames_raw']}→{meta['frames_snapped']} 锚全绿={ok} {anchors if not ok else ''}")
            print(f"         输出={fn} 首帧={meta['startImage'].split('/')[-1]}")
        print(f"[dryrun] {len(sids)} 镜，未提交", flush=True)
        return

    prog = load_progress()
    done = fail = skip = 0
    for i, sid in enumerate(sids, 1):
        st = prog["shots"].get(sid, {})
        if not a.force and (st.get("status") == "done" or output_exists(sid)):
            skip += 1
            print(f"[{i}/{len(sids)}] {sid} 跳过（已有产物/已done）", flush=True)
            continue
        try:
            api, meta = v2t.build_one(sid, prompt_by_sid, shot_by_sid)
            (OUT / f"api_{PREFIX_TAG}_{sid}.json").write_text(
                json.dumps(api, ensure_ascii=False, indent=2), encoding="utf-8")
            pid = rs.submit_workflow(api, client_id=f"xiangsiku-{PREFIX_TAG.lower()}-{sid}")
            print(f"[{i}/{len(sids)}] {sid} 提交 pid={pid} 等待…", flush=True)
            rs.wait(pid, limit_min=15)
            ok = output_exists(sid)
            prog["shots"][sid] = {"status": "done", "prompt_id": pid, "kind": meta["kind"],
                                  "dur": meta["dur"], "frames": meta["frames_snapped"],
                                  "output_exists": ok}
            done += 1
            print(f"[{i}/{len(sids)}] {sid} ✅ 完成 产物存在={ok}", flush=True)
        except Exception as e:
            fail += 1
            prog["shots"][sid] = {"status": "error", "error": str(e)[:400]}
            print(f"[{i}/{len(sids)}] {sid} ❌ 失败: {str(e)[:200]}", flush=True)
        save_progress(prog)
    print(f"\n[汇总] 完成={done} 失败={fail} 跳过={skip} / 目标{len(sids)}", flush=True)


if __name__ == "__main__":
    main()
