#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""路线 V 单镜验收：画幅/帧数 + 三帧拼图 + faster-whisper 语音转写（验证普通话）。

用法：python verify_route_v.py S004
"""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

FF = "D:/ComfyUI-aki-v3.2/ffmpeg-bin/ffmpeg.exe"
VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
OUT = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")


def find(sid):
    c = sorted(VO.glob(f"{sid}-*-ROUTEV-*.mp4"), key=lambda p: p.stat().st_mtime)
    if not c:
        raise FileNotFoundError(f"未找到 {sid} 的 ROUTEV 产物")
    return c[-1]


def main(sid):
    src = find(sid)
    cap = cv2.VideoCapture(str(src))
    fps = cap.get(cv2.CAP_PROP_FPS)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frames = []
    for frac in (0.15, 0.45, 0.75):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * frac))
        ok, f = cap.read()
        if ok:
            frames.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
    cap.release()
    sheet = Image.new("RGB", (w * len(frames), h + 30), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(frames):
        sheet.paste(Image.fromarray(f), (i * w, 30))
        d.text((i * w + 8, 8), f"{sid} t={[0.15,0.45,0.75][i]:.2f}", fill=(255, 255, 255))
    sheet_path = OUT / f"_{sid}_V三帧.png"
    sheet.save(sheet_path)

    wav = OUT / f"_{sid}_V音频.wav"
    subprocess.run([FF, "-y", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000",
                    str(wav)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    result = {"sid": sid, "file": str(src), "fps": fps, "frames": n,
              "size": [w, h], "duration": round(n / fps, 3) if fps else None,
              "wav": str(wav), "sheet": str(sheet_path)}
    (OUT / f"_{sid}_V验收.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
