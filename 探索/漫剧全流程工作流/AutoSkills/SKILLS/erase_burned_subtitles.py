#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""烧字字幕擦除驱动（烧字修复模式 · 固化自 EP002《相思苦》erase_burned_subtitles.py）。

H3 偶发自发烧入画面的错字字幕的修复路径：cv2 inpainting 逐帧擦除。
只处理**人工确认过**的镜号（计划 JSON 明确列出），字幕框逐帧检测 + 上一帧记忆平滑，
避免擦到衣服/桌面。产出 <sid>-erased.mp4。

用法（需带 cv2/numpy 的 Python，如 ComfyUI 自带）：
  python erase_burned_subtitles.py --plan <擦除计划.json> --out-dir <输出目录>

计划 JSON（项目专属内容走计划，不改脚本）：
  {
    "S021": {"video": "output/相思苦/视频试跑/S021-EP001-*.mp4", "y0": 690, "y1": 770},
    "S114": {"video": "$PROJECT_ROOT/视频/S114-EP002-*.mp4", "y0": 695, "y1": 760}
  }
  video 支持通配符（取 mtime 最新）；y0/y1 = 字幕带纵向范围（按源视频分辨率标定）。
  --only S021 S114 可只跑子集。
"""
from __future__ import annotations
import argparse
import glob
import json
import sys
from pathlib import Path

import cv2
import numpy as np


def find_boxes(frame, y0: int, y1: int):
    """字幕带内白色描边字幕框检测：高亮像素 + 横向膨胀成条。"""
    h, w = frame.shape[:2]
    roi = frame[y0:y1, :]
    g = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    mask = cv2.inRange(g, 175, 255)
    k = cv2.getStructingElement(cv2.MORPH_RECT, (12, 3)) if hasattr(cv2, "getStructingElement") \
        else cv2.getStructuringElement(cv2.MORPH_RECT, (12, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes = []
    for c in cnts:
        x, y, bw, bh = cv2.boundingRect(c)
        if bw > 60 and 10 < bh < 48 and bw / bh > 3.2:
            boxes.append((x, y + y0, bw, bh))
    return boxes


def erase_one(video: Path, y0: int, y1: int, out_dir: Path, sid: str) -> bool:
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        print(f"{sid}: 打不开 {video}")
        return False
    fps = cap.get(cv2.CAP_PROP_FPS)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out_dir.mkdir(parents=True, exist_ok=True)
    dst = out_dir / f"{sid}-erased.mp4"
    wr = cv2.VideoWriter(str(dst), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    prev = None
    erased = 0
    for _ in range(n):
        ok, f = cap.read()
        if not ok:
            break
        boxes = find_boxes(f, y0, y1)
        mf = np.zeros((h, w), np.uint8)
        used = boxes if boxes else (prev or [])
        for (x, y, bw, bh) in used:
            # 扩边 6px 覆盖描边与抗锯齿
            cv2.rectangle(mf, (max(0, x - 6), max(0, y - 6)),
                          (min(w, x + bw + 6), min(h, y + bh + 6)), 255, -1)
        if used:
            f = cv2.inpaint(f, mf, 5, cv2.INPAINT_TELEA)
            erased += 1
        if boxes:
            prev = boxes
        wr.write(f)
    cap.release()
    wr.release()
    print(f"{sid}: {n} 帧, 擦除 {erased} 帧 -> {dst.name}")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description="烧字字幕擦除驱动（烧字修复模式）")
    ap.add_argument("--plan", required=True, help="擦除计划 JSON：{SID:{video,y0,y1}}")
    ap.add_argument("--out-dir", required=True, help="擦除成品输出目录")
    ap.add_argument("--only", nargs="*", help="只跑指定镜（缺省全跑计划）")
    a = ap.parse_args()

    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    todo = {k: v for k, v in plan.items() if not a.only or k in a.only}
    if not todo:
        print("计划为空或 --only 无匹配")
        return 1
    out_dir = Path(a.out_dir)
    fails = []
    for sid, spec in todo.items():
        pat = spec["video"]
        hits = sorted(glob.glob(pat), key=lambda p: Path(p).stat().st_mtime)
        if not hits:
            print(f"{sid}: 缺源文件 {pat}")
            fails.append(sid)
            continue
        ok = erase_one(Path(hits[-1]), int(spec["y0"]), int(spec["y1"]), out_dir, sid)
        if not ok:
            fails.append(sid)
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
