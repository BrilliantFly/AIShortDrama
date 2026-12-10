#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""换脸画质量化诊断：定位「变糊」与「疑似变形」镜号。

方法：
- 换脸前后 diff 阈值化+膨胀 → 脸部区域 mask（换脸只动脸，diff 区即脸区）。
- 脸区内 Laplacian 方差 = 清晰度指标；after/before 比值 <1 = 变糊。
- diff 面积占比异常大 = 疑似换脸区域外溢/整图污染 → 疑似变形。
- 全图清晰度作为对照（换脸不该动背景）。

需用 ComfyUI 自带 Python（含 cv2/numpy）：
  /d/ComfyUI-aki-v3.2/python/python.exe diagnose_swap_quality.py
"""
import json
from pathlib import Path
import cv2
import numpy as np

PROJ = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦")
LOG = PROJ / "13-媒体生产/出图/swap_faces_log.json"
FRAMES = PROJ / "frames"
SWAP = PROJ / "swap"


def laplacian_var(gray: np.ndarray, mask: np.ndarray) -> float:
    lap = cv2.Laplacian(gray, cv2.CV_64F)
    v = np.abs(lap[mask > 0])
    return float(v.mean()) if v.size else 0.0


def diagnose(sid: str, ep: str) -> dict | None:
    bpath = FRAMES / ep / f"SHOT-{sid}.png"
    apath = SWAP / ep / f"{sid}.png"
    if not (bpath.exists() and apath.exists()):
        return None
    # cv2.imread 在 Windows 不认中文路径，用 imdecode
    b = cv2.imdecode(np.fromfile(str(bpath), dtype=np.uint8), cv2.IMREAD_COLOR)
    a = cv2.imdecode(np.fromfile(str(apath), dtype=np.uint8), cv2.IMREAD_COLOR)
    if b is None or a is None or b.shape != a.shape:
        return None
    diff = np.abs(b.astype(np.int16) - a.astype(np.int16)).sum(2)
    # 脸部 mask：diff>25 的连通变化像素，膨胀 12px 覆盖整脸
    raw = (diff > 25).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))
    face_mask = cv2.dilate(raw, kernel, iterations=1)
    # 若变化区太散，限制到变化质心周围（避免全图误判）
    area_ratio = float((diff > 25).mean())
    bg = cv2.GrayScale if False else None
    bgray = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    agray = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
    face_before = laplacian_var(bgray, face_mask)
    face_after = laplacian_var(agray, face_mask)
    # 背景对照：脸区之外
    inv = (face_mask == 0)
    bg_before = laplacian_var(bgray, inv)
    bg_after = laplacian_var(agray, inv)
    return {
        "sid": sid, "ep": ep,
        "face_sharp_before": round(face_before, 2),
        "face_sharp_after": round(face_after, 2),
        "face_sharp_ratio": round(face_after / max(face_before, 0.01), 3),
        "bg_sharp_ratio": round(bg_after / max(bg_before, 0.01), 3),
        "diff_area_ratio": round(area_ratio, 4),
        "pixel_diff_mean": round(float(diff.mean()), 3),
    }


def main():
    entries = json.loads(LOG.read_text(encoding="utf-8"))
    rows = []
    for sid, e in entries.items():
        if e.get("skip"):
            continue
        r = diagnose(sid, e["ep"])
        if r:
            rows.append(r)
    rows.sort(key=lambda r: r["face_sharp_ratio"])
    print(f"诊断 {len(rows)} 镜，按脸区清晰度比值升序（<1=变糊，越低越糊）\n")
    print(f"{'镜号':<8}{'脸清晰前':>10}{'脸清晰后':>10}{'脸比值':>8}{'背景比值':>9}{'变化面积%':>10}{'像素diff':>9}")
    for r in rows:
        print(f"{r['sid']:<8}{r['face_sharp_before']:>10.2f}{r['face_sharp_after']:>10.2f}"
              f"{r['face_sharp_ratio']:>8.3f}{r['bg_sharp_ratio']:>9.3f}"
              f"{r['diff_area_ratio']*100:>10.2f}{r['pixel_diff_mean']:>9.3f}")
    blur = [r for r in rows if r["face_sharp_ratio"] < 0.85]
    leak = [r for r in rows if r["diff_area_ratio"] > 0.15]
    print(f"\n明显变糊(<0.85): {len(blur)} 镜 {[r['sid'] for r in blur]}")
    print(f"变化面积>15%(疑似外溢/变形): {len(leak)} 镜 {[(r['sid'],r['diff_area_ratio']) for r in leak]}")
    out = PROJ / "13-媒体生产/资产审核/换脸画质诊断.json"
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n明细已存 {out}")


if __name__ == "__main__":
    main()
