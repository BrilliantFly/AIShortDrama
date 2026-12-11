#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""路线 V 补跑（C12-a）：对指定镜保留 verbatim 中文台词，拿回 H3 原生普通话。

- 只改视频层 prompt 适配：detailed_description 原样保留「台词逐字为：「X」」，
  不再替换成"dialogue audio is added in post"，也不追加禁烧字尾句。
- 起始帧沿用已净化的 swap 图（无烧字），不动资产层。
- 输出独立前缀 <sid>-<ep>-ROUTEV-...，绝不覆盖现有 70 镜原件。
- 路线 V 接受画面烧字；烧字幕的后续处置由剪辑层决定（本脚本不擦字、不覆层）。

用法：
  python gen_video_route_v.py --dryrun --only S004
  python gen_video_route_v.py --only S004          # 单镜试跑
  python gen_video_route_v.py --all                # 11 镜全量（断点续跑）
  python gen_video_route_v.py --all --force        # 强制重跑
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_video_trial as gvt
import render_submit as rs

PROJ = gvt.PROJ
OUT = gvt.OUT
PROGRESS = OUT / "路线V重跑进度.json"
VIDEO_OUT = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")

SIDS = ["S004", "S006", "S019", "S021", "S023", "S025", "S033",
        "S106", "S114", "S115", "S118"]


def route_v_prompt(full_prompt):
    """路线 V：保留 verbatim 台词，只剥 [Shot N] 元信息前缀。"""
    for line in full_prompt.split("\n"):
        if line.startswith("detailed_description:"):
            desc = line.split(":", 1)[1].strip()
            desc = re.sub(r"^\[Shot \d+\]\s*", "", desc)
            return desc
    return full_prompt


# 只在本脚本进程内替换视频层适配；不改 gen_video_trial.py 的现役默认（默认仍为路线 P）
gvt.video_prompt = route_v_prompt


def prefix(sid, ep):
    return f"{sid}-{ep}-ROUTEV-12step-576x1024"


def output_exists(sid, ep):
    if not VIDEO_OUT.exists():
        return False
    return any(f.name.startswith(prefix(sid, ep)) and f.suffix.lower() == ".mp4"
               for f in VIDEO_OUT.iterdir())


def load_progress():
    if PROGRESS.exists():
        try:
            return json.loads(PROGRESS.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"route": "V", "started_at": time.strftime("%Y-%m-%d %H:%M:%S"), "shots": {}}


def save_progress(p):
    p["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    PROGRESS.write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="路线 V 补跑（verbatim 台词→原生普通话）")
    ap.add_argument("--dryrun", action="store_true")
    ap.add_argument("--only", help="逗号分隔镜号")
    ap.add_argument("--all", action="store_true", help="11 镜全补跑")
    ap.add_argument("--force", action="store_true", help="忽略已完成重投")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    sids = [x.strip() for x in a.only.split(",") if x.strip()] if a.only else (SIDS if a.all or a.dryrun else [])
    if not sids:
        ap.error("需 --only / --all / --dryrun 之一")

    prog = load_progress()
    if a.dryrun:
        for sid in sids:
            api, meta = gvt.build_one(sid)
            segp = api[next(k for k, v in api.items() if v["class_type"] == "MiniMaxH3Director")]["inputs"]["timeline_data"]
            segp = json.loads(segp)["segments"][0]["prompt"]
            has = bool(re.search(r"台词逐字为：「[^」]+」", segp))
            print(f"[dryrun] {sid} {meta['ep']} 帧{meta['frames_snapped']} verbatim={has} "
                  f"首帧={meta['startImage'].split('/')[-1]}", flush=True)
            print(f"         {segp[:240]}", flush=True)
        print(f"[dryrun] {len(sids)} 镜，未提交 ComfyUI", flush=True)
        return

    done = fail = skip = 0
    for i, sid in enumerate(sids, 1):
        state = prog["shots"].get(sid, {})
        if not a.force and (state.get("status") == "done" or output_exists(sid, state.get("ep", ""))):
            skip += 1
            print(f"[{i}/{len(sids)}] {sid} 跳过（已完成）", flush=True)
            continue
        try:
            api, meta = gvt.build_one(sid)
            sk = next(k for k, v in api.items() if v["class_type"] == "SaveVideo")
            api[sk]["inputs"]["filename_prefix"] = f"相思苦/视频试跑/{sid}-{meta['ep']}-ROUTEV-12step-576x1024"
            pid = rs.submit_workflow(api, client_id=f"xiangsiku-routev-{sid}")
            print(f"[{i}/{len(sids)}] {sid} 提交 pid={pid} 等待…", flush=True)
            rs.wait(pid, limit_min=15)
            ok = output_exists(sid, meta["ep"])
            prog["shots"][sid] = {"ep": meta["ep"], "status": "done", "prompt_id": pid,
                                  "frames": meta["frames_snapped"], "output_exists": ok}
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
