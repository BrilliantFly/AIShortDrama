# -*- coding: utf-8 -*-
"""擦除11镜烧入字幕（人工网格读框）。固定框+扩边，Telea inpaint逐帧。"""
import cv2, numpy as np
from pathlib import Path
VO=Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
P=Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
OUT=P/"擦字幕成品"; OUT.mkdir(exist_ok=True)
# 镜号: (ep, [(x0,y0,x1,y1), ...])  原图576x1024坐标，人工网格读取
BOX={
 "S004":("EP001",[(180,678,405,724)]),
 "S006":("EP001",[(222,678,470,724)]),
 "S019":("EP001",[(425,336,705,380)]),
 "S021":("EP001",[(180,838,425,884)]),
 "S023":("EP001",[(115,860,170,910)]),
 "S025":("EP001",[(425,838,705,884)]),
 "S033":("EP001",[(165,668,515,714)]),
 "S106":("EP002",[(445,698,595,764)]),
 "S114":("EP002",[(415,698,705,748)]),
 "S115":("EP002",[(105,738,385,784)]),
 "S118":("EP002",[(385,826,695,874)]),
}
PAD=7
for sid,(ep,boxes) in BOX.items():
    c=sorted(VO.glob(f"{sid}-{ep}-fl2v-12step-576x1024*.mp4"))
    if not c: print(sid,"缺源"); continue
    cap=cv2.VideoCapture(str(c[-1])); fps=cap.get(cv2.CAP_PROP_FPS)
    n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    dst=OUT/f"{sid}-erased.mp4"
    wr=cv2.VideoWriter(str(dst),cv2.VideoWriter_fourcc(*"mp4v"),fps,(w,h))
    for i in range(n):
        ok,f=cap.read()
        if not ok: break
        m=np.zeros((h,w),np.uint8)
        for (x0,y0,x1,y1) in boxes:
            cv2.rectangle(m,(max(0,x0-PAD),max(0,y0-PAD)),(min(w,x1+PAD),min(h,y1+PAD)),255,-1)
        f=cv2.inpaint(f,m,6,cv2.INPAINT_TELEA)
        wr.write(f)
    cap.release(); wr.release()
    print(f"{sid}: {n}帧擦除 -> {dst.name}")
