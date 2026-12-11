# -*- coding: utf-8 -*-
"""cv2 逐帧烧字幕 -> 无声mp4；音轨由 ffmpeg 后mux。绕开 av mux 兼容坑。"""
import cv2, sys, re
from PIL import Image, ImageDraw, ImageFont
import numpy as np

def parse_srt(path):
    txt = open(path, encoding='utf-8').read().strip()
    cues=[]
    def sec(t):
        h,m,rest=t.split(':'); s,ms=rest.split(','); return int(h)*3600+int(m)*60+int(s)+int(ms)/1000
    for b in re.split(r'\n\s*\n',txt):
        L=[x for x in b.split('\n') if x.strip()]
        if len(L)<3: continue
        a,c=L[1].split(' --> ')
        cues.append((sec(a),sec(c),'\n'.join(L[2:])))
    return cues

def main(video,srt,out,size=30,margin=48,stroke=3,font_path='C:/Windows/Fonts/msyh.ttc'):
    cues=parse_srt(srt)
    cap=cv2.VideoCapture(video)
    fps=cap.get(cv2.CAP_PROP_FPS); n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    wr=cv2.VideoWriter(out,cv2.VideoWriter_fourcc(*'mp4v'),fps,(w,h))
    font=ImageFont.truetype(font_path,size)
    idx=0; drawn=0
    while True:
        ok,f=cap.read()
        if not ok: break
        t=idx/fps
        active=[c[2] for c in cues if c[0]<=t<=c[1]]
        if active:
            img=Image.fromarray(cv2.cvtColor(f,cv2.COLOR_BGR2RGB))
            d=ImageDraw.Draw(img)
            lines='\n'.join(active).split('\n'); lh=size+8
            y=h-margin-lh*len(lines)
            for line in lines:
                bb=d.textbbox((0,0),line,font=font)
                x=(w-(bb[2]-bb[0]))/2
                d.text((x,y),line,font=font,fill=(255,255,255),stroke_width=stroke,stroke_fill=(0,0,0))
                y+=lh
            f=cv2.cvtColor(np.array(img),cv2.COLOR_RGB2BGR); drawn+=1
        wr.write(f); idx+=1
    cap.release(); wr.release()
    print(f'完成 {idx}帧, 画字{drawn}帧, {len(cues)}条 -> {out}')

if __name__=='__main__':
    main(sys.argv[1],sys.argv[2],sys.argv[3],
         int(sys.argv[4]) if len(sys.argv)>4 else 30,
         int(sys.argv[5]) if len(sys.argv)>5 else 48,
         int(sys.argv[6]) if len(sys.argv)>6 else 3)
