# -*- coding: utf-8 -*-
"""宽松参数复核 10 镜（防漏检）+ S129 逐帧精确定位烧字框。"""
import cv2, numpy as np, json, shutil, tempfile
from pathlib import Path

VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
P = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
TMPD = Path(tempfile.gettempdir())

RECHECK = {
    "S007": "EP001", "S009": "EP001", "S012": "EP001", "S018": "EP001",
    "S020": "EP001", "S022": "EP001",
    "S105": "EP002", "S110": "EP002", "S119": "EP002", "S120": "EP002",
}

def find_loose(frame):
    h, w = frame.shape[:2]
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    mask = cv2.inRange(g, 160, 255)
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (10, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes = []
    for c in cnts:
        x, y, bw, bh = cv2.boundingRect(c)
        if bw > 50 and 8 < bh < 70 and bw / bh > 2.0:
            boxes.append((int(x), int(y), int(x + bw), int(y + bh)))
    return boxes

print("== 10 镜宽松复核（帧宽 x 帧高条状白色区域）==")
for sid, ep in RECHECK.items():
    cands = sorted(VO.glob(f"{sid}-{ep}-fl2v-12step-576x1024*.mp4"))
    src = cands[-1]
    cap = cv2.VideoCapture(str(src))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    hits = {}
    for i in range(n):
        ok, f = cap.read()
        if not ok:
            break
        bs = find_loose(f)
        if bs:
            hits[i] = bs
    cap.release()
    print(f"{sid}: {len(hits)}/{n} 帧命中", {k: v for k, v in list(hits.items())[:5]})

print("== S129 逐帧检测 ==")
cands = sorted(VO.glob("S129-EP002-fl2v-12step-576x1024*.mp4"))
src = cands[-1]
cap = cv2.VideoCapture(str(src))
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
frames = {}
for i in range(n):
    ok, f = cap.read()
    if not ok:
        break
    bs = find_loose(f)
    if bs:
        frames[i] = bs
cap.release()
out = {str(k): v for k, v in frames.items()}
t = TMPD / "_s129.json"
t.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
shutil.move(str(t), str(P / "_擦除定位/S129_逐帧框.json"))
print(f"S129: {len(frames)}/{n} 帧命中")
for k in sorted(frames):
    print(f"  f{k}: {frames[k]}")
