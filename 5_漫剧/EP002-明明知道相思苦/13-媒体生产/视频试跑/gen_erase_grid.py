# -*- coding: utf-8 -*-
"""为剩余 11 个烧字镜生成网格定位图（人工读框用）。
每镜抽 4 帧均匀分布，叠加 50px 网格+刻度标注，2x2 拼图输出 _擦除定位/。
"""
import cv2, numpy as np, shutil, tempfile
from pathlib import Path

TMPD = Path(tempfile.gettempdir())  # ASCII 路径，cv2 可写

VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
P = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
OUT = P / "_擦除定位"
OUT.mkdir(exist_ok=True)

NEED = {
    "S007": "EP001", "S009": "EP001", "S012": "EP001", "S018": "EP001",
    "S020": "EP001", "S022": "EP001",
    "S105": "EP002", "S110": "EP002", "S119": "EP002", "S120": "EP002", "S129": "EP002",
}

def draw_grid(f):
    h, w = f.shape[:2]
    for x in range(0, w, 50):
        cv2.line(f, (x, 0), (x, h), (0, 255, 255), 1)
        if x % 100 == 0:
            cv2.putText(f, str(x), (x + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1)
    for y in range(0, h, 50):
        cv2.line(f, (0, y), (w, y), (0, 255, 255), 1)
        if y % 100 == 0:
            cv2.putText(f, str(y), (2, y + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1)
    return f

for sid, ep in NEED.items():
    cands = sorted(VO.glob(f"{sid}-{ep}-fl2v-12step-576x1024*.mp4"))
    if not cands:
        print(sid, "缺源"); continue
    src = cands[-1]
    cap = cv2.VideoCapture(str(src))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    picks = [int(n * r) for r in (0.2, 0.4, 0.6, 0.8)]
    tiles = []
    for fi in picks:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, f = cap.read()
        if not ok:
            continue
        f = draw_grid(f.copy())
        cv2.putText(f, f"{sid} f{fi}", (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
        tiles.append(f)
    cap.release()
    if not tiles:
        continue
    while len(tiles) < 4:
        tiles.append(np.zeros_like(tiles[0]))
    top = np.hstack([tiles[0], tiles[1]])
    bot = np.hstack([tiles[2], tiles[3]])
    grid = np.vstack([top, bot])
    dst = OUT / f"{sid}_网格定位.png"
    # cv2 中文路径问题：写 ASCII 临时目录再 shutil.move
    tmp = TMPD / f"_grid_{sid}.png"
    ok = cv2.imwrite(str(tmp), grid)
    assert ok, f"imwrite 失败 {tmp}"
    shutil.move(str(tmp), str(dst))
    print(sid, n, "帧 ->", dst.name)
