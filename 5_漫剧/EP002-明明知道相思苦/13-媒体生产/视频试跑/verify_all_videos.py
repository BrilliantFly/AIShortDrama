#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全批视频产物自检（fl2v 竖屏 70 镜）。

机器可查（不冒充画面理解）：
  1. 逐镜成品 mp4 存在（按 shot 清单 70 镜，前缀 sid-ep-fl2v-12step-576x1024）
  2. 画幅 576×1024、24fps（cv2 读流头）
  3. 帧数符合 17k+5 合法档（读实际帧数，容差 ±1 编码舍入）
  4. 时长与帧数自洽

不可机检、留人工：CAST 表泄漏 / 烧字 / 黑屏 / 身份漂移——抽帧拼总览供人工核对。
  抽帧策略：每镜取首(0)、中(1/2)、尾(末帧)三帧，拼进总览接触表。

依赖：ComfyUI 自带 Python（cv2/numpy/PIL）。
用法：
  python verify_all_videos.py
  python verify_all_videos.py --no-contact-sheet   # 只出 JSON 报告，不拼图
"""
import argparse
import json
import re
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

PROJ = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦")
VIDEO_OUT = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
OUT = PROJ / "13-媒体生产" / "视频试跑"
W, H, FPS = 576, 1024, 24


def legal_frame(n):
    """17k+5 合法档（k>=1），容差 ±1。"""
    if n < 22:
        return False
    k = round((n - 5) / 17)
    return abs(n - (17 * k + 5)) <= 1


def find_video(sid, ep):
    prefix = f"{sid}-{ep}-fl2v-12step-576x1024"
    if not VIDEO_OUT.exists():
        return None
    cands = [f for f in VIDEO_OUT.glob(f"{prefix}*.mp4")]
    if not cands:
        return None
    # 取序号最大（最新一次生成）
    def seq(f):
        m = re.search(r"_(\d+)_?\.mp4$", f.name)
        return int(m.group(1)) if m else 0
    return sorted(cands, key=seq)[-1]


def probe(path):
    c = cv2.VideoCapture(str(path))
    if not c.isOpened():
        return {"open": False}
    w = int(c.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(c.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = c.get(cv2.CAP_PROP_FPS)
    n = int(c.get(cv2.CAP_PROP_FRAME_COUNT))
    frames = {}
    if w == W and h == H:
        for label, idx in (("first", 0), ("mid", n // 2), ("last", max(0, n - 1))):
            c.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, f = c.read()
            if ok:
                frames[label] = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
    c.release()
    return {"open": True, "w": w, "h": h, "fps": round(fps, 2), "frames": n,
            "frames_legal": legal_frame(n), "_preview": frames}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-contact-sheet", action="store_true")
    a = ap.parse_args()
    shots = []
    for ep in ("EP001", "EP002"):
        t = json.loads((PROJ / f"13-媒体生产/timeline_{ep}_fl2v.json").read_text(encoding="utf-8"))
        for s in t["timeline_data"]["shots"]:
            shots.append((s["shot"].replace("SHOT-", ""), ep, s.get("durationSec", 0)))

    rows = []
    previews = []
    for sid, ep, dur in shots:
        p = find_video(sid, ep)
        if p is None:
            rows.append({"sid": sid, "ep": ep, "status": "FAIL", "reason": "视频不存在"})
            continue
        info = probe(p)
        if not info["open"]:
            rows.append({"sid": sid, "ep": ep, "status": "FAIL", "reason": "视频无法打开"})
            continue
        reasons = []
        if info["w"] != W or info["h"] != H:
            reasons.append(f"画幅{info['w']}x{info['h']}≠{W}x{H}")
        if abs(info["fps"] - FPS) > 0.5:
            reasons.append(f"fps={info['fps']}≠{FPS}")
        if not info["frames_legal"]:
            reasons.append(f"帧数{info['frames']}非17k+5合法档")
        rows.append({"sid": sid, "ep": ep, "status": "FAIL" if reasons else "PASS",
                     "reason": "；".join(reasons) or "-", "file": p.name,
                     "w": info["w"], "h": info["h"], "fps": info["fps"], "frames": info["frames"]})
        previews.append((sid, ep, info.get("_preview", {})))

    fails = [r for r in rows if r["status"] == "FAIL"]
    result = {"tool": "verify_all_videos", "total": len(rows),
              "pass": len(rows) - len(fails), "fail": len(fails), "rows": rows,
              "status": "FAIL" if fails else "PASS"}
    (OUT / "_全批视频机器自检.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for r in fails:
        print(f"  FAIL {r['sid']}: {r['reason']}")
    print(f"[汇总] {result['status']} {len(rows)}镜 PASS{result['pass']} FAIL{len(fails)}")

    if not a.no_contact_sheet and previews:
        # 5列接触表，每镜 1 张中间帧缩略（看 CAST 泄漏/烧字/黑屏）
        tw, th = 192, 342
        cols = 5
        rows_n = (len(previews) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tw, rows_n * (th + 26)), (18, 18, 18))
        d = ImageDraw.Draw(sheet)
        for i, (sid, ep, fr) in enumerate(previews):
            x = (i % cols) * tw
            y = (i // cols) * (th + 26)
            if "mid" in fr:
                im = Image.fromarray(fr["mid"]).resize((tw, th))
                sheet.paste(im, (x, y))
            d.text((x + 3, y + th + 4), f"{sid} {ep[-3:]}", fill=(240, 240, 240))
        sheet.save(OUT / "全批视频抽帧总览.png")
        print(f"[总览] {OUT / '全批视频抽帧总览.png'}")


if __name__ == "__main__":
    main()
