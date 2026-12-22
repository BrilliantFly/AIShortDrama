# -*- coding: utf-8 -*-
"""21 镜 C12B 版 2x2 校准图（50% 缩放，279 帧范围代表帧，检测框红框+S105/S106 低阈值）。"""
import cv2, numpy as np, json, shutil, tempfile
from pathlib import Path

VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
P = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
OUT = P / "_擦除定位"
TMPD = Path(tempfile.gettempdir())

# sid: (帧范围提示, 阈值)  帧范围来自 3x3 人工判读
SHOTS = {
    "S004": ((30, 107), 160),   # 都别动——/你俩到底谁先表白 f30+
    "S006": ((28, 56), 160),    # 没的事 f28+
    "S007": ((20, 70), 160),    # 片名 f20-f70?
    "S009": ((5, 68), 160),     # 片名 f5-f68
    "S012": ((5, 68), 160),     # 原来那天的雨/一直没停
    "S019": ((14, 73), 160),    # 档案馆文职上月考上了
    "S020": ((18, 52), 160),    # 挺好 稳当
    "S021": ((10, 56), 160),    # 你那个也挺好
    "S022": ((10, 39), 160),    # 敬——
    "S023": ((5, 32), 160),     # 敬前程
    "S025": ((24, 73), 160),    # 你那边有雨伞拿着
    "S033": ((14, 73), 160),    # 原来那天……/他看的是我
    "S105": ((14, 64), 140),    # 你们俩该不会—
    "S106": ((0, 39), 140),     # 别瞎说+乱码
    "S110": ((24, 56), 160),    # 向阳你钱包掉了！
    "S114": ((5, 73), 160),     # 老票根也当宝啊/乱码
    "S115": ((3, 52), 160),     # 来来来喝酒喝酒——
    "S118": ((14, 68), 160),    # 你呢档案馆坐了五年
    "S119": ((14, 68), 160),    # 我以为你早放下了
    "S120": ((50, 107), 160),   # 我以为是你先放的
    "S129": ((0, 40), 160),     # 经过几许细思量——
}

def find(frame, thr):
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    mask = cv2.inRange(g, thr, 255)
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (18, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes = []
    for c in cnts:
        x, y, bw, bh = cv2.boundingRect(c)
        if bw > 40 and 8 < bh < 60 and bw / bh > 1.8:
            boxes.append((int(x), int(y), int(x + bw), int(y + bh)))
    return boxes

def grid_img(f, boxes, fi):
    g = f.copy()
    for (x0, y0, x1, y1) in boxes:
        cv2.rectangle(g, (x0, y0), (x1, y1), (0, 0, 255), 2)
    g = cv2.resize(g, (288, 512))
    # 缩放后网格刻度：原图 100px = 缩放 50px
    for x in range(0, 288, 50):
        cv2.line(g, (x, 0), (x, 512), (0, 255, 255), 1)
        cv2.putText(g, str(x * 2), (x + 1, 10), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 255, 255), 1)
    for y in range(0, 512, 50):
        cv2.line(g, (0, y), (288, y), (0, 255, 255), 1)
        cv2.putText(g, str(y * 2), (1, y + 10), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 255, 255), 1)
    cv2.putText(g, f"f{fi}", (6, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
    return g

meta = {}
for sid, (fr, thr) in SHOTS.items():
    src = sorted(VO.glob(f"{sid}-EP00*-C12B-12step-576x1024*.mp4"))[-1]
    cap = cv2.VideoCapture(str(src))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    lo, hi = max(0, fr[0]), min(n - 1, fr[1])
    picks = [int(lo + (hi - lo) * r) for r in (0.15, 0.4, 0.65, 0.9)]
    tiles = []
    for fi in picks:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, f = cap.read()
        if not ok:
            continue
        tiles.append(grid_img(f, find(f, thr), fi))
    cap.release()
    while len(tiles) < 4:
        tiles.append(tiles[-1].copy())
    g2 = np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])])
    t = TMPD / f"_cal2_{sid}.png"
    cv2.imwrite(str(t), g2)
    shutil.move(str(t), str(OUT / f"{sid}_校准2.png"))
    meta[sid] = {"n": n, "picks": picks, "thr": thr}
    print(sid, f"n={n} picks={picks}")

t = TMPD / "_cal2_meta.json"
t.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
shutil.move(str(t), str(P / "_擦除定位/_校准2meta.json"))
