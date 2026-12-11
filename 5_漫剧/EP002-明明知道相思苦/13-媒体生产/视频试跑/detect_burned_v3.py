# -*- coding: utf-8 -*-
"""全画面检测烧字：connectedComponentsWithStats 取面积/包围盒，避免 findContours 改图坑。"""
import cv2, numpy as np, json
from pathlib import Path
VO=Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
P=Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦")

def detect(frame):
    g=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
    hsv=cv2.cvtColor(frame,cv2.COLOR_BGR2HSV)
    white=((g>160)&(hsv[:,:,1]<85)).astype(np.uint8)*255
    k=cv2.getStructuringElement(cv2.MORPH_RECT,(9,3))
    conn=cv2.morphologyEx(white,cv2.MORPH_CLOSE,k)
    n,lab,stats,cents=cv2.connectedComponentsWithStats(conn,8)
    hits=[]
    for i in range(1,n):
        x,y,bw,bh,area=stats[i]
        if bw<55 or bh<12 or bh>60 or bw/bh<2.4: continue
        fill=area/(bw*bh)
        if 0.15<fill<0.92:
            hits.append((int(x),int(y),int(bw),int(bh),round(fill,2)))
    return hits

res={}
for ep in ("EP001","EP002"):
    t=json.load(open(P/f"13-媒体生产/timeline_{ep}_fl2v.json",encoding="utf-8"))
    for s in t["timeline_data"]["shots"]:
        sid=s["shot"].replace("SHOT-","")
        c=sorted(VO.glob(f"{sid}-{ep}-fl2v-12step-576x1024*.mp4"))
        if not c: continue
        cap=cv2.VideoCapture(str(c[-1])); n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        hf=0; samples=[]
        for idx in np.linspace(2,n-3,8).astype(int):
            cap.set(cv2.CAP_PROP_POS_FRAMES,int(idx)); ok,f=cap.read()
            if not ok: continue
            hh=detect(f)
            if hh: hf+=1; samples.append((int(idx),hh[:3]))
        cap.release()
        if hf>=3:
            res[sid]={"ep":ep,"hit":hf,"samples":samples}
out=P/"13-媒体生产/视频试跑/_烧字全量检测v3.json"
out.write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding="utf-8")
print("疑似烧字镜:",len(res))
for sid,v in res.items():
    print(f"  {sid}({v['ep'][-3:]}) {v['hit']}/8帧 首={v['samples'][0][1][:1]}")
