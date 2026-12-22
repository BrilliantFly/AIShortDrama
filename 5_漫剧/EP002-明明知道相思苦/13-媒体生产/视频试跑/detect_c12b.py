# -*- coding: utf-8 -*-
"""22 烧字镜候选 · C12B 版（成片实际源）全帧字幕条检测 + 3x3 人工扫查图。
机器只给候选，人工看图定论（区分字幕与白鞋/光斑/场景白字）。
"""
import cv2, numpy as np, json, shutil, tempfile
from pathlib import Path

VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
P = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
OUT = P / "_擦除定位"
TMPD = Path(tempfile.gettempdir())

# 22 烧字镜候选（C12b29 验收肉眼判定清单）→ concat 实际源为 C12B 版
CANDS = ["S004", "S006", "S007", "S009", "S012", "S018", "S019", "S020",
         "S021", "S022", "S023", "S025", "S033",
         "S105", "S106", "S110", "S114", "S115", "S118", "S119", "S120", "S129"]

def src_of(sid):
    c = sorted(VO.glob(f"{sid}-EP00*-C12B-12step-576x1024*.mp4"))
    return c[-1] if c else None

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

def grid_img(f):
    g = f.copy()
    for x in range(0, g.shape[1], 50):
        cv2.line(g, (x, 0), (x, g.shape[0]), (0, 255, 255), 1)
        if x % 100 == 0:
            cv2.putText(g, str(x), (x + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1)
    for y in range(0, g.shape[0], 50):
        cv2.line(g, (0, y), (g.shape[1], y), (0, 255, 255), 1)
        if y % 100 == 0:
            cv2.putText(g, str(y), (2, y + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1)
    return g

result = {}
for sid in CANDS:
    src = src_of(sid)
    if not src:
        result[sid] = {"error": "缺 C12B 源"}
        print(sid, "缺源"); continue
    cap = cv2.VideoCapture(str(src))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    hits = {}
    first_hit_img = None
    for i in range(n):
        ok, f = cap.read()
        if not ok:
            break
        bs = find_loose(f)
        if bs:
            hits[i] = bs
            if first_hit_img is None:
                first_hit_img = (i, f.copy())
    cap.release()
    # 3x3 扫查图
    cap = cv2.VideoCapture(str(src))
    picks = [int(n * r / 8) for r in range(8)] + [n - 1]
    tiles = []
    for fi in picks:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, f = cap.read()
        if not ok:
            continue
        f = cv2.resize(f, (288, 512))
        cv2.putText(f, f"f{fi}", (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)
        tiles.append(f)
    cap.release()
    while len(tiles) < 9:
        tiles.append(np.zeros_like(tiles[0]) if tiles else np.zeros((512, 288, 3), np.uint8))
    grid = np.vstack([np.hstack(tiles[i*3:(i+1)*3]) for i in range(3)])
    t = TMPD / f"_c12b_{sid}.png"
    cv2.imwrite(str(t), grid)
    shutil.move(str(t), str(OUT / f"{sid}_C12B_3x3.png"))
    # 命中帧图（首个命中帧）
    if first_hit_img:
        fi, f = first_hit_img
        t = TMPD / f"_c12bhit_{sid}.png"
        cv2.imwrite(str(t), grid_img(f))
        shutil.move(str(t), str(OUT / f"{sid}_C12B_命中f{fi}.png"))
    result[sid] = {"src": src.name, "frames": n, "hit_frames": len(hits),
                   "first_hits": {str(k): v for k, v in list(hits.items())[:3]}}
    print(f"{sid}: {len(hits)}/{n} 命中 | 首3帧框:", {k: v for k, v in list(hits.items())[:3]})

out = P / "_擦除定位/_C12B检测.json"
t = TMPD / "_c12b_detect.json"
t.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
shutil.move(str(t), str(out))
print("json ->", out.name)
