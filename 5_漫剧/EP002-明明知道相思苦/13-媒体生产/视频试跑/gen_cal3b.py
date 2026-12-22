# -*- coding: utf-8 -*-
"""补拍校准帧：python gen_cal3b.py S004:85 S012:40"""
import sys
import cv2
from pathlib import Path

VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
OUTD = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑/_擦除定位/CAL3")
TMPD = Path(__import__("tempfile").gettempdir())

for arg in sys.argv[1:]:
    sid, fi = arg.split(":")
    fi = int(fi)
    src = sorted(VO.glob(f"{sid}-EP00*-C12B-12step-576x1024*.mp4"))[-1]
    cap = cv2.VideoCapture(str(src))
    cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
    ok, f = cap.read()
    cap.release()
    assert ok, f"{sid} f{fi} 读帧失败"
    h, w = f.shape[:2]
    for y in range(0, h, 100):
        cv2.line(f, (0, y), (w, y), (180, 180, 180), 1)
        cv2.putText(f, str(y), (2, y + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 255), 1)
    for x in range(0, w, 100):
        cv2.line(f, (x, 0), (x, h), (180, 180, 180), 1)
        cv2.putText(f, str(x), (x + 2, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 255), 1)
    cv2.putText(f, f"{sid} f{fi}", (6, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)
    t = TMPD / f"_cal3b_{sid}_{fi}.png"
    cv2.imwrite(str(t), f)
    assert t.exists()
    import shutil
    shutil.move(str(t), str(OUTD / f"{sid}_cal3b_f{fi}.png"))
    print(sid, fi, "ok")
