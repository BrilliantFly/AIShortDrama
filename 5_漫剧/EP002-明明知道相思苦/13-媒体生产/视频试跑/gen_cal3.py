# -*- coding: utf-8 -*-
"""校准图 v3：每镜取字幕明显帧，叠加 CFG 框（红）+ 原图坐标网格刻度。
用于人工重读 20 镜字幕真实坐标（原图 576x1024 坐标系）。
"""
import cv2, numpy as np, sys
from pathlib import Path

VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
P = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
OUTD = P / "_擦除定位" / "CAL3"
OUTD.mkdir(parents=True, exist_ok=True)
TMPD = Path(__import__("tempfile").gettempdir())

sys.path.insert(0, str(P))
from erase_c12b_v2 import CFG

def cal(sid):
    cfg = CFG[sid]
    src = sorted(VO.glob(f"{sid}-EP00*-C12B-12step-576x1024*.mp4"))[-1]
    cap = cv2.VideoCapture(str(src))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    # 采样帧：FIXED 用规则帧段中点；BAND 用 f0+8（字幕应已出现）
    if cfg["mode"] == "FIXED":
        fi = (cfg["rules"][0][0] + cfg["rules"][0][1]) // 2
    else:
        fi = cfg["rules"][0] + 8
    fi = min(fi, n - 1)
    cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
    ok, f = cap.read()
    cap.release()
    assert ok, f"{sid} 读帧失败 f{fi}"
    h, w = f.shape[:2]
    # 网格刻度：每 100px 横竖线 + 原图坐标标注
    for y in range(0, h, 100):
        cv2.line(f, (0, y), (w, y), (180, 180, 180), 1)
        cv2.putText(f, str(y), (2, y + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 255), 1)
    for x in range(0, w, 100):
        cv2.line(f, (x, 0), (x, h), (180, 180, 180), 1)
        cv2.putText(f, str(x), (x + 2, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 255), 1)
    # 叠加当前 CFG 框（红）
    if cfg["mode"] == "FIXED":
        for (f0, f1, (x0, y0, x1, y1)) in cfg["rules"]:
            cv2.rectangle(f, (x0, y0), (x1, y1), (0, 0, 255), 2)
    else:
        f0, f1, bands = cfg["rules"]
        for (y0, y1) in bands:
            cv2.rectangle(f, (0, y0), (w, y1), (0, 0, 255), 2)
    cv2.putText(f, f"{sid} f{fi} ({cfg['mode']})", (6, h - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)
    t = TMPD / f"_cal3_{sid}.png"
    cv2.imwrite(str(t), f)
    assert t.exists()
    shutil_move(t, OUTD / f"{sid}_cal3.png")

def shutil_move(a, b):
    import shutil
    shutil.move(str(a), str(b))

if __name__ == "__main__":
    for sid in (sys.argv[1:] or list(CFG)):
        cal(sid)
    print("done ->", OUTD)
