#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统一字幕烧录（PIL 逐帧绘制 + av 保留原音轨）。

背景：imageio-ffmpeg 的精简 ffmpeg 无 drawtext/libass 滤镜，故用 PIL 逐帧绘制字幕，
再用 av 写回视频流，音频流直接 copy（不重编码）。

用法（用 ComfyUI 的 python 跑，需 av + Pillow）：
  python burn_subtitles.py --video 底片.mp4 --srt 台词字幕.srt --out 成片.mp4
  python burn_subtitles.py --video 底片.mp4 --srt 台词字幕.srt --out 成片.mp4 \
      --font C:/Windows/Fonts/msyhbd.ttc --size 30 --margin 40

SRT 格式（标准）：序号 / 00:00:05,150 --> 00:00:07,900 / 台词 / 空行。
"""
from __future__ import annotations
import argparse, re, sys
from fractions import Fraction
from pathlib import Path

try:
    import av
    from PIL import Image, ImageDraw, ImageFont
except ImportError as e:
    # 用 ComfyUI 的 python 跑（需 av + Pillow）；--help 在无依赖环境仍可用
    if '--help' not in sys.argv and '-h' not in sys.argv:
        raise SystemExit(
            f"[缺失依赖] {e}。请用 ComfyUI 的 python 运行，或 pip install av Pillow 后重试。"
        )
    av = None
    Image = ImageDraw = ImageFont = None


def parse_srt(path: Path):
    txt = path.read_text(encoding='utf-8-sig')
    blocks = re.split(r'\n\s*\n', txt.strip())
    cues = []
    for b in blocks:
        lines = [l for l in b.splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        m = re.search(r'(\d\d):(\d\d):(\d\d)[,.](\d+)\s*-->\s*(\d\d):(\d\d):(\d\d)[,.](\d+)', lines[1])
        if not m:
            continue
        g = m.groups()
        def sec(h, mi, s, ms):
            return int(h) * 3600 + int(mi) * 60 + int(s) + int(ms) / (10 ** len(ms))
        start = sec(g[0], g[1], g[2], g[3])
        end = sec(g[4], g[5], g[6], g[7])
        cues.append((start, end, '\n'.join(lines[2:])))
    return cues


def ms_to_t(t: float) -> str:
    h = int(t // 3600); m = int((t % 3600) // 60); s = int(t % 60); ms = int((t % 1) * 1000)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'


def main():
    ap = argparse.ArgumentParser(description='统一字幕烧录（PIL + av）')
    ap.add_argument('--video', type=Path, required=True)
    ap.add_argument('--srt', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--font', default='C:/Windows/Fonts/msyhbd.ttc')
    ap.add_argument('--size', type=int, default=30, help='字号（相对 720p 宽960）')
    ap.add_argument('--margin', type=int, default=48, help='字幕底边距像素')
    ap.add_argument('--stroke', type=int, default=3, help='描边宽度')
    args = ap.parse_args()

    cues = parse_srt(args.srt)
    print(f'载入 {len(cues)} 条字幕：')
    for s, e, t in cues:
        print(f'  {ms_to_t(s)} --> {ms_to_t(e)}  {t}')

    inp = av.open(str(args.video))
    vs = next(s for s in inp.streams if s.type == 'video')
    fps = float(vs.average_rate)
    w, h = vs.width, vs.height
    font = ImageFont.truetype(args.font, args.size)

    out = av.open(str(args.out), 'w')
    ovs = out.add_stream('libx264', rate=Fraction(round(fps * 1000), 1000))
    ovs.width, ovs.height = w, h
    ovs.pix_fmt = 'yuv420p'
    ovs.options = {'crf': '18', 'preset': 'medium'}
    # 音频流直接 copy
    oas = {}
    for s in inp.streams:
        if s.type == 'audio':
            oas[s.index] = out.add_stream_from_template(s)

    frame_idx = 0
    n = 0
    # 单 demux 循环：视频包解码→画字幕→编码；音频包直接重映射 mux（保真原音轨）
    for packet in inp.demux():
        if packet.stream.type == 'video':
            for frame in packet.decode():
                pts = frame.pts if frame.pts is not None else frame_idx
                tb = float(vs.time_base) if vs.time_base else (1.0 / fps)
                t = float(pts) * tb
                img = frame.to_image().convert('RGB')
                active = [c[2] for c in cues if c[0] <= t <= c[1]]
                if active:
                    d = ImageDraw.Draw(img)
                    lines = '\n'.join(active).split('\n')
                    line_h = args.size + 8
                    y = h - args.margin - line_h * len(lines)
                    for line in lines:
                        bb = d.textbbox((0, 0), line, font=font)
                        tw = bb[2] - bb[0]
                        x = (w - tw) / 2
                        d.text((x, y), line, font=font, fill=(255, 255, 255),
                               stroke_width=args.stroke, stroke_fill=(0, 0, 0))
                        y += line_h
                n += 1
                newframe = av.VideoFrame.from_image(img)
                newframe.pts = pts
                newframe.time_base = vs.time_base
                for pkt in ovs.encode(newframe):
                    out.mux(pkt)
                frame_idx += 1
        elif packet.stream.type == 'audio':
            if packet.dts is None:
                continue
            packet.stream = oas[packet.stream.index]
            out.mux(packet)

    for pkt in ovs.encode():
        out.mux(pkt)

    out.close()
    inp.close()
    print(f'完成：{args.out}（{n} 帧，{len(cues)} 条字幕）')


if __name__ == '__main__':
    main()
