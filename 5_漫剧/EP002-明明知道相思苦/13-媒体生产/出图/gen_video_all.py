#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""明明知道相思苦 fl2v 竖屏视频全批（70 镜，EP001+EP002）。

创作者明确授权全批烧卡（2026-12-10）。复用 gen_video_trial.build_one 的单镜构造
（已验证 F73/F74 适配 + 576×1024 竖屏 + 17k+5 帧档 + 首帧像素锁），扩展为全批：
  - 枚举两集 timeline 全部 70 镜（EP001 35 + EP002 35）
  - 逐镜提交 ComfyUI + 等待完成，失败隔离不中断
  - 断点续跑：已完成的镜跳过（unless --force），中断后重跑不重复烧卡
  - 进度写 progress.json，逐镜结果实时落盘

前置（本脚本启动前已核验）：
  - ComfyUI 8188 就绪
  - 70 镜首帧已部署 ComfyUI input（67 swap + 3 空镜）
  - 全批 prompt 过 C12 契约门（check_video_prompt_contract.py PASS 70/70）

用法：
  python gen_video_all.py --dryrun              # 只枚举+构造，不提交（核对镜号/帧数）
  python gen_video_all.py --all                 # 全批提交（断点续跑）
  python gen_video_all.py --only S001,S006      # 指定镜（补跑/重跑）
  python gen_video_all.py --all --force         # 强制全部重跑（忽略已完成）
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_video_trial as gvt
import render_submit as rs

PROJ = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦")
OUT = PROJ / "13-媒体生产" / "视频试跑"
PROGRESS = OUT / "全批进度.json"
VIDEO_OUT = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")


def all_shots():
    """从两集 timeline 枚举全部镜号（保持顺序）。"""
    rows = []
    for ep in ("EP001", "EP002"):
        t = json.loads((PROJ / f"13-媒体生产/timeline_{ep}_fl2v.json").read_text(encoding="utf-8"))
        for s in t["timeline_data"]["shots"]:
            sid = s["shot"].replace("SHOT-", "")
            rows.append({"sid": sid, "ep": ep, "shot": s})
    return rows


def load_progress():
    if PROGRESS.exists():
        try:
            return json.loads(PROGRESS.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"done": {}, "started_at": time.strftime("%Y-%m-%d %H:%M:%S")}


def save_progress(p):
    p["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    PROGRESS.write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def output_exists(sid, ep):
    """检查该镜成品视频是否已产出（断点续跑判据）。"""
    prefix = f"{sid}-{ep}-fl2v-12step-576x1024"
    if not VIDEO_OUT.exists():
        return False
    return any(f.name.startswith(prefix) and f.suffix.lower() == ".mp4" for f in VIDEO_OUT.iterdir())


def main():
    ap = argparse.ArgumentParser(description="fl2v 竖屏 70 镜全批视频生产")
    ap.add_argument("--dryrun", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--only", help="逗号分隔镜号")
    ap.add_argument("--force", action="store_true", help="忽略已完成强制重跑")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    shots = all_shots()
    if a.only:
        want = {x.strip() for x in a.only.split(",") if x.strip()}
        shots = [r for r in shots if r["sid"] in want]
    elif not a.all and not a.dryrun:
        ap.error("需 --all / --only / --dryrun 之一")

    prog = load_progress()
    print(f"[全批] 目标 {len(shots)} 镜（EP001+EP002 共 70）", flush=True)

    if a.dryrun:
        tot = 0
        for r in shots:
            sid, ep = r["sid"], r["ep"]
            fc = int(round(r["shot"]["durationSec"] * gvt.FPS))
            legal = [17 * k + 5 for k in range(1, 20)]
            snapped = min(legal, key=lambda x: abs(x - fc))
            tot += 1
            print(f"  {sid} {ep} 帧{fc}→{snapped} 首帧={r['shot']['startImage'].split('/')[-1]}", flush=True)
        print(f"[dryrun] {tot} 镜，未提交 ComfyUI", flush=True)
        return

    done_now = 0
    fail_now = 0
    skip_now = 0
    for i, r in enumerate(shots, 1):
        sid, ep = r["sid"], r["ep"]
        if not a.force and (sid in prog["done"] or output_exists(sid, ep)):
            skip_now += 1
            print(f"[{i}/{len(shots)}] {sid} 跳过（已完成）", flush=True)
            prog["done"].setdefault(sid, {"ep": ep, "status": "done", "skipped": True})
            save_progress(prog)
            continue
        try:
            api, meta = gvt.build_one(sid)
            pid = rs.submit_workflow(api, client_id=f"xiangsiku-all-{sid}")
            print(f"[{i}/{len(shots)}] {sid} 提交 pid={pid} 等待…", flush=True)
            h = rs.wait(pid, limit_min=12)
            out_exists = output_exists(sid, ep)
            prog["done"][sid] = {
                "ep": ep, "status": "done", "prompt_id": pid,
                "frames": meta["frames_snapped"], "output_exists": out_exists,
            }
            done_now += 1
            print(f"[{i}/{len(shots)}] {sid} ✅ 完成 帧{meta['frames_snapped']} 产物存在={out_exists}", flush=True)
        except Exception as e:
            fail_now += 1
            prog["done"][sid] = {"ep": ep, "status": "error", "error": str(e)[:400]}
            print(f"[{i}/{len(shots)}] {sid} ❌ 失败: {str(e)[:200]}", flush=True)
        save_progress(prog)
    print(f"\n[汇总] 本轮 完成={done_now} 失败={fail_now} 跳过={skip_now} / 目标{len(shots)}", flush=True)
    print(f"[进度文件] {PROGRESS}", flush=True)


if __name__ == "__main__":
    main()
