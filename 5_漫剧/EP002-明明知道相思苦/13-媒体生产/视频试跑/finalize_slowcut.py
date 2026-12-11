#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把慢剪片段 concat 成片 + 重算干净镜字幕时间轴 + 烧字幕 + mux 音轨。

输入：_慢剪清单.json（rebuild_slowcut.py 产出，70 镜按原顺序）
输出：EP002-成片-慢剪v1-无字幕版/带字幕版.mp4（独立命名，不覆盖 v1）

字幕：7 个干净镜（画面无烧字）由剪辑层补字，原 SRT 时间基于 v1 时长，
慢剪后按「镜内偏移不变、镜起点随新时长重排」重算。
"""
import json
import re
import subprocess
from pathlib import Path

FF = "D:/ComfyUI-aki-v3.2/ffmpeg-bin/ffmpeg.exe"
BASE = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
MANIFEST = BASE / "_慢剪清单.json"
DUR_JSON = BASE / "_镜头实际时长.json"
SRT_SRC = BASE / "台词字幕_干净6镜.srt"
PY = "D:/ComfyUI-aki-v3.2/python/python.exe"

# 7 条字幕 → 镜号（按原 SRT 顺序）
CUE_SIDS = ["S005", "S108", "S109", "S117", "S125", "S127", "S134"]


def sec(t):
    h, m, rest = t.split(":")
    s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


def fmt(t):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    ms = int(round((t - int(t)) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def parse_srt(path):
    txt = path.read_text(encoding="utf-8").strip()
    cues = []
    for b in re.split(r"\n\s*\n", txt):
        L = [x for x in b.split("\n") if x.strip()]
        if len(L) < 3:
            continue
        a, c = L[1].split(" --> ")
        cues.append((sec(a), sec(c), "\n".join(L[2:])))
    return cues


def load_orig_starts():
    d = json.loads(DUR_JSON.read_text(encoding="utf-8"))
    cum = 0.0
    starts = {}
    for x in d:
        starts[x["sid"]] = cum
        cum += x["actual"]
    return starts


def main():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    shots = man["shots"]
    assert len(shots) == 70, f"期望 70 镜，实际 {len(shots)}"
    outs = [x["out"] for x in shots]

    # 1) concat 无字幕版
    concat_txt = BASE / "_concat_slowcut.txt"
    concat_txt.write_text("\n".join(f"file '{p}'" for p in outs) + "\n", encoding="utf-8")
    silent = BASE / "EP002-成片-慢剪v1-无字幕版.mp4"
    subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", str(concat_txt), "-c", "copy", str(silent)], check=True)
    print(f"[concat] {len(outs)} 镜 → {silent.name}")

    # 2) 重算字幕时间轴
    orig_starts = load_orig_starts()
    new_starts = {}
    cum = 0.0
    for x in shots:
        new_starts[x["sid"]] = cum
        cum += x["real_dur"]
    total_new = cum
    cues = parse_srt(SRT_SRC)
    assert len(cues) == len(CUE_SIDS) == 7
    out_cues = []
    for (a, c, text), sid in zip(cues, CUE_SIDS):
        offset = a - orig_starts[sid]     # 镜内偏移（对白镜原速，不变）
        na = new_starts[sid] + offset
        nc = na + (c - a)
        out_cues.append((na, nc, text))
        print(f"  {sid}: {fmt(a)} → {fmt(na)}  (+{new_starts[sid]-orig_starts[sid]:.1f}s 镜位移)")
    srt_new = BASE / "台词字幕_慢剪v1.srt"
    srt_new.write_text("\n\n".join(f"{i+1}\n{fmt(a)} --> {fmt(c)}\n{t}" for i, (a, c, t) in enumerate(out_cues)) + "\n", encoding="utf-8")
    print(f"[字幕] 7 条重算 → {srt_new.name}，成片总时长 {total_new:.1f}s")

    # 3) burn 字幕（cv2 读无声版 → 新无声版）
    silent_burned = BASE / "_慢剪v1-烧字无声.mp4"
    subprocess.run([PY, str(BASE / "burn_sub_cv2.py"), str(silent), str(srt_new), str(silent_burned)],
                   check=True)

    # 4) mux 回音轨（从无字幕版取）
    final = BASE / "EP002-成片-慢剪v1-带字幕版.mp4"
    subprocess.run([FF, "-y", "-v", "error", "-i", str(silent_burned), "-i", str(silent),
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
                    "-shortest", str(final)], check=True)
    print(f"[成片] {final.name}")

    # 5) 规格
    r = subprocess.run([FF, "-i", str(final)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    for ln in r.stderr.splitlines():
        if "Duration:" in ln or "Stream #" in ln:
            print("  " + ln.strip())


if __name__ == "__main__":
    main()
