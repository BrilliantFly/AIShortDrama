# -*- coding: utf-8 -*-
"""字幕框检测 v3：占空比特征过滤。
字幕 = 白笔画+黑描边混合（mask 占空比 0.35-0.85）；实心白物体（牙/鞋/墙/光斑）≈1.0；
黑板粉笔字 ≈0.1-0.3。输出每镜命中帧 + 校准图供人工核。
"""
import cv2, numpy as np, json, shutil, tempfile
from pathlib import Path

VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
P = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
OUT = P / "_擦除定位"
TMPD = Path(tempfile.gettempdir())

SHOTS = {
    "S004": (25, 107), "S006": (25, 56), "S007": (0, 90), "S009": (0, 73),
    "S012": (0, 73), "S019": (10, 73), "S020": (15, 56), "S021": (8, 56),
    "S022": (8, 39), "S023": (0, 39), "S025": (22, 73), "S033": (10, 73),
    "S105": (10, 73), "S106": (0, 39), "S110": (22, 56), "S114": (0, 73),
    "S115": (0, 56), "S118": (10, 73), "S119": (10, 73), "S120": (45, 107),
    "S129": (0, 45),
}

def find_sub(frame):
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    mask = cv2.inRange(g, 165, 255)
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (14, 3))
    m = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes = []
    H, W = g.shape
    for c in cnts:
        x, y, bw, bh = cv2.boundingRect(c)
        if not (60 <= bw <= 480 and 18 <= bh <= 60 and bw / bh > 2.0):
            continue
        roi = mask[y:y+bh, x:x+bw]
        fill = roi.mean() / 255.0
        if 0.18 <= fill <= 0.90:  # 字幕占空比（笔画+描边混合）
            boxes.append((int(x), int(y), int(x + bw), int(y + bh)))
    return boxes

def grid_img(f, boxes, fi):
    g = f.copy()
    for (x0, y0, x1, y1) in boxes:
        cv2.rectangle(g, (x0, y0), (x1, y1), (0, 0, 255), 2)
    g = cv2.resize(g, (288, 512))
    for x in range(0, 288, 50):
        cv2.line(g, (x, 0), (x, 512), (0, 255, 255), 1)
        cv2.putText(g, str(x * 2), (x + 1, 10), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 255, 255), 1)
    for y in range(0, 512, 50):
        cv2.line(g, (0, y), (288, y), (0, 255, 255), 1)
        cv2.putText(g, str(y * 2), (1, y + 10), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 255, 255), 1)
    cv2.putText(g, f"f{fi}", (6, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
    return g

result = {}
for sid, (lo, hi) in SHOTS.items():
    src = sorted(VO.glob(f"{sid}-EP00*-C12B-12step-576x1024*.mp4"))[-1]
    cap = cv2.VideoCapture(str(src))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    hi = min(hi, n - 1)
    hits = {}
    sample_frames = {}
    for i in range(lo, hi + 1):
        cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, f = cap.read()
        if not ok:
            break
        bs = find_sub(f)
        if bs:
            hits[i] = bs
            if len(sample_frames) < 4 and i in set(int(lo + (hi - lo) * r) for r in (0.2, 0.45, 0.7, 0.95)):
                sample_frames[i] = f
    cap.release()
    # 补齐 4 个样本帧
    if len(sample_frames) < 4:
        pick4 = [int(lo + (hi - lo) * r) for r in (0.2, 0.45, 0.7, 0.95)]
        if not hits:
            for fi in pick4:
                cap2 = cv2.VideoCapture(str(src))
                cap2.set(cv2.CAP_PROP_POS_FRAMES, fi)
                ok, f = cap2.read()
                cap2.release()
                if ok:
                    sample_frames[fi] = f
        else:
            ks = sorted(hits)
            for fi in [ks[len(ks)//4], ks[len(ks)//2], ks[3*len(ks)//4], ks[-1]]:
                if fi not in sample_frames and len(sample_frames) < 4:
                    cap2 = cv2.VideoCapture(str(src))
                    cap2.set(cv2.CAP_PROP_POS_FRAMES, fi)
                    ok, f = cap2.read()
                    cap2.release()
                    if ok:
                        sample_frames[fi] = f
    tiles = [grid_img(sample_frames[k], hits.get(k, []), k) for k in sorted(sample_frames)]
    while len(tiles) < 4:
        tiles.append(tiles[-1].copy())
    g2 = np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])])
    t = TMPD / f"_v3_{sid}.png"
    cv2.imwrite(str(t), g2)
    shutil.move(str(t), str(OUT / f"{sid}_v3校准.png"))
    result[sid] = {"lo": lo, "hi": hi, "n": n, "hit": len(hits),
                   "per_frame": {str(k): v for k, v in hits.items()}}
    print(f"{sid}: {len(hits)} 帧命中（范围 f{lo}-{hi}）")

out = P / "_擦除定位/_v3逐帧框.json"
t = TMPD / "_v3.json"
t.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
shutil.move(str(t), str(out))
print("json ->", out.name)
