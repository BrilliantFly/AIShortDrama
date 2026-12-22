#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP002 慢节奏重剪（第三层剪辑，不重出视频）。

根因：v1 成片 70 镜/176.8s，镜均 2.53s，45 镜<3s、19 镜<2s、最长 7 连短镜簇，
H3 吞掉剧本里的停顿/反应，全硬切 → "匆忙、无叙事感"。

重剪手段（不破坏普通话对白与字幕对齐）：
  1. 对白镜（29 C12B）：原速原音轨，尾部 tpad 克隆末帧 0.35s 作反应留白，音轨 apad 静音补齐。
  2. 无对白镜（41 fl2v）：整镜 setpts 1.18x 轻慢放 + 尾 0.3s hold；音轨 atempo 同步（保持环境音自然）。
  3. 短镜簇（连续 >=3 个 <2.5s）：簇末镜额外 +0.4s hold，打断"赶"的节奏。

产物独立前缀 EP002-成片-慢剪v1，不覆盖任何 v1/C12B 成片。
中间片段写 D 盘（C 盘紧张）。

用法：
  python rebuild_slowcut.py --dryrun
  python rebuild_slowcut.py --only S106,S107,S108   # 原型 3 镜
  python rebuild_slowcut.py --all
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

import cv2  # 帧数自检（F91：防 tpad 补帧被 fps 丢弃导致音画不同步）

FF = "D:/ComfyUI-aki-v3.2/ffmpeg-bin/ffmpeg.exe"
VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
BASE = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
WORK = BASE / "_慢剪片段"
OUT = BASE
CONCAT_SRC = BASE / "_concat_c12b29.txt"
DUR_JSON = BASE / "_镜头实际时长.json"

# 对白镜（29 C12B）——不动音轨音调
DLG = {"S004", "S005", "S006", "S007", "S009", "S012", "S018", "S019", "S020",
       "S021", "S022", "S023", "S025", "S033", "S105", "S106", "S108", "S109",
       "S110", "S114", "S115", "S117", "S118", "S119", "S120", "S125", "S127",
       "S129", "S134"}

# 手调参数
DLG_TAIL = 0.35      # 对白镜尾帧 hold（秒）
SILENT_SLOW = 1.18   # 无对白镜慢放系数
SILENT_TAIL = 0.30   # 无对白镜尾帧 hold
CLUSTER_EXTRA = 0.40 # 短镜簇末镜额外 hold
CLUSTER_TH = 2.5     # 短镜阈值
FPS = 24


def load_shots():
    lines = [l.strip() for l in CONCAT_SRC.read_text(encoding="utf-8").splitlines() if l.strip().startswith("file")]
    paths = [re.match(r"file '(.+)'", l).group(1) for l in lines]
    durs = json.loads(DUR_JSON.read_text(encoding="utf-8"))
    dm = {x["sid"]: x["actual"] for x in durs}
    shots = []
    for p in paths:
        sid = re.search(r"/(S\d+)-", p).group(1)
        shots.append({"sid": sid, "src": p, "dur": dm.get(sid, 0), "dlg": sid in DLG})
    return shots


def mark_clusters(shots):
    """标记连续 >=3 个 <2.5s 的短镜簇，簇末镜额外 hold。"""
    run = []
    for i, s in enumerate(shots):
        if s["dur"] < CLUSTER_TH:
            run.append(i)
        else:
            if len(run) >= 3:
                shots[run[-1]]["cluster_end"] = True
            run = []
    if len(run) >= 3:
        shots[run[-1]]["cluster_end"] = True


def plan_one(s):
    """返回 (慢放系数, 尾hold秒, 说明)。"""
    if s["dlg"]:
        tail = DLG_TAIL + (CLUSTER_EXTRA if s.get("cluster_end") else 0)
        return 1.0, tail, "对白原速+尾hold"
    slow = SILENT_SLOW
    tail = SILENT_TAIL + (CLUSTER_EXTRA if s.get("cluster_end") else 0)
    return slow, tail, "无对白轻慢放+尾hold"


def process(s, slow, tail):
    """ffmpeg：视频 setpts 慢放 + tpad 尾帧（按帧数，先 fps 后 tpad）；音轨 atempo + apad。

    F91：tpad=stop_duration 放在 fps 之后会被 fps 滤镜丢弃补帧，导致视频流比音轨短
    （容器时长取音轨→concat 后整体被拉成变帧率、音画不同步）。改为按帧数补、
    且 tpad 放在 fps 之后再加一层 fps 固化，确保视频帧数 = setpts帧 + tail*24。
    """
    dst = WORK / f"{s['sid']}-slowcut.mp4"
    hold_frames = int(round(tail * FPS))
    # setpts 慢放 → fps 固化 → tpad 按帧数克隆尾帧 → 再 fps 固化（防 tpad 补帧被丢）
    vf = (f"setpts={slow}*PTS,fps={FPS},"
          f"tpad=stop_mode=clone:stop={hold_frames},fps={FPS}")
    af = f"atempo={1/slow:.4f},apad=pad_dur={tail:.3f}"
    cmd = [FF, "-y", "-v", "error", "-i", s["src"],
           "-vf", vf, "-af", af,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
           "-ar", "32000", "-movflags", "+faststart", str(dst)]
    subprocess.run(cmd, check=True)
    # 自检：视频帧数必须 ≈ (原帧*slow + tail*24)，否则音画不同步，FAIL
    c = cv2.VideoCapture(str(dst))
    nf = int(c.get(cv2.CAP_PROP_FRAME_COUNT))
    c.release()
    expect = int(round(s["dur"] * slow * FPS)) + hold_frames
    if abs(nf - expect) > 3:
        raise RuntimeError(f"{s['sid']} 帧数异常: 实际{nf} 预期≈{expect}（音画可能不同步）")
    return dst


def probe_dur(p):
    r = subprocess.run([FF, "-i", str(p)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    if not m:
        return None
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def main():
    global CONCAT_SRC, WORK
    ap = argparse.ArgumentParser(description="EP002 慢节奏重剪")
    ap.add_argument("--dryrun", action="store_true")
    ap.add_argument("--only", help="逗号分隔镜号（原型）")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--src", default=str(CONCAT_SRC), help="源清单（默认 _concat_c12b29.txt）")
    ap.add_argument("--work", default=str(WORK), help="片段输出目录")
    ap.add_argument("--manifest", default=str(BASE / "_慢剪清单.json"), help="清单输出路径")
    a = ap.parse_args()
    if a.src != str(CONCAT_SRC):
        CONCAT_SRC = Path(a.src)
    if a.work != str(WORK):
        WORK = Path(a.work)
    shots = load_shots()
    mark_clusters(shots)
    if a.only:
        want = {x.strip() for x in a.only.split(",")}
        shots = [s for s in shots if s["sid"] in want]
    if not shots:
        ap.error("无目标镜")

    print(f"=== 计划：{len(shots)} 镜 ===")
    total_old = total_new = 0
    plans = []
    for s in shots:
        slow, tail, note = plan_one(s)
        newd = round(s["dur"] * slow + tail, 2)
        total_old += s["dur"]
        total_new += newd
        plans.append((s, slow, tail, newd, note))
        print(f"  {s['sid']} {s['dur']:.2f}s → {newd:.2f}s  [{note}]{' 簇末' if s.get('cluster_end') else ''}")
    print(f"  合计 {total_old:.1f}s → {total_new:.1f}s (+{total_new-total_old:.1f}s)")
    if a.dryrun:
        print("[dryrun] 未处理")
        return

    WORK.mkdir(parents=True, exist_ok=True)
    done = []
    for i, (s, slow, tail, newd, note) in enumerate(plans, 1):
        try:
            dst = process(s, slow, tail)
            real = probe_dur(dst)
            done.append({"sid": s["sid"], "src": s["src"], "out": str(dst),
                         "old_dur": s["dur"], "plan_dur": newd, "real_dur": real,
                         "dlg": s["dlg"], "slow": slow, "tail": tail})
            print(f"[{i}/{len(plans)}] {s['sid']} ✅ 实测 {real}s", flush=True)
        except Exception as e:
            print(f"[{i}/{len(plans)}] {s['sid']} ❌ {str(e)[:150]}", flush=True)

    manifest = Path(a.manifest)
    manifest.write_text(json.dumps({"params": {"DLG_TAIL": DLG_TAIL, "SILENT_SLOW": SILENT_SLOW,
                                               "SILENT_TAIL": SILENT_TAIL, "CLUSTER_EXTRA": CLUSTER_EXTRA},
                                    "shots": done}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"清单写入 {manifest.name}，片段 {len(done)} 个")
    print("下一步：用 _slowcut 片段按原顺序 concat（字幕层另行处理）")


if __name__ == "__main__":
    main()
