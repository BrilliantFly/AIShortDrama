#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""换脸画质量化诊断（C11 机器判据辅助 · 固化自 EP002《相思苦》diagnose_swap_quality.py）。

定位「变糊」与「疑似变形」镜号：
- 换脸前后 diff 阈值化+膨胀 → 脸区 mask（换脸只动脸，diff 区即脸区）。
- 脸区内 Laplacian 方差 = 清晰度指标；after/before 比值 < 阈值 = 变糊。
- diff 面积占比异常大 = 疑似换脸区域外溢/整图污染 → 疑似变形。
- 全图清晰度作对照（换脸不该动背景）。

需带 cv2/numpy 的 Python（如 ComfyUI 自带）：
  python diagnose_swap_quality.py --before-dir <frames> --after-dir <swap> \
      --out-json <诊断JSON> [--shots S001 ...] [--blur-threshold 0.9] [--diff-area 0.12]
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def find_after(swap_dir: Path, sid: str) -> Path | None:
    """兼容三种落盘命名：清洗名 S003.png / SHOT-S003.png / SaveImage 编号名 S003_00001_.png。"""
    for name in (f"{sid}.png", f"SHOT-{sid}.png"):
        p = swap_dir / name
        if p.exists():
            return p
    hits = sorted(swap_dir.glob(f"*{sid}_*.png"))
    return hits[-1] if hits else None


def imread_cn(path: Path):
    """Windows 非 ASCII 路径 cv2.imread 必挂，用 fromfile+imdecode。"""
    data = np.fromfile(str(path), dtype=np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR)


def laplacian_var(gray, mask) -> float:
    """mask 内 |Laplacian| 均值（原版口径，非方差）。"""
    lap = cv2.Laplacian(gray, cv2.CV_64F)
    v = np.abs(lap[mask > 0])
    return float(v.mean()) if v.size else 0.0


def diagnose(b, a, blur_t: float, diff_t: float) -> dict:
    """对齐 EP002 原版算法：diff>25 → 25px 膨胀=脸区 → mask 内 |lap| 均值比。"""
    diff = np.abs(b.astype(np.int16) - a.astype(np.int16)).sum(2)
    raw = (diff > 25).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))
    face_mask = cv2.dilate(raw, kernel, iterations=1)
    area_ratio = float((diff > 25).mean())
    bgray = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    agray = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
    face_before = laplacian_var(bgray, face_mask)
    face_after = laplacian_var(agray, face_mask)
    inv = (face_mask == 0)
    bg_before = laplacian_var(bgray, inv)
    bg_after = laplacian_var(agray, inv)
    ratio = face_after / max(face_before, 0.01)
    return {
        "face_sharp_before": round(face_before, 2),
        "face_sharp_after": round(face_after, 2),
        "face_sharp_ratio": round(ratio, 3),
        "bg_sharp_ratio": round(bg_after / max(bg_before, 0.01), 3),
        "diff_area_ratio": round(area_ratio, 4),
        "pixel_diff_mean": round(float(diff.mean()), 3),
        "verdict": ("变糊" if ratio < blur_t else
                    "疑似变形/外溢" if area_ratio > diff_t else "OK"),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="换脸画质量化诊断（C11 辅助）")
    ap.add_argument("--before-dir", required=True, help="换脸前起始帧目录")
    ap.add_argument("--after-dir", required=True, help="换脸后输出目录")
    ap.add_argument("--out-json", required=True, help="诊断结果 JSON 输出路径")
    ap.add_argument("--shots", nargs="*", help="只诊断指定镜（缺省扫 after-dir）")
    ap.add_argument("--blur-threshold", type=float, default=0.85,
                    help="脸区清晰度比值低于此=变糊（原版口径 0.85）")
    ap.add_argument("--diff-area", type=float, default=0.15,
                    help="diff 面积占比高于此=疑似变形/外溢（原版口径 0.15）")
    a = ap.parse_args()

    before_dir, after_dir = Path(a.before_dir), Path(a.after_dir)
    sids = [s[5:] if s.startswith("SHOT-") else s
            for s in (a.shots or sorted({p.stem.split("_")[0] for p in after_dir.glob("*.png")}))]
    report, blurry, deformed, skipped = {}, [], [], []
    for sid in sids:
        bf = None
        for pat in (f"SHOT-{sid}.png", f"{sid}.png"):
            p = before_dir / pat
            if p.exists():
                bf = p
                break
        af = find_after(after_dir, sid)
        if bf is None or af is None:
            skipped.append(sid)
            continue
        b = imread_cn(bf)
        art = imread_cn(af)
        if b is None or art is None or b.shape != art.shape:
            skipped.append(sid)
            continue
        entry = diagnose(b, art, a.blur_threshold, a.diff_area)
        if entry["verdict"] == "变糊":
            blurry.append(sid)
        elif entry["verdict"] == "疑似变形/外溢":
            deformed.append(sid)
        report[sid] = entry

    out = Path(a.out_json)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "thresholds": {"blur": a.blur_threshold, "diff_area": a.diff_area},
        "summary": {"ok": len(report) - len(blurry) - len(deformed),
                    "blurry": blurry, "deformed": deformed, "skipped": skipped},
        "shots": report}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"诊断 {len(report)} 镜：OK {len(report)-len(blurry)-len(deformed)}，"
          f"变糊 {len(blurry)} {blurry}，疑似变形 {len(deformed)} {deformed}，跳过 {len(skipped)}")
    print("-> ", out)
    return 0 if not (blurry or deformed) else 1


if __name__ == "__main__":
    raise SystemExit(main())
