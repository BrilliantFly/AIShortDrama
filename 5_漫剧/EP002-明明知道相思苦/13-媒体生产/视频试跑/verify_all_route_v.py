#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""路线 V 11 镜批量验收（ComfyUI python 运行）：机器自检 + 12 格抽帧 + 普通话转写。

输出：_路线V全量验收.json + _<sid>_V全帧12格.png
"""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

FF = "D:/ComfyUI-aki-v3.2/ffmpeg-bin/ffmpeg.exe"
VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
OUT = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
TMP = Path("D:/_routev_tmp")
TMP.mkdir(exist_ok=True)
SIDS = ["S004", "S006", "S019", "S021", "S023", "S025", "S033",
        "S106", "S114", "S115", "S118"]
ASR_PY = sys.executable  # 占位，下面用系统 python


def find(sid):
    c = sorted(VO.glob(f"{sid}-*-ROUTEV-*.mp4"), key=lambda p: p.stat().st_mtime)
    return c[-1] if c else None


def safe_copy(src, dst):
    """OpenCV 不能写中文路径，先写 ASCII 临时名再 rename。"""
    t = TMP / "tmp.png"
    cv2.imwrite(str(t), src)
    Path(t).replace(dst)


def main():
    asr = "python"  # 系统 python 有 faster-whisper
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
            safe_copy(sheet, OUT / f"_{sid}_V全帧12格.png")
        wav = OUT / f"_{sid}_V音频.wav"
        subprocess.run([FF, "-y", "-v", "error", "-i", str(src), "-vn", "-ac", "1",
                        "-ar", "16000", str(wav)], check=True)
        r = subprocess.run([asr, str(OUT / "asr_one.py"), str(wav)],
                           capture_output=True, text=True, encoding="utf-8")
        try:
            asrj = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            asrj = {"error": r.stderr[-300:]}
        row = {"sid": sid, "status": "ok", "file": src.name, "fps": fps, "frames": n,
               "size": [w, h], "duration": round(n / fps, 3) if fps else None, "asr": asrj}
        rows.append(row)
        print(f"{sid}: {w}x{h} {fps}fps {n}帧 ASR={asrj.get('text', '')[:40]}", flush=True)
        (OUT / "_路线V全量验收.json").write_text(
            json.dumps({"rows": rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("验收完成", flush=True)


if __name__ == "__main__":
    main()
