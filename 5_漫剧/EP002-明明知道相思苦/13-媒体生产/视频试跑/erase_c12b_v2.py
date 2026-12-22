# -*- coding: utf-8 -*-
"""C12B 版烧字擦除 v2。
FIXED：固定框+帧范围全帧 inpaint（字幕恒定镜）。
BAND：上下条带内 top-hat 局部亮提取→逐帧检测→命中擦（字幕随镜头漂移镜）。
每镜输出擦除后 4 帧复核图。
"""
import cv2, numpy as np, json, shutil, tempfile
from pathlib import Path

VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
P = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
OUTD = P / "擦字幕成品C12B"
OUTD.mkdir(exist_ok=True)
COMP = P / "_擦除定位"
TMPD = Path(tempfile.gettempdir())
PAD = 6

# --- 配置表（人工校准 v3 2026-12-11，原图 576x1024 坐标，CAL3 网格图重读）---
# FIXED: list of (f0, f1, box(x0,y0,x1,y1))
# BAND: (f0, f1, [(y0,y1), ...])
CFG = {
    "S004": {"mode": "FIXED", "rules": [
        (25, 61, (145, 665, 445, 755)),   # 都别动——
        (62, 107, (70, 675, 500, 755)),   # 你俩到底谁先表白
    ]},
    "S006": {"mode": "FIXED", "rules": [(25, 56, (200, 690, 375, 780))]},
    "S009": {"mode": "FIXED", "rules": [(5, 66, (80, 685, 495, 780))]},
    "S012": {"mode": "FIXED", "rules": [
        (9, 47, (155, 715, 425, 782)),   # 原来那天的雨
        (48, 71, (198, 715, 380, 782)),  # 一直没停
    ]},
    "S019": {"mode": "BAND", "rules": (14, 73, [(680, 825)])},
    "S020": {"mode": "FIXED", "rules": [(18, 52, (175, 690, 410, 780))]},
    "S021": {"mode": "FIXED", "rules": [(10, 55, (165, 690, 430, 780))]},
    "S022": {"mode": "BAND", "rules": (8, 39, [(685, 775)])},
    "S023": {"mode": "BAND", "rules": (3, 39, [(720, 815)])},
    "S025": {"mode": "BAND", "rules": (24, 73, [(685, 785)])},
    "S033": {"mode": "MIX",
             "fixed": [(10, 10, (125, 790, 380, 868)),    # f10 黑带上缘段
                       (11, 13, (140, 700, 435, 765))],   # f11-13 纯白检测定位（y709-754, x148-425）
             "band": (14, 73, [(675, 775)])},
    "S105": {"mode": "BAND", "rules": (14, 58, [(685, 785)])},
    "S106": {"mode": "FIXED", "rules": [(5, 32, (170, 685, 405, 800))]},
    "S110": {"mode": "BAND", "rules": (24, 56, [(680, 780)])},
    "S114": {"mode": "BAND", "rules": (5, 73, [(685, 785)])},
    "S115": {"mode": "BAND", "rules": (0, 52, [(685, 790)])},
    "S118": {"mode": "BAND", "rules": (14, 68, [(680, 780)])},
    "S119": {"mode": "BAND", "rules": (14, 68, [(690, 790)])},
    "S120": {"mode": "BAND", "rules": (66, 100, [(690, 780)])},
    "S129": {"mode": "FIXED", "rules": [(0, 33, (50, 765, 515, 850))]},
}

def band_boxes(frame, bands):
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    out = []
    for (y0, y1) in bands:
        roi = g[y0:y1, :]
        tophat = cv2.morphologyEx(roi, cv2.MORPH_TOPHAT,
                                  cv2.getStructuringElement(cv2.MORPH_RECT, (25, 25)))
        bw = cv2.threshold(tophat, 45, 255, cv2.THRESH_BINARY)[1]
        bw = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (17, 5)))
        bw = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (7, 5)))
        cnts, _ = cv2.findContours(bw, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for c in cnts:
            x, y, w, h = cv2.boundingRect(c)
            # 全尺寸字幕：行高约 55-75px（双层可到 120），w/h 下限放宽覆盖短句
            if w > 60 and 25 < h < 130 and w / h > 1.5:
                fill = bw[y:y+h, x:x+w].mean() / 255.0
                if 0.15 <= fill <= 0.92:
                    out.append((int(x), int(y0 + y), int(x + w), int(y0 + y + h)))
    return out

def erase(sid):
    cfg = CFG[sid]
    src = sorted(VO.glob(f"{sid}-EP00*-C12B-12step-576x1024*.mp4"))[-1]
    cap = cv2.VideoCapture(str(src))
    fps = cap.get(cv2.CAP_PROP_FPS)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    dst = OUTD / f"{sid}-C12B-erased.mp4"
    tmpv = TMPD / f"_er_{sid}.mp4"
    wr = cv2.VideoWriter(str(tmpv), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    hit_total = 0
    samples = {}
    for i in range(n):
        ok, f = cap.read()
        if not ok:
            break
        boxes = []
        if cfg["mode"] == "FIXED":
            for (f0, f1, box) in cfg["rules"]:
                if f0 <= i <= f1:
                    boxes.append(box)
        elif cfg["mode"] == "MIX":
            for (f0, f1, box) in cfg["fixed"]:
                if f0 <= i <= f1:
                    boxes.append(box)
            bf = cfg["band"]
            if bf[0] <= i <= bf[1]:
                boxes += band_boxes(f, bf[2])
        else:
            f0, f1, bands = cfg["rules"]
            if f0 <= i <= f1:
                boxes = band_boxes(f, bands)
        if boxes:
            m = np.zeros((h, w), np.uint8)
            for (x0, y0, x1, y1) in boxes:
                cv2.rectangle(m, (max(0, x0-PAD), max(0, y0-PAD)),
                              (min(w, x1+PAD), min(h, y1+PAD)), 255, -1)
            f = cv2.inpaint(f, m, 6, cv2.INPAINT_TELEA)
            hit_total += 1
            if len(samples) < 4:
                samples[i] = f.copy()
        wr.write(f)
    cap.release(); wr.release()
    shutil.move(str(tmpv), str(dst))
    # 复核图（擦除后）
    tiles = []
    for fi, f in sorted(samples.items()):
        g = cv2.resize(f, (288, 512))
        cv2.putText(g, f"f{fi}", (6, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        tiles.append(g)
    while len(tiles) < 4:
        tiles.append(tiles[-1].copy())
    g2 = np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])])
    t = TMPD / f"_chk_{sid}.png"
    cv2.imwrite(str(t), g2)
    shutil.move(str(t), str(COMP / f"{sid}_擦除后复核.png"))
    print(f"{sid}: {hit_total}/{n} 帧擦除 -> {dst.name}")

if __name__ == "__main__":
    import sys
    targets = sys.argv[1:] or list(CFG)
    for sid in targets:
        erase(sid)
