#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C12-b 11 镜批量验收（ComfyUI python 运行）：机器自检 + 12 格抽帧 + 普通话转写。

输出：_C12B全量验收.json + _<sid>_C12B全帧12格.png + _<sid>_C12B音频.wav
烧字判定由人工看 12 格图签核，机器不代替。
"""
import json
import os
import subprocess
from pathlib import Path

import cv2
import numpy as np

FF = "D:/ComfyUI-aki-v3.2/ffmpeg-bin/ffmpeg.exe"
VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
# D 盘 100% 满（仅剩 2.1M），验收中间产物全部改道 C 盘工作区，避免写盘失败
OUT = Path("C:/Users/Administrator/WorkBuddy/2026-12-04-21-10-12/_c12b_verify")
TMP = OUT / "tmp"
TMP.mkdir(parents=True, exist_ok=True)
SIDS = ["S004", "S006", "S019", "S021", "S023", "S025", "S033",
        "S106", "S114", "S115", "S118"]


def find(sid):
    c = sorted(VO.glob(f"{sid}-*-C12B-*.mp4"), key=lambda p: p.stat().st_mtime)
    return c[-1] if c else None


def safe_copy(src, dst, tag):
    """OpenCV 不能写中文路径，先写唯一 ASCII 临时名再 rename（防写盘竞争）。"""
    t = TMP / f"tmp_{tag}.png"
    ok = cv2.imwrite(str(t), src)
    if not ok or not t.exists():
        raise IOError(f"cv2 写盘失败: {t}")
    Path(t).replace(dst)


def main():
    asr = r"C:\Users\Administrator\.workbuddy\binaries\python\versions\3.13.12\python.exe"  # 带 faster-whisper 的系统 python 绝对路径
    env = os.environ.copy()
    env["HF_HUB_OFFLINE"] = "1"       # 模型已缓存，禁联网检查（代理 502 会失败）
    env["TRANSFORMERS_OFFLINE"] = "1"
    rows = []
    for sid in SIDS:
        src = find(sid)
        if src is None:
            rows.append({"sid": sid, "status": "missing"})
            print(sid, "缺产物", flush=True)
            continue
        cap = cv2.VideoCapture(str(src))
        fps = cap.get(cv2.CAP_PROP_FPS)
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        ims = []
        for i in range(12):
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * i / 12))
            ok, f = cap.read()
            if ok:
                f = cv2.resize(f, (288, 512))
                cv2.putText(f, f"f{n*i//12}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX,
                            0.6, (0, 255, 255), 2)
                ims.append(f)
        cap.release()
        sheet = np.vstack([np.hstack(ims[:6]), np.hstack(ims[6:])]) if len(ims) == 12 else np.array([])
        if sheet.size:
            safe_copy(sheet, OUT / f"_{sid}_C12B全帧12格.png", sid)
        wav = OUT / f"_{sid}_C12B音频.wav"
        subprocess.run([FF, "-y", "-v", "error", "-i", str(src), "-vn", "-ac", "1",
                        "-ar", "16000", str(wav)], check=True)
        asr_script = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑/asr_one.py")
        r = subprocess.run([asr, str(asr_script), str(wav)],
                           capture_output=True, text=True, encoding="utf-8", env=env)
        try:
            asrj = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            asrj = {"error": (r.stderr or r.stdout)[-300:]}
        row = {"sid": sid, "status": "ok", "file": src.name, "fps": fps, "frames": n,
               "size": [w, h], "duration": round(n / fps, 3) if fps else None, "asr": asrj,
               "burn": "PENDING_HUMAN_REVIEW"}
        rows.append(row)
        print(f"{sid}: {w}x{h} {fps}fps {n}帧 ASR={asrj.get('text', asrj.get('error',''))[:48]}", flush=True)
        (OUT / "_C12B全量验收.json").write_text(
            json.dumps({"rows": rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("验收完成", flush=True)


if __name__ == "__main__":
    main()
