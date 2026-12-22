# -*- coding: utf-8 -*-
"""剩余 11 镜 3x3 缩略扫查图（每镜 9 帧均匀抽样，50% 缩放）。
用于人工确认该镜是否真有烧字；发现疑似者再抽全分辨率帧定位。
"""
import cv2, numpy as np, shutil, tempfile
from pathlib import Path

VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
P = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
OUT = P / "_擦除定位"
TMPD = Path(tempfile.gettempdir())

NEED = {
    "S007": "EP001", "S009": "EP001", "S012": "EP001", "S018": "EP001",
    "S020": "EP001", "S022": "EP001",
    "S105": "EP002", "S110": "EP002", "S119": "EP002", "S120": "EP002", "S129": "EP002",
}

for sid, ep in NEED.items():
    cands = sorted(VO.glob(f"{sid}-{ep}-fl2v-12step-576x1024*.mp4"))
    if not cands:
        print(sid, "缺源"); continue
    src = cands[-1]
    cap = cv2.VideoCapture(str(src))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    picks = [int(n * r / 8) for r in range(8)] + [n - 1]
    tiles = []
    for fi in picks:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, f = cap.read()
        if not ok:
            continue
        f = cv2.resize(f, (288, 512))
        cv2.putText(f, f"f{fi}", (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)
        tiles.append(f)
    cap.release()
    while len(tiles) < 9:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i*3:(i+1)*3]) for i in range(3)]
    grid = np.vstack(rows)
    tmp = TMPD / f"_thumb_{sid}.png"
    ok2 = cv2.imwrite(str(tmp), grid)
    assert ok2
    shutil.move(str(tmp), str(OUT / f"{sid}_3x3扫查.png"))
    print(sid, f"{n}帧 9样本 -> {sid}_3x3扫查.png")
