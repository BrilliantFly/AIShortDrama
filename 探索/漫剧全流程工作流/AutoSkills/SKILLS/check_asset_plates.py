#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""资产板机器自检门（chars/scenes/props 出图后、C10 人工总览审核前，路线无关）。

补 C10 门缺失的「出图后机器自检」前半段——C10 原文只要求出总览页供人工审核，
本门把机器可查项前置，形成「机器自检 → 人工审核」闭环（与 N05 静帧门 C9 同构）。

机器可查：
  1. CSV 引用覆盖：shotlist CSV 的 ref_role_sheet/ref_scene_plate/ref_costume_pair 三类引用，逐类实存；
  2. 文件存在：每个引用路径在 input-root 下真实存在；
  3. 尺寸统一：chars/props/风格帧 1024x1024，scenes 1344x768（--sizes 可覆盖）；
  4. 目录污染：chars/ 只放角色板、scenes/ 只放场景板、props/ 只放道具板，跨类即 FAIL；
  5. 人工审核报告：C10《静帧审核报告》存在且无 FAIL 词（FAIL-closed；缺失/含未通过不放行）。

不可机检、留人工：三视图构图/脚鞋地面完整性/同脸一致/无乱码字形/年代季节光线——
这些在 C10 总览页人工核对，本脚本只做机械落点，不冒充图像理解。

用法：
  python check_asset_plates.py --root <项目根> --input-root <CSV路径基准目录> \
      --csv shotlist_EP001.csv shotlist_EP002.csv --report 静帧审核报告_v1.md --out <报告落点>
  python check_asset_plates.py --root <项目根> --input-root <基准> --csv-glob 'shotlist_EP*.csv' \
      --report <报告> --out <落点> --no-report-check   # 仅调试绕过口，生产禁用
"""
import argparse
import csv
import glob as globmod
import json
import re
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    print("[错误] 需要 Pillow（用 ComfyUI 自带 python 跑）", file=sys.stderr)
    sys.exit(2)

FAIL_WORDS = ("FAIL", "未通过", "不通过", "待补")
# 机器可读放行结论行：报告显式签署此行，脚本优先认它，避免模板说明/未勾选框（☐ 不通过）假阳性。
VERDICT_RE = re.compile(r"^\s*[-|>]*\s*审核放行结论\s*[：:]\s*(放行|不放行|PASS|FAIL)\s*$", re.MULTILINE)
REF_FIELDS = ("ref_role_sheet", "ref_scene_plate", "ref_costume_pair")
# 目录污染判定：文件名关键字 -> 允许所在子目录
OWNER = {
    "CAST": {"chars"}, "SHEET": {"chars"}, "COSTUME": {"props"}, "PAIR": {"props"},
    "SCENE": {"scenes"}, "PLATE": {"scenes"},
}
DEFAULT_SIZES = {"chars": (1024, 1024), "props": (1024, 1024), "scenes": (1344, 768)}


def _cat_of(rel_path: str) -> str:
    """从引用路径取资产类别（路径倒数第二段，如 .../chars/X.png -> chars）。"""
    parts = rel_path.replace("\\", "/").split("/")
    return parts[-2] if len(parts) >= 2 else ""


def collect_refs(csv_files, input_root):
    """收集三类资产引用 -> {绝对路径: 引用来源}；返回 (refs, 无字段的CSV列表)。"""
    refs = {}
    missing_field = []
    for f in csv_files:
        p = Path(f)
        if not p.exists():
            continue
        with p.open(encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))
        if not rows:
            continue
        has_any = any(any(r.get(k) for k in REF_FIELDS) for r in rows)
        if not has_any:
            missing_field.append(p.name)
        for r in rows:
            for k in REF_FIELDS:
                v = (r.get(k) or "").strip()
                if not v:
                    continue
                # CSV 路径含项目名前缀，基准为项目上级（input-root）
                candidate = Path(v)
                if not candidate.is_absolute():
                    candidate = input_root / candidate
                refs[str(candidate)] = {"csv": p.name, "field": k}
    return refs, missing_field


def check_images(refs, sizes):
    """逐引用查存在 + 尺寸 + 目录污染。"""
    rows = []
    for raw, meta in sorted(refs.items()):
        p = Path(raw)
        reasons = []
        size_actual = None
        if not p.exists():
            reasons.append("MISSING")
        else:
            cat = _cat_of(raw)
            expect = sizes.get(cat)
            try:
                with Image.open(p) as im:
                    size_actual = im.size
                if expect and size_actual != expect:
                    reasons.append(f"SIZE {size_actual[0]}x{size_actual[1]} != {expect[0]}x{expect[1]}")
            except Exception as e:
                reasons.append(f"BROKEN_IMAGE {type(e).__name__}")
            # 目录污染：文件名关键字归属的目录 != 实际所在目录
            cat_actual = cat
            for key, owners in OWNER.items():
                if key in p.name.upper():
                    if cat_actual not in owners:
                        reasons.append(f"目录污染：文件名含 {key} 却落在 {cat_actual}/（应 {','.join(sorted(owners))}/）")
                    break
        rows.append({"file": raw, "csv": meta["csv"], "field": meta["field"],
                     "status": "FAIL" if reasons else "PASS",
                     "reason": "；".join(reasons) or "-",
                     "size": f"{size_actual[0]}x{size_actual[1]}" if size_actual else "-"})
    return rows


def check_manual_report(report_path, skip=False):
    if skip:
        return {"status": "SKIP", "reason": "--no-report-check：仅调试可用，生产禁用"}
    if not report_path or not report_path.exists():
        return {"status": "FAIL", "reason": f"C10 人工审核报告不存在：{report_path}"}
    text = report_path.read_text(encoding="utf-8", errors="replace")
    # 优先读显式放行结论行（模板说明/未勾选 ☐ 不通过 不算结论）
    verdict = VERDICT_RE.findall(text)
    if verdict:
        last = verdict[-1]
        ok = last in ("放行", "PASS")
        return {"status": "PASS" if ok else "FAIL",
                "reason": f"显式审核放行结论：{last}", "verdict": last}
    hits = [w for w in FAIL_WORDS if w in text]
    if hits:
        return {"status": "FAIL", "reason": f"人工报告含未通过标记：{', '.join(hits)}（无显式放行结论行）"}
    return {"status": "FAIL", "reason": "人工报告缺显式『审核放行结论：放行/不放行』行，未签署不放行"}


def main():
    ap = argparse.ArgumentParser(description="资产板出图后机器自检门（C10 前置）")
    ap.add_argument("--root", required=True, help="项目根目录")
    ap.add_argument("--input-root", help="CSV 引用路径的基准目录，默认 root 的父目录")
    ap.add_argument("--csv", nargs="*", default=[], help="shotlist CSV 文件（可多个）")
    ap.add_argument("--csv-glob", help="CSV 通配符，如 'shotlist_EP*.csv'（相对 root）")
    ap.add_argument("--report", help="C10 人工《静帧审核报告》路径；不传即 FAIL")
    ap.add_argument("--out", help="机器自检报告落点（目录）")
    ap.add_argument("--sizes", help="覆盖尺寸契约 JSON，如 '{\"scenes\":[1344,768]}'")
    ap.add_argument("--no-report-check", action="store_true", help="仅调试绕过口，生产禁用")
    a = ap.parse_args()

    root = Path(a.root)
    if not root.is_dir():
        print(f"[错误] 项目根不存在：{root}", file=sys.stderr)
        return 2
    input_root = Path(a.input_root) if a.input_root else root.parent
    csv_files = [Path(f) for f in a.csv]
    if a.csv_glob:
        csv_files += sorted(Path(x) for x in globmod.glob(str(root / a.csv_glob)))
    csv_files = sorted(set(csv_files))
    if not csv_files:
        print("[错误] 未提供任何 shotlist CSV（--csv / --csv-glob）", file=sys.stderr)
        return 2

    sizes = {k: tuple(v) for k, v in DEFAULT_SIZES.items()}
    if a.sizes:
        sizes.update({k: tuple(v) for k, v in json.loads(a.sizes).items()})

    refs, missing_field = collect_refs(csv_files, input_root)
    rows = check_images(refs, sizes)
    manual = check_manual_report(Path(a.report) if a.report else None, a.no_report_check)
    fails = [r for r in rows if r["status"] == "FAIL"]

    result = {
        "tool": "check_asset_plates", "root": str(root), "input_root": str(input_root),
        "csv_files": [str(f) for f in csv_files], "refs_total": len(refs),
        "csv_missing_ref_fields": missing_field,
        "machine": {"pass": len(rows) - len(fails), "fail": len(fails), "rows": rows},
        "manual_report": manual,
        "status": "FAIL" if fails or missing_field or manual["status"] == "FAIL"
                  else ("SKIP" if manual["status"] == "SKIP" else "PASS"),
    }
    out = Path(a.out) if a.out else root / "13-媒体生产" / "资产审核"
    out.mkdir(parents=True, exist_ok=True)
    dest = out / "_资产板机器自检.json"
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for r in fails:
        print(f"  FAIL {Path(r['file']).name}: {r['reason']}")
    if missing_field:
        print(f"  FAIL CSV 无资产引用字段：{', '.join(missing_field)}")
    print(f"资产板自检门：{result['status']}  机器 PASS {len(rows)-len(fails)} / FAIL {len(fails)}"
          f"；人工报告 {manual['status']}")
    print(f"报告：{dest}")
    return 1 if result["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
