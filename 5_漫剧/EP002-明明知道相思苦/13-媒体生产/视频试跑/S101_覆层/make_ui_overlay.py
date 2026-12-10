#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S101 手机弹窗镜后期中文 UI 覆层（A 裁决落盘，不改视频层、不重跑）。

S101 剧情（剧本 EP002-SC001 [画面文字]）：
  手机屏：群「老同学五年之约」——乔乔：5 年了，回来聚聚。@苏晚晴 @林向阳
  她的手指悬在「参加」按钮上，停了三秒，按下。

问题：H3 视频第 36 帧起自由生成了完整订票 App 界面，但文字是韩文
（항공권 편도 선택 / 확인）——H3 多语言文字弱点（F75），剧情需要屏幕内容，
不能锁黑屏。创作者裁决 A：后期用真实中文 UI 覆层替换屏幕内容。

做法（本脚本）：
  1. 生成中文群邀请 UI 母版（微信风格，白底、群名、乔乔消息气泡、@提及、蓝色「参加」按钮）。
  2. 逐帧检测视频里屏幕白色亮区（H3 生成的韩文 UI 背景）→ 取四角。
  3. 把中文 UI 母版做透视变换贴合到屏幕区，圆角遮罩 + 边缘羽化，覆盖韩文。
  4. 只覆盖第 36 帧起（韩文 UI 出现段）；前面灭屏/中景/手部特写不动。
  5. 合成 mp4（保留原音轨）+ 前后对比图。

依赖：ComfyUI 自带 Python（cv2/numpy/PIL）：
  D:/ComfyUI-aki-v3.2/python/python.exe make_ui_overlay.py
ffmpeg：D:/ComfyUI-aki-v3.2/ffmpeg-bin/ffmpeg.exe（合成音轨用）
"""
import argparse
import cv2
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
VIDEO = BASE.parent / "videos" / "S101-EP002-fl2v-12step-576x1024_00001_.mp4"
FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
COVER_FROM = 36          # 韩文 UI 首次出现的帧号（前面不动）
W, H = 576, 1024         # 原视频画幅

# UI 母版设计尺寸（屏幕区近似 434x369，做 2x 超采样抗锯齿）
UI_W, UI_H = 868, 738
SS = 2


def gen_ui_master(out_path):
    """生成中文群邀请 UI 母版（微信聊天风格，白底圆角屏）。"""
    w, h = UI_W * SS, UI_H * SS
    im = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(im)

    def fb(sz, bold=False):
        return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, sz * SS)

    pad = 28 * SS
    # 顶部导航栏：返回箭头 + 群名 + 成员数
    d.text((pad, 22 * SS), "‹", font=fb(52, True), fill=(60, 60, 60))
    title = "老同学五年之约"
    tf = fb(40, True)
    tw = d.textbbox((0, 0), title, font=tf)[2]
    d.text(((w - tw) // 2, 30 * SS), title, font=tf, fill=(20, 20, 20))
    sub = "5 位成员"
    sf = fb(24)
    sw = d.textbbox((0, 0), sub, font=sf)[2]
    d.text(((w - sw) // 2, 82 * SS), sub, font=sf, fill=(150, 150, 150))
    d.line([(0, 118 * SS), (w, 118 * SS)], fill=(235, 235, 235), width=2 * SS)

    # 系统提示（居中灰字）
    sysmsg = "乔乔 邀请你加入群聊"
    syf = fb(26)
    syw = d.textbbox((0, 0), sysmsg, font=syf)[2]
    d.text(((w - syw) // 2, 150 * SS), sysmsg, font=syf, fill=(160, 160, 160))

    # 乔乔消息气泡（左侧头像 + 昵称 + 气泡）
    # 头像
    ax, ay, ar = pad + 8 * SS, 220 * SS, 44 * SS
    d.ellipse([ax, ay, ax + 2 * ar, ay + 2 * ar], fill=(120, 170, 220))
    d.text((ax + 22 * SS, ay + 20 * SS), "乔", font=fb(40, True), fill=(255, 255, 255))
    # 昵称
    d.text((pad + 2 * ar + 30 * SS, 218 * SS), "乔乔", font=fb(26), fill=(120, 120, 120))
    # 气泡
    msg = "5 年了，回来聚聚。"
    mf = fb(38)
    mb = d.textbbox((0, 0), msg, font=mf)
    mw, mh = mb[2] - mb[0], mb[3] - mb[1]
    bx, by = pad + 2 * ar + 30 * SS, 262 * SS
    bw, bh = mw + 44 * SS, mh + 40 * SS
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=14 * SS,
                        fill=(245, 245, 245))
    # 气泡尖角
    d.polygon([(bx, by + 26 * SS), (bx - 12 * SS, by + 40 * SS), (bx, by + 54 * SS)],
              fill=(245, 245, 245))
    d.text((bx + 22 * SS, by + 16 * SS), msg, font=mf, fill=(20, 20, 20))
    # @提及（蓝色）
    mention = "@苏晚晴  @林向阳"
    nf = fb(30)
    d.text((bx + 22 * SS, by + bh + 20 * SS), mention, font=nf, fill=(30, 110, 220))

    # 底部「参加」按钮（微信绿 / 剧情邀约按钮，用蓝以贴近原 UI 观感）
    btn_y = h - 150 * SS
    btn = d.rounded_rectangle([pad, btn_y, w - pad, btn_y + 96 * SS],
                              radius=16 * SS, fill=(16, 122, 235))
    bf2 = fb(40, True)
    label = "参  加"
    lw = d.textbbox((0, 0), label, font=bf2)[2]
    d.text(((w - lw) // 2, btn_y + 22 * SS), label, font=bf2, fill=(255, 255, 255))

    im = im.resize((UI_W, UI_H), Image.Resampling.LANCZOS)
    # 圆角遮罩（屏幕圆角）
    mask = Image.new("L", (UI_W, UI_H), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, UI_W - 1, UI_H - 1], radius=40, fill=255)
    out = im.convert("RGBA")
    out.putalpha(mask)
    out.save(out_path)
    return out_path


def detect_screen(frame):
    """检测屏幕白色 UI 区，返回四边形角点（tl,tr,br,bl）与 bbox。"""
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    _, bw = cv2.threshold(g, 150, 255, cv2.THRESH_BINARY)
    cnts, _ = cv2.findContours(bw, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    best = None
    for ctr in cnts:
        a = cv2.contourArea(ctr)
        if a < 15000:
            continue
        x, y, w, h = cv2.boundingRect(ctr)
        # 屏幕区特征：位于画面中下部、宽高比接近 1.0~1.3
        ar = w / max(h, 1)
        if not (0.9 < ar < 1.4):
            continue
        if y < H * 0.2:
            continue
        if best is None or a > best[0]:
            best = (a, x, y, w, h)
    if best is None:
        return None
    _, x, y, w, h = best
    return np.float32([[x, y], [x + w, y], [x + w, y + h], [x, y + h]])


def overlay_ui(frame, ui_rgba, quad, feather=6):
    """把中文 UI 透视贴合到 frame 的 quad 区，圆角+羽化覆盖韩文。"""
    tl, tr, br, bl = quad
    out_w = int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl)))
    out_h = int(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr)))
    if out_w < 40 or out_h < 40:
        return frame
    # UI 母版是 PIL RGBA；cv2 合成走 BGR，需把 RGB→BGR（否则蓝色按钮变橙色）
    ui_rgb = np.array(ui_rgba)
    ui_bg = cv2.cvtColor(ui_rgb[:, :, :3], cv2.COLOR_RGB2BGR)
    ui = np.dstack([ui_bg, ui_rgb[:, :, 3]])
    ui = cv2.resize(ui, (out_w, out_h), interpolation=cv2.INTER_AREA)
    # 源四边形（UI 整图）
    src = np.float32([[0, 0], [out_w - 1, 0], [out_w - 1, out_h - 1], [0, out_h - 1]])
    M = cv2.getPerspectiveTransform(src, quad)
    warped = cv2.warpPerspective(ui, M, (W, H))
    # alpha 羽化
    alpha = warped[:, :, 3].astype(np.float32) / 255.0
    if feather > 0:
        alpha = cv2.GaussianBlur(alpha, (feather * 2 + 1, feather * 2 + 1), 0)
    alpha = np.clip(alpha, 0, 1)[:, :, None]
    ui_bgr = warped[:, :, :3]
    return (frame * (1 - alpha) + ui_bgr * alpha).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--master-only", action="store_true", help="只生成中文 UI 母版图")
    ap.add_argument("--out", help="输出目录")
    a = ap.parse_args()
    out = Path(a.out) if a.out else BASE
    out.mkdir(parents=True, exist_ok=True)

    master = out / "中文UI母版.png"
    gen_ui_master(master)
    print(f"[UI母版] {master}")
    if a.master_only:
        return

    ui_rgba = Image.open(master).convert("RGBA")
    cap = cv2.VideoCapture(str(VIDEO))
    fps = cap.get(cv2.CAP_PROP_FPS) or 24
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    writer = cv2.VideoWriter(str(out / "S101_覆层样片_无声.mp4"),
                             cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))
    n = 0
    covered = 0
    samples = {}
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if n >= COVER_FROM:
            q = detect_screen(frame)
            if q is not None:
                frame = overlay_ui(frame, ui_rgba, q)
                covered += 1
                if n in (36, 48, 60, 72, 89):
                    samples[n] = frame.copy()
        writer.write(frame)
        n += 1
    cap.release()
    writer.release()
    print(f"[覆层] 覆盖 {covered}/{total-COVER_FROM} 帧（从第{COVER_FROM}帧起）")
    # 对比图：原帧 vs 覆层帧
    cap2 = cv2.VideoCapture(str(VIDEO))
    pairs = []
    for sn in sorted(samples):
        cap2.set(cv2.CAP_PROP_POS_FRAMES, sn)
        ok, orig = cap2.read()
        if ok:
            pairs.append((sn, orig, samples[sn]))
    cap2.release()
    if pairs:
        tw, th = 288, 512
        sheet = Image.new("RGB", (len(pairs) * tw * 2, th + 30), (15, 15, 15))
        d = ImageDraw.Draw(sheet)
        for i, (sn, orig, ov) in enumerate(pairs):
            o = Image.fromarray(cv2.cvtColor(orig, cv2.COLOR_BGR2RGB)).resize((tw, th))
            v = Image.fromarray(cv2.cvtColor(ov, cv2.COLOR_BGR2RGB)).resize((tw, th))
            sheet.paste(o, (i * tw * 2, 0))
            sheet.paste(v, (i * tw * 2 + tw, 0))
            d.text((i * tw * 2 + 4, th + 6), f"F{sn} 原 / 覆层", fill=(255, 255, 255))
        sheet.save(out / "S101_覆层前后对比.png")
        print(f"[对比图] {out / 'S101_覆层前后对比.png'}")


if __name__ == "__main__":
    main()
