#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重建 70 镜成片：用 11 个 C12B 视频替换原镜，再烧统一中文字幕、mux 原生音轨。

ComfyUI python 运行（需 cv2/PIL/numpy）。
烧字镜擦除策略由验收结果决定，可选 --erased 用已擦除版本。
"""
import argparse
import subprocess
import sys
from pathlib import Path

FF = "D:/ComfyUI-aki-v3.2/ffmpeg-bin/ffmpeg.exe"
VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
B = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
SIDS = ["S004", "S005", "S006", "S007", "S009", "S012", "S018", "S019", "S020",
        "S021", "S022", "S023", "S025", "S033", "S105", "S106", "S108", "S109",
        "S110", "S114", "S115", "S117", "S118", "S119", "S120", "S125", "S127",
        "S129", "S134"]  # 29 对白镜全部 C12B 重跑（11 烧字 + 18 补跑）


def run(cmd):
    print("[cmd]", " ".join(str(x) for x in cmd[:6]) + " ...", flush=True)
    subprocess.run([str(x) for x in cmd], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--erased", action="store_true", help="烧字镜用已擦除版本（_erased/ 目录）")
    a = ap.parse_args()

    # 1) 新 concat 清单：替换 11 镜为 C12B 产物（或擦除版）
    lines = (B / "_concat_final.txt").read_text(encoding="utf-8").splitlines()
    erased_dir = B / "_erased"
    repl = {}
    for sid in SIDS:
        if a.erased and (erased_dir / f"{sid}.mp4").exists():
            repl[sid] = erased_dir / f"{sid}.mp4"
            continue
        c = sorted(VO.glob(f"{sid}-*-C12B-*.mp4"), key=lambda p: p.stat().st_mtime)
        if not c:
            raise FileNotFoundError(f"缺 C12B 产物: {sid}")
        repl[sid] = c[-1]
    out_lines = []
    for ln in lines:
        # 匹配路径中的文件名 "…/S005-EP001-…"，而非行首 "file 'S005-"
        hit = next((s for s in SIDS if f"/{s}-" in ln), None)
        out_lines.append(f"file '{repl[hit].as_posix()}'" if hit else ln)
    tag = "c12b29_erased" if a.erased else "c12b29"
    concat = B / f"_concat_{tag}.txt"
    concat.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    print(f"[清单] 替换 {len(repl)} 镜 -> {concat.name}", flush=True)

    # 2) concat demuxer 无损拼接
    raw = B / f"_成片_无字幕版_{tag}.mp4"
    run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", concat,
         "-c", "copy", raw])

    # 3) 标准化 h264+aac
    std = B / f"_成片_标准化_{tag}.mp4"
    run([FF, "-y", "-v", "error", "-i", raw, "-c:v", "libx264", "-preset", "fast",
         "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", std])

    # 4) cv2 逐帧烧字幕（29 镜中 23 镜画面自带烧字，只给干净 6 镜补字幕）-> 无声 mp4
    srt = B / "台词字幕_干净6镜.srt"
    silent = B / f"_字幕无声_{tag}.mp4"
    run([sys.executable, B / "burn_sub_cv2.py", std, srt, silent])

    # 5) mux 回原生音轨（11 镜画面自带烧字+普通话，其余原声）
    final = B / f"EP002-成片-{tag}-带字幕版.mp4"
    run([FF, "-y", "-v", "error", "-i", silent, "-i", std, "-map", "0:v:0",
         "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", final])
    print(f"[完成] {final} ({final.stat().st_size/1024/1024:.1f} MB)", flush=True)


if __name__ == "__main__":
    main()
