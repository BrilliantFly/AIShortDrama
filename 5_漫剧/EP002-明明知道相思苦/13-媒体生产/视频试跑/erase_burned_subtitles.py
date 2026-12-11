# -*- coding: utf-8 -*-
"""擦除 H3 自发烧入画面的错字字幕（inpainting 逐帧）。
只处理人工确认过的镜号；字幕框逐帧检测+时间平滑，避免擦到衣服/桌面。
"""
import cv2, numpy as np, sys
from pathlib import Path

VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
if not VO.exists():
    VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
PROJ = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦")
OUT = PROJ / "13-媒体生产/视频试跑/擦字幕成品"
OUT.mkdir(parents=True, exist_ok=True)

# 人工确认过的镜号 + 字幕带 y 范围（576x1024 原图）
TARGET = {
    "S021": ("EP001", 690, 770),
    "S114": ("EP002", 695, 760),
    "S115": ("EP002", 700, 775),
}

def find_boxes(frame, y0, y1):
    h, w = frame.shape[:2]
    roi = frame[y0:y1, :]
    g = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    # 白色描边字幕：高亮像素，横向膨胀成条
    mask = cv2.inRange(g, 175, 255)
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (12, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes = []
    for c in cnts:
        x, y, bw, bh = cv2.boundingRect(c)
        if bw > 60 and 10 < bh < 48 and bw / bh > 3.2:
            boxes.append((x, y + y0, bw, bh))
    return boxes

def erase_one(sid, ep, y0, y1):
    cands = sorted(VO.glob(f"{sid}-{ep}-fl2v-12step-576x1024*.mp4"))
    if not cands:
        print(f"{sid}: 缺源文件"); return False
    src = cands[-1]
    cap = cv2.VideoCapture(str(src))
    fps = cap.get(cv2.CAP_PROP_FPS)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    dst = OUT / f"{sid}-erased.mp4"
    wr = cv2.VideoWriter(str(dst), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    prev = None; erased = 0
    for i in range(n):
        ok, f = cap.read()
        if not ok: break
        boxes = find_boxes(f, y0, y1)
        mf = np.zeros((h, w), np.uint8)
        used = boxes if boxes else (prev or [])
        for (x, y, bw, bh) in used:
            # 扩边 6px 覆盖描边与抗锯齿
            cv2.rectangle(mf, (max(0,x-6), max(0,y-6)), (min(w,x+bw+6), min(h,y+bh+6)), 255, -1)
        if used:
            f = cv2.inpaint(f, mf, 5, cv2.INPAINT_TELEA)
            erased += 1
        if boxes: prev = boxes
        wr.write(f)
    cap.release(); wr.release()
    print(f"{sid}: {n}帧, 擦除{erased}帧 -> {dst.name}")
    return True

if __name__ == "__main__":
    args = sys.argv[1:]
    todo = {k:v for k,v in TARGET.items() if not args or k in args}
    for sid, (ep, y0, y1) in todo.items():
        erase_one(sid, ep, y0, y1)
