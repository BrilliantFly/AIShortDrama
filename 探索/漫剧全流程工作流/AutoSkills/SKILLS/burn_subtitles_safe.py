# -*- coding: utf-8 -*-
"""烧字幕安全版（固化自 EP002 burn_subtitles_safe，参数化通用）。

av 逐帧画字→无声 mp4，再用 ffmpeg mux 原音轨。绕开 add_stream_from_template
的 av 版本兼容坑（EP002 实测）。

用法：
  python burn_subtitles_safe.py --video <in.mp4> --srt <字幕.srt> --out <无声.mp4>
      [--size 30] [--margin 48] [--stroke 3] [--font <字体路径或省略用系统默认>]
烧完接音轨（ffmpeg -i 无声.mp4 -i 原音轨.mp4 -c copy -map 0:v -map 1:a out.mp4），
由后期链 audio_tighten/concat_xfade 统一处理，本脚本只管画面层。
"""
import argparse
import os
import re
import sys
from fractions import Fraction
from pathlib import Path


def default_font():
    """系统中文字体：WINDIR 环境变量拼 Fonts/msyh.ttc，跨机不写盘符字面量。"""
    windir = os.environ.get("WINDIR") or os.environ.get("SystemRoot")
    if windir:
        candidate = Path(windir) / "Fonts" / "msyh.ttc"
        if candidate.is_file():
            return str(candidate)
    return "msyh.ttc"  # PIL 按字体名在系统字体目录查找


def parse_srt(path):
    txt = open(path, encoding='utf-8').read().strip()
    cues = []

    def sec(t):
        h, m, rest = t.split(':')
        s, ms = rest.split(',')
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

    for b in re.split(r'\n\s*\n', txt):
        L = [x for x in b.split('\n') if x.strip()]
        if len(L) < 3:
            continue
        a, c = L[1].split(' --> ')
        cues.append((sec(a), sec(c), '\n'.join(L[2:])))
    return cues


def burn(video, srt, out_silent, size=30, margin=48, stroke=3,
         font_path=None):
    font_path = font_path or default_font()
    import av
    from PIL import Image, ImageDraw, ImageFont
    cues = parse_srt(srt)
    inp = av.open(video)
    vs = next(s for s in inp.streams if s.type == 'video')
    fps = float(vs.average_rate)
    w, h = vs.width, vs.height
    font = ImageFont.truetype(font_path, size)
    out = av.open(out_silent, 'w')
    ovs = out.add_stream('libx264', rate=Fraction(round(fps * 1000), 1000))
    ovs.width, ovs.height = w, h
    ovs.pix_fmt = 'yuv420p'
    ovs.options = {'crf': '18', 'preset': 'fast'}
    tb = vs.time_base or Fraction(1, int(fps))
    n = 0
    for frame in inp.decode(video=0):
        t = float(frame.pts * tb) if frame.pts is not None else n / fps
        img = frame.to_image().convert('RGB')
        active = [c[2] for c in cues if c[0] <= t <= c[1]]
        if active:
            d = ImageDraw.Draw(img)
            lines = '\n'.join(active).split('\n')
            lh = size + 8
            y = h - margin - lh * len(lines)
            for line in lines:
                bb = d.textbbox((0, 0), line, font=font)
                x = (w - (bb[2] - bb[0])) / 2
                d.text((x, y), line, font=font, fill=(255, 255, 255),
                       stroke_width=stroke, stroke_fill=(0, 0, 0))
                y += lh
        nf = av.VideoFrame.from_image(img)
        nf.pts = frame.pts
        nf.time_base = tb
        for pkt in ovs.encode(nf):
            out.mux(pkt)
        n += 1
    for pkt in ovs.encode():
        out.mux(pkt)
    out.close()
    inp.close()
    print(f'无声烧字幕完成: {n}帧 {len(cues)}条 -> {out_silent}')


def main():
    ap = argparse.ArgumentParser(description="安全版烧字幕（无声视频，音轨由后期链 mux）")
    ap.add_argument("--video", required=True)
    ap.add_argument("--srt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", type=int, default=30)
    ap.add_argument("--margin", type=int, default=48)
    ap.add_argument("--stroke", type=int, default=3)
    ap.add_argument("--font", default=None, help="字体路径；缺省用系统 WINDIR/Fonts/msyh.ttc")
    a = ap.parse_args()
    burn(a.video, a.srt, a.out, a.size, a.margin, a.stroke, a.font)


if __name__ == "__main__":
    main()
