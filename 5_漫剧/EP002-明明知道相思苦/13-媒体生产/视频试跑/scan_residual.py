# -*- coding: utf-8 -*-
"""残留扫描：对 20 镜擦除成品用极宽松参数检测字幕带内可疑亮轮廓。
宁可误报不可漏报；可疑帧缩略拼图输出，人工逐镜看图定论。
"""
import cv2, numpy as np, sys, shutil, tempfile
from pathlib import Path

P = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
OUTD = P / "擦字幕成品C12B"
COMP = P / "_擦除定位" / "RES"
TMPD = Path(tempfile.gettempdir())
COMP.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(P))
from erase_c12b_v2 import CFG

def band_of(sid):
    """字幕带（原图坐标，±60 余量）"""
    cfg = CFG[sid]
    if cfg["mode"] == "FIXED":
        y0 = min(r[2][1] for r in cfg["rules"]) - 60
        y1 = max(r[2][3] for r in cfg["rules"]) + 60
    else:
        y0 = min(b[0] for b in cfg["rules"][2]) - 60
        y1 = max(b[1] for b in cfg["rules"][2]) + 60
    return (max(0, y0), min(1024, y1))

def loose_boxes(frame, band):
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    y0, y1 = band
    roi = g[y0:y1, :]
    tophat = cv2.morphologyEx(roi, cv2.MORPH_TOPHAT,
                              cv2.getStructuringElement(cv2.MORPH_RECT, (25, 25)))
    bw = cv2.threshold(tophat, 30, 255, cv2.THRESH_BINARY)[1]
    bw = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (25, 9)))
    cnts, _ = cv2.findContours(bw, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in cnts:
        x, y, w, h = cv2.boundingRect(c)
        # 极宽松：任何像文字行的亮块都报
        if w > 50 and 15 < h < 140 and w / h > 1.2:
            out.append((int(x), int(y0 + y), int(x + w), int(y0 + y + h)))
    return out

def scan(sid):
    band = band_of(sid)
    src = OUTD / f"{sid}-C12B-erased.mp4"
    cap = cv2.VideoCapture(str(src))
    tiles = []
    hits = []
    i = 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        boxes = loose_boxes(f, band)
        if boxes:
            hits.append(i)
            if len(tiles) < 12:
                g = cv2.resize(f, (288, 512))
                for (x0, y0b, x1, y1b) in boxes:
                    cv2.rectangle(g, (x0 // 2, y0b // 2), (x1 // 2, y1b // 2), (255, 0, 0), 2)
                cv2.putText(g, f"f{i}", (6, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                tiles.append(g)
        i += 1
    cap.release()
    n = i
    if not tiles:
        print(f"{sid}: band{band} 0/{n} 可疑 -> PASS")
        return
    tiles += tiles[-1:] * ((4 - len(tiles) % 4) % 4)
    rows = [np.hstack(tiles[k:k+2]) for k in range(0, len(tiles) - 1, 2)]
    grid = np.vstack([np.hstack(rows[k:k+2]) for k in range(0, len(rows) - 1, 2)]) if len(rows) > 2 else np.vstack(rows)
    t = TMPD / f"_res_{sid}.png"
    cv2.imwrite(str(t), grid)
    assert t.exists()
    shutil.move(str(t), str(COMP / f"{sid}_残留可疑.png"))
    print(f"{sid}: band{band} {len(hits)}/{n} 可疑帧 {hits[:20]}")

if __name__ == "__main__":
    for sid in (sys.argv[1:] or list(CFG)):
        scan(sid)
