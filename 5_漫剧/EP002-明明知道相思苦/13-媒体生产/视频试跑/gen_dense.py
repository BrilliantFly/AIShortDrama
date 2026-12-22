# -*- coding: utf-8 -*-
"""12 镜密集 8 帧网格（4x2，50% 缩放），读字幕轨迹与分段边界用。"""
import cv2, numpy as np, shutil, tempfile
from pathlib import Path

VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
P = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
OUT = P / "_擦除定位"
TMPD = Path(tempfile.gettempdir())

SHOTS = {
    "S007": (0, 90), "S019": (10, 73), "S023": (0, 39), "S033": (10, 73),
    "S105": (10, 73), "S106": (0, 39), "S114": (0, 73), "S115": (0, 56),
    "S118": (10, 73), "S119": (10, 73), "S120": (45, 107), "S012": (0, 73),
}

for sid, (lo, hi) in SHOTS.items():
    src = sorted(VO.glob(f"{sid}-EP00*-C12B-12step-576x1024*.mp4"))[-1]
    cap = cv2.VideoCapture(str(src))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    hi = min(hi, n - 1)
    picks = [int(lo + (hi - lo) * r / 7) for r in range(8)]
    tiles = []
    for fi in picks:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, f = cap.read()
        if not ok:
            continue
        f = cv2.resize(f, (288, 512))
        # 原图坐标刻度（每 100px = 缩放 50px）
        for x in range(0, 288, 50):
            cv2.line(f, (x, 0), (x, 512), (0, 255, 255), 1)
            cv2.putText(f, str(x * 2), (x + 1, 10), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 255, 255), 1)
        for y in range(0, 512, 50):
            cv2.line(f, (0, y), (288, y), (0, 255, 255), 1)
            cv2.putText(f, str(y * 2), (1, y + 10), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 255, 255), 1)
        cv2.putText(f, f"f{fi}", (6, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        tiles.append(f)
    cap.release()
    while len(tiles) < 8:
        tiles.append(tiles[-1].copy())
    rows = [np.hstack(tiles[i*4:(i+1)*4]) for i in range(2)]
    grid = np.vstack(rows)  # 1152x1024
    t = TMPD / f"_dense_{sid}.png"
    cv2.imwrite(str(t), grid)
    shutil.move(str(t), str(OUT / f"{sid}_密集8帧.png"))
    print(sid, f"n={n} picks={picks}")
