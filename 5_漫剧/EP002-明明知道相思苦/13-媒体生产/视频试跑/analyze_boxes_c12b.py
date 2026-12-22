# -*- coding: utf-8 -*-
"""21 确认烧字镜 · C12B 版逐帧检测框 → 每镜 4 个代表帧画红框 2x2 拼图，供人工校准。"""
import cv2, numpy as np, json, shutil, tempfile
from pathlib import Path

VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
P = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
OUT = P / "_擦除定位"
TMPD = Path(tempfile.gettempdir())

SHOTS = ["S004", "S006", "S007", "S009", "S012", "S019", "S020", "S021",
         "S022", "S023", "S025", "S033", "S105", "S106", "S110", "S114",
         "S115", "S118", "S119", "S120", "S129"]

def find_loose(frame):
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    mask = cv2.inRange(g, 160, 255)
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (10, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes = []
    for c in cnts:
        x, y, bw, bh = cv2.boundingRect(c)
        if bw > 50 and 8 < bh < 70 and bw / bh > 2.0:
            boxes.append((int(x), int(y), int(x + bw), int(y + bh)))
    return boxes

def grid_img(f, boxes, fi):
    g = f.copy()
    for (x0, y0, x1, y1) in boxes:
        cv2.rectangle(g, (x0, y0), (x1, y1), (0, 0, 255), 2)
    for x in range(0, g.shape[1], 50):
        cv2.line(g, (x, 0), (x, g.shape[0]), (0, 255, 255), 1)
        if x % 100 == 0:
            cv2.putText(g, str(x), (x + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1)
    for y in range(0, g.shape[0], 50):
        cv2.line(g, (0, y), (g.shape[1], y), (0, 255, 255), 1)
        if y % 100 == 0:
            cv2.putText(g, str(y), (2, y + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1)
    cv2.putText(g, f"f{fi}", (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
    return g

result = {}
for sid in SHOTS:
    src = sorted(VO.glob(f"{sid}-EP00*-C12B-12step-576x1024*.mp4"))[-1]
    cap = cv2.VideoCapture(str(src))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    hits = {}
    frames = {}
    for i in range(n):
        ok, f = cap.read()
        if not ok:
            break
        frames[i] = f
        bs = find_loose(f)
        if bs:
            hits[i] = bs
    cap.release()
    if not hits:
        print(sid, "无命中"); continue
    his = sorted(hits)
    # 4 个代表帧（命中帧区间 25/50/75/100%），避开贴着的边缘
    picks = [his[int(len(his) * r) - 1] for r in (0.25, 0.5, 0.75, 1.0)]
    picks = sorted(set(picks))
    tiles = []
    for fi in picks:
        tiles.append(grid_img(frames[fi], hits[fi], fi))
    while len(tiles) < 4:
        tiles.append(tiles[-1].copy())
    g2 = np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])])
    t = TMPD / f"_cal_{sid}.png"
    cv2.imwrite(str(t), g2)
    shutil.move(str(t), str(OUT / f"{sid}_C12B_校准.png"))
    # 保存全帧检测数据
    result[sid] = {"src": src.name, "frames": n,
                   "per_frame": {str(k): v for k, v in hits.items()}}
    print(f"{sid}: {len(hits)}/{n} 命中, 代表帧 {picks} -> 校准图")

out = P / "_擦除定位/_C12B逐帧框.json"
t = TMPD / "_c12b_pf.json"
t.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
shutil.move(str(t), str(out))
print("json ->", out.name)
