#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重建 70 镜成片：用 11 个 ROUTEV 视频替换原镜，再烧统一中文字幕、mux 原生音轨。

ComfyUI python 运行（需 cv2/PIL/numpy）。
"""
import json
import subprocess
import sys
from pathlib import Path

FF = "D:/ComfyUI-aki-v3.2/ffmpeg-bin/ffmpeg.exe"
VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
B = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
SIDS = ["S004", "S006", "S019", "S021", "S023", "S025", "S033",
        "S106", "S114", "S115", "S118"]


def run(cmd):
    print("[cmd]", " ".join(str(x) for x in cmd[:6]) + " ...", flush=True)
    subprocess.run([str(x) for x in cmd], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    # 1) 新 concat 清单：替换 11 镜为 ROUTEV 产物
    lines = (B / "_concat_final.txt").read_text(encoding="utf-8").splitlines()
    repl = {}
    for sid in SIDS:
        c = sorted(VO.glob(f"{sid}-*-ROUTEV-*.mp4"), key=lambda p: p.stat().st_mtime)
        if not c:
            raise FileNotFoundError(f"缺 ROUTEV 产物: {sid}")
        repl[sid] = c[-1]
    out_lines = []
    for ln in lines:
        hit = next((s for s in SIDS if f"file '{s}-" in ln), None)
        out_lines.append(f"file '{repl[hit].as_posix()}'" if hit else ln)
    concat = B / "_concat_routev.txt"
    concat.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    print(f"[清单] 替换 {len(repl)} 镜 -> {concat.name}", flush=True)

    # 2) concat demuxer 无损拼接
    raw = B / "_成片_无字幕版_routev.mp4"
    run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", concat,
         "-c", "copy", raw])

    # 3) 标准化 h264+aac（供 cv2 解码与最终 mux）
    std = B / "_成片_标准化_routev.mp4"
    run([FF, "-y", "-v", "error", "-i", raw, "-c:v", "libx264", "-preset", "fast",
         "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", std])

    # 4) cv2 逐帧烧统一中文字幕 -> 无声 mp4
    silent = B / "_字幕无声_routev.mp4"
    run([sys.executable, B / "burn_sub_cv2.py", std, B / "台词字幕.srt", silent])

    # 5) mux 回原生音轨（11 镜为普通话，其余保持原声）
    final = B / "EP002-成片-路线V-带字幕版.mp4"
    run([FF, "-y", "-v", "error", "-i", silent, "-i", std, "-map", "0:v:0",
         "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", final])
    print(f"[完成] {final} ({final.stat().st_size/1024/1024:.1f} MB)", flush=True)


if __name__ == "__main__":
    main()
