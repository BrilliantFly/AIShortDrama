#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""换脸画质机器自检门（换脸出图后、人工逐镜审核前，路线无关）。

2026-12-10 相思苦 EP002 实战补：创作者人工审核发现「换脸后不清晰 + 部分脸变形」，
根因是 face_restore=none 被从验证期误用到生产期 + 未接 face_boost（糊，参数可修），
以及 inswapper 二维贴图对侧脸/低头 5 点失准（变形，物理限制只能规避）。
本门把这次人工抓住的问题前置成机器门，形成「机器自检 → 人工审核」闭环（同 C0/C9 结构）。

机器可查（读 diagnose_swap_quality.py 产出的诊断 JSON）：
  1. 脸区清晰度比 face_sharp_ratio < min-sharp-ratio（默认 0.85）→ FAIL（变糊）
  2. 脸区变化面积 diff_area_ratio > max-diff-area（默认 0.05）→ FAIL（换脸外溢/整图污染）
  3. 背景清晰度比 bg_sharp_ratio 偏离 1.0 超容差（默认 0.1）→ WARN（整图异常提示）
  4. pixel_diff_mean 极低（默认 <0.01）→ WARN（换脸疑未生效，留人工确认，不直接 FAIL）
  5. 换脸成品文件存在（--swap-dir 传入时逐镜核对）
  6. 人工审核报告：显式「换脸放行结论：放行/不放行」行，缺行即 FAIL（失败即阻断）

不可机检、留人工：假面感/塑料感、侧脸几何拉伸、逐镜身份一致——在前后对比总览页人工核对，
本脚本只做机械指标，不冒充图像理解。阈值来源：本次全批实测基线（修复后最低 1.238 / 修复前中位 0.7，
变糊镜 0.85 分界；变化面积全批 <3%，5% 留裕度）。

用法：
  python check_swap_quality.py --diag 换脸画质诊断.json \
      --report 换脸全批审核记录_v2.md --swap-dir <项目>/swap --out <报告落点>
  python check_swap_quality.py --diag <诊断> --no-report-check   # 仅调试绕过口，生产禁用
"""
import argparse
import json
import re
import sys
from pathlib import Path

FAIL_WORDS = ("FAIL", "未通过", "不通过", "待补")
# 机器可读放行结论行：与 check_asset_plates 同构，避免机制说明/未勾选框假阳性（F58/F66 教训）
VERDICT_RE = re.compile(
    r"^\s*[-|>]*\s*换脸放行结论\s*[：:]\s*(放行|不放行|PASS|FAIL)\s*$", re.MULTILINE)


def check_diag(rows, min_sharp, max_area, bg_tol, min_pixel):
    """逐镜核诊断指标 -> PASS/FAIL/WARN 行列表。"""
    out = []
    required = ("face_sharp_ratio", "diff_area_ratio", "bg_sharp_ratio", "pixel_diff_mean")
    for r in rows:
        sid = r.get("sid", "?")
        reasons, warns = [], []
        missing = [k for k in required if r.get(k) is None]
        if missing:
            out.append({"sid": sid, "status": "FAIL",
                        "reason": f"指标字段缺失：{', '.join(missing)}"})
            continue
        try:
            sharp = float(r["face_sharp_ratio"])
            area = float(r["diff_area_ratio"])
            bg = float(r["bg_sharp_ratio"])
            pixel = float(r["pixel_diff_mean"])
        except (TypeError, ValueError):
            out.append({"sid": sid, "status": "FAIL", "reason": "指标字段非数值"})
            continue
        if sharp < min_sharp:
            reasons.append(f"脸区清晰度比 {sharp:.3f} < {min_sharp}（变糊）")
        if area > max_area:
            reasons.append(f"脸区变化面积 {area:.3f} > {max_area}（外溢/污染）")
        if abs(bg - 1.0) > bg_tol:
            warns.append(f"背景清晰度比 {bg:.3f} 偏离 1.0（整图异常提示）")
        if 0 <= pixel < min_pixel:
            warns.append(f"pixel_diff_mean {pixel:.3f} 极低（换脸疑未生效，人工确认）")
        status = "FAIL" if reasons else ("WARN" if warns else "PASS")
        out.append({"sid": sid, "status": status,
                    "reason": "；".join(reasons + warns) or "-",
                    "face_sharp_ratio": sharp, "diff_area_ratio": area,
                    "bg_sharp_ratio": bg, "pixel_diff_mean": pixel})
    return out


def check_swap_files(swap_dir, rows):
    """逐镜核换脸成品文件存在（按诊断行的 ep/sid -> swap/<ep>/<sid>.png）。"""
    out = []
    for r in rows:
        sid, ep = r.get("sid", "?"), r.get("ep", "")
        p = Path(swap_dir) / ep / f"{sid}.png"
        out.append({"sid": sid, "file": str(p), "exists": p.exists()})
    return out


def check_manual_report(report_path, skip=False):
    if skip:
        return {"status": "SKIP", "reason": "--no-report-check：仅调试可用，生产禁用"}
    if not report_path or not Path(report_path).exists():
        return {"status": "FAIL", "reason": f"换脸人工审核报告不存在：{report_path}"}
    text = Path(report_path).read_text(encoding="utf-8", errors="replace")
    verdict = VERDICT_RE.findall(text)
    if verdict:
        last = verdict[-1]
        ok = last in ("放行", "PASS")
        return {"status": "PASS" if ok else "FAIL",
                "reason": f"显式换脸放行结论：{last}", "verdict": last}
    hits = [w for w in FAIL_WORDS if w in text]
    if hits:
        return {"status": "FAIL", "reason": f"人工报告含未通过标记：{', '.join(hits)}（无显式放行结论行）"}
    return {"status": "FAIL", "reason": "人工报告缺显式『换脸放行结论：放行/不放行』行，未签署不放行"}


def main():
    ap = argparse.ArgumentParser(description="换脸画质机器自检门（人工审核前置）")
    ap.add_argument("--diag", required=True, help="换脸画质诊断 JSON（diagnose_swap_quality.py 产出，list）")
    ap.add_argument("--report", help="人工审核报告路径；不传即 FAIL")
    ap.add_argument("--swap-dir", help="项目 swap 目录；传入则逐镜核换脸成品存在")
    ap.add_argument("--out", help="机器自检报告落点（目录）")
    ap.add_argument("--min-sharp-ratio", type=float, default=0.85, help="脸区清晰度比下限，默认 0.85")
    ap.add_argument("--max-diff-area", type=float, default=0.05, help="脸区变化面积上限，默认 0.05")
    ap.add_argument("--bg-tol", type=float, default=0.1, help="背景清晰度比偏离 1.0 容差，默认 0.1")
    ap.add_argument("--min-pixel", type=float, default=0.01, help="pixel_diff_mean 过低 WARN 阈值，默认 0.01")
    ap.add_argument("--no-report-check", action="store_true", help="仅调试绕过口，生产禁用")
    a = ap.parse_args()

    diag_path = Path(a.diag)
    if not diag_path.exists():
        print(f"[错误] 诊断 JSON 不存在：{diag_path}", file=sys.stderr)
        return 2
    try:
        rows = json.loads(diag_path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"[错误] 诊断 JSON 解析失败：{e}", file=sys.stderr)
        return 2
    if not isinstance(rows, list) or not rows:
        print("[错误] 诊断 JSON 为空或非 list——未做画质诊断不放行", file=sys.stderr)
        return 2

    metrics = check_diag(rows, a.min_sharp_ratio, a.max_diff_area, a.bg_tol, a.min_pixel)
    files = check_swap_files(a.swap_dir, rows) if a.swap_dir else []
    manual = check_manual_report(a.report, a.no_report_check)

    fails = [m for m in metrics if m["status"] == "FAIL"]
    warns = [m for m in metrics if m["status"] == "WARN"]
    missing_files = [f for f in files if not f["exists"]]
    status = ("FAIL" if fails or missing_files or manual["status"] == "FAIL"
              else ("SKIP" if manual["status"] == "SKIP" else "PASS"))

    result = {
        "tool": "check_swap_quality", "diag": str(diag_path), "rows_total": len(rows),
        "thresholds": {"min_sharp_ratio": a.min_sharp_ratio, "max_diff_area": a.max_diff_area,
                       "bg_tol": a.bg_tol, "min_pixel": a.min_pixel},
        "machine": {"pass": sum(1 for m in metrics if m["status"] == "PASS"),
                    "warn": len(warns), "fail": len(fails), "rows": metrics},
        "swap_files": {"checked": len(files), "missing": missing_files},
        "manual_report": manual,
        "status": status,
    }
    out = Path(a.out) if a.out else diag_path.parent
    out.mkdir(parents=True, exist_ok=True)
    dest = out / "_换脸画质机器自检.json"
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for m in fails:
        print(f"  FAIL {m['sid']}: {m['reason']}")
    for m in warns:
        print(f"  WARN {m['sid']}: {m['reason']}")
    for f in missing_files:
        print(f"  FAIL 缺换脸成品：{f['file']}")
    if manual["status"] == "FAIL":
        print(f"  FAIL 人工报告：{manual['reason']}")
    print(f"换脸画质自检门：{status}  机器 PASS {result['machine']['pass']} / WARN {len(warns)} / FAIL {len(fails)}"
          f"；成品核对 {len(files)-len(missing_files)}/{len(files)}；人工报告 {manual['status']}")
    print(f"报告：{dest}")
    return 1 if status == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
