# -*- coding: utf-8 -*-
"""安全版烧字幕：av 逐帧画字→无声 mp4，再用 ffmpeg mux 原音轨。绕开 add_stream_from_template 的 av 版本兼容坑。"""
import av, sys, re
from fractions import Fraction
from PIL import Image, ImageDraw, ImageFont

def parse_srt(path):
    txt = open(path, encoding='utf-8').read().strip()
    cues = []
    def sec(t):
        h, m, rest = t.split(':'); s, ms = rest.split(',')
        return int(h)*3600 + int(m)*60 + int(s) + int(ms)/1000
    for b in re.split(r'\n\s*\n', txt):
        L = [x for x in b.split('\n') if x.strip()]
        if len(L) < 3: continue
        a, c = L[1].split(' --> ')
        cues.append((sec(a), sec(c), '\n'.join(L[2:])))
    return cues

def main(video, srt, out_silent, size=30, margin=48, stroke=3, font_path='C:/Windows/Fonts/msyh.ttc'):
    cues = parse_srt(srt)
    inp = av.open(video)
    vs = next(s for s in inp.streams if s.type == 'video')
    fps = float(vs.average_rate)
    w, h = vs.width, vs.height
    font = ImageFont.truetype(font_path, size)
    out = av.open(out_silent, 'w')
    ovs = out.add_stream('libx264', rate=Fraction(round(fps*1000), 1000))
    ovs.width, ovs.height = w, h
    ovs.pix_fmt = 'yuv420p'
    ovs.options = {'crf': '18', 'preset': 'fast'}
    tb = vs.time_base or Fraction(1, int(fps))
    n = 0
    for frame in inp.decode(video=0):
        t = float(frame.pts * tb) if frame.pts is not None else n/fps
        img = frame.to_image().convert('RGB')
        active = [c[2] for c in cues if c[0] <= t <= c[1]]
        if active:
            d = ImageDraw.Draw(img)
            lines = '\n'.join(active).split('\n')
            lh = size + 8
            y = h - margin - lh*len(lines)
            for line in lines:
                bb = d.textbbox((0,0), line, font=font)
                x = (w - (bb[2]-bb[0]))/2
                d.text((x, y), line, font=font, fill=(255,255,255), stroke_width=stroke, stroke_fill=(0,0,0))
                y += lh
        nf = av.VideoFrame.from_image(img)
        nf.pts = frame.pts
        nf.time_base = tb
        for pkt in ovs.encode(nf):
            out.mux(pkt)
        n += 1
    for pkt in ovs.encode():
        out.mux(pkt)
    out.close(); inp.close()
    print(f'无声烧字幕完成: {n}帧 {len(cues)}条 -> {out_silent}')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3],
         int(sys.argv[4]) if len(sys.argv)>4 else 30,
         int(sys.argv[5]) if len(sys.argv)>5 else 48,
         int(sys.argv[6]) if len(sys.argv)>6 else 3)
