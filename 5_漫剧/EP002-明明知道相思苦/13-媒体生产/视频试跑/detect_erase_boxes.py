# -*- coding: utf-8 -*-
"""剩余 11 镜全帧字幕框检测（复用 erase_burned_subtitles.py 的 find_boxes 逻辑）。
输出每镜：命中帧数、框位置分布（合并聚类），并抽 2 个命中帧存图供人工确认。
"""
import cv2, numpy as np, json, shutil, tempfile
from pathlib import Path

VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
P = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
OUT = P / "_擦除定位"
TMPD = Path(tempfile.gettempdir())

NEED = {
    "S007": "EP001", "S009": "EP001", "S012": "EP001", "S018": "EP001",
    "S020": "EP001", "S022": "EP001",
    "S105": "EP002", "S110": "EP002", "S119": "EP002", "S120": "EP002", "S129": "EP002",
}

# 检测参数：全画面搜索白字幕条（不限底部），形态学同 erase_burned_subtitles.py
def find_boxes(frame):
    h, w = frame.shape[:2]
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    mask = cv2.inRange(g, 175, 255)
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (12, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes = []
    for c in cnts:
        x, y, bw, bh = cv2.boundingRect(c)
        if bw > 60 and 10 < bh < 60 and bw / bh > 2.5:
            boxes.append((int(x), int(y), int(x + bw), int(y + bh)))
    return boxes

def merge(boxes_list):
    """聚类相近框：I/O 坐标均值合并，返回 (x0,y0,x1,y1,命中次数)"""
    allb = [b for bl in boxes_list for b in bl]
    clusters = []
    for b in allb:
        placed = False
        for cl in clusters:
            cx0, cy0, cx1, cy1, n = cl
            # 中心距 < 60 视为同区
            bcx, bcy = (b[0]+b[2])/2, (b[1]+b[3])/2
            ccx, ccy = (cx0+cx1)/2, (cy0+cy1)/2
            if abs(bcx-ccx) < 80 and abs(bcy-ccy) < 50:
                cl[0] = min(cx0, b[0]); cl[1] = min(cy0, b[1])
                cl[2] = max(cx1, b[2]); cl[3] = max(cy1, b[3]); cl[4] += 1
                placed = True
                break
        if not placed:
            clusters.append([b[0], b[1], b[2], b[3], 1])
    return clusters

result = {}
for sid, ep in NEED.items():
    cands = sorted(VO.glob(f"{sid}-{ep}-fl2v-12step-576x1024*.mp4"))
    if not cands:
        result[sid] = {"error": "缺源"}
        continue
    src = cands[-1]
    cap = cv2.VideoCapture(str(src))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frames_boxes = []
    hit_samples = {}  # 帧号 -> 帧图（前 2 个命中帧）
    for i in range(n):
        ok, f = cap.read()
        if not ok:
            break
        bs = find_boxes(f)
        if bs:
            frames_boxes.append(bs)
            if len(hit_samples) < 2:
                hit_samples[i] = f.copy()
    cap.release()
    cl = merge(frames_boxes) if frames_boxes else []
    cl.sort(key=lambda c: -c[4])
    result[sid] = {
        "ep": ep, "frames": n, "hit_frames": len(frames_boxes),
        "clusters": [list(c) for c in cl],
    }
    # 存命中帧图（带网格）
    for fi, f in hit_samples.items():
        g = f.copy()
        for x in range(0, g.shape[1], 50):
            cv2.line(g, (x, 0), (x, g.shape[0]), (0, 255, 255), 1)
            if x % 100 == 0:
                cv2.putText(g, str(x), (x+2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1)
        for y in range(0, g.shape[0], 50):
            cv2.line(g, (0, y), (g.shape[1], y), (0, 255, 255), 1)
            if y % 100 == 0:
                cv2.putText(g, str(y), (2, y+14), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1)
        cv2.putText(g, f"{sid} f{fi}", (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
        tmp = TMPD / f"_hit_{sid}_{fi}.png"
        cv2.imwrite(str(tmp), g)
        shutil.move(str(tmp), str(OUT / f"{sid}_命中f{fi}.png"))

out_json = P / "_擦除定位/_全帧检测.json"
tmp = TMPD / "_erase_detect.json"
tmp.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
shutil.move(str(tmp), str(out_json))
for sid, v in result.items():
    if "error" in v:
        print(sid, v["error"]); continue
    print(f"{sid}: {v['hit_frames']}/{v['frames']} 帧命中 | 聚类框(命中数):", [(c[0],c[1],c[2],c[3],c[4]) for c in v["clusters"][:4]])
