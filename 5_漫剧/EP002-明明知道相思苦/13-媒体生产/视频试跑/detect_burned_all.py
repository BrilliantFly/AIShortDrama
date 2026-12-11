# -*- coding: utf-8 -*-
"""全量检测视频里烧入的字幕：白字+深描边的横向字条。
判据：下部区域高亮像素簇，长宽比>2.5，簇内高亮占比20-75%(排除白裙/墙面实心块)。
"""
import cv2, numpy as np, json
from pathlib import Path
VO=Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
P=Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦")

def detect(frame):
    h,w=frame.shape[:2]
    roi=frame[int(h*0.55):int(h*0.88),:]
    g=cv2.cvtColor(roi,cv2.COLOR_BGR2GRAY)
    # 高亮且低饱和(白字)
    hsv=cv2.cvtColor(roi,cv2.COLOR_BGR2HSV)
    white=((g>185)&(hsv[:,:,1]<70)).astype(np.uint8)*255
    k=cv2.getStructuringElement(cv2.MORPH_RECT,(10,3))
    conn=cv2.morphologyEx(white,cv2.MORPH_CLOSE,k)
    cnts,_=cv2.findContours(conn,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    hits=[]
    for c in cnts:
        x,y,bw,bh=cv2.boundingRect(c)
        if bw<70 or bh<14 or bh>50 or bw/bh<2.6: continue
        # 簇内高亮占比
        sub=white[y:y+bh,x:x+bw]
        ratio=np.count_nonzero(sub)/(sub.size*255)
        if 0.18<ratio<0.80:
            hits.append((x,y+int(h*0.55),bw,bh,round(ratio,2)))
    return hits

results={}
for ep in ("EP001","EP002"):
    t=json.load(open(P/f"13-媒体生产/timeline_{ep}_fl2v.json",encoding="utf-8"))
    for s in t["timeline_data"]["shots"]:
        sid=s["shot"].replace("SHOT-","")
        c=sorted(VO.glob(f"{sid}-{ep}-fl2v-12step-576x1024*.mp4"))
        if not c: continue
        cap=cv2.VideoCapture(str(c[-1])); n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        hitframes=0; sample=[]
        for idx in np.linspace(0,n-1,6).astype(int):
            cap.set(cv2.CAP_PROP_POS_FRAMES,int(idx)); ok,f=cap.read()
            if not ok: continue
            hh=detect(f)
            if hh: hitframes+=1; sample.append((int(idx),hh[:2]))
        cap.release()
        if hitframes>=2:
            results[sid]={"ep":ep,"hit":hitframes,"sample":sample}
out=P/"13-媒体生产/视频试跑/_烧字全量检测.json"
out.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
print("疑似烧字镜:",len(results))
for sid,v in results.items():
    print(f"  {sid}({v['ep'][-3:]}) {v['hit']}/6帧", v["sample"][:1])
