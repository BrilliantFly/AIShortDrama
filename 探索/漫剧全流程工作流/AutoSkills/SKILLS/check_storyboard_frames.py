#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N5 静帧出图审核硬门禁（fl2v §5.10b 声明的「不可跳过」环节，路线无关）。

把 vendor 原版 check_storyboard_frames.py 的 EP001 硬编码 EXPECT/SIZE 改成参数化：
  - --frames   静帧目录（*.png）
  - --expect   镜号->期望可见人数 JSON（可选；不给则只查尺寸与资产污染）
  - --size     期望像素，默认 1344x768
  - --report   人工《静帧审核报告_vN.md》路径；缺失或含 FAIL 即 FAIL-closed
  - --out      机器报告与审核总览落点，默认 <frames>/../out

机器可查：文件存在、尺寸一致、文件名污染（SHEET/PAIR/BOARD）、人工报告存在且无 FAIL。
人数/身份/几何/动作/全身入镜仍需 ViewImage 人工审片，本脚本产出待审总览图。

用法：
  python check_storyboard_frames.py --frames <静帧目录> \
      --expect expect.json --props props.json --report out/静帧审核报告_v1.md --out out
"""
import argparse
import json
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:
    print("[错误] 需要 Pillow（用 ComfyUI 自带 python 跑）", file=sys.stderr)
    sys.exit(2)

POLLUTE = ("SHEET", "PAIR", "BOARD")
FAIL_WORDS = ("FAIL", "未通过", "不通过", "待补")


def check_frames(frames, expect, size, out):
    rows = []
    for sid, want in expect.items():
        p = frames / f"{sid}.png"
        if not p.exists():
            rows.append({"shot": sid, "status": "FAIL", "reason": "MISSING", "expect": want})
            continue
        with Image.open(p) as im:
            actual = im.size
        reasons = []
        if actual != size:
            reasons.append(f"SIZE {actual[0]}x{actual[1]} != {size[0]}x{size[1]}")
        if any(k in p.name.upper() for k in POLLUTE):
            reasons.append("资产污染：文件名含拼图标记")
        rows.append({"shot": sid, "status": "FAIL" if reasons else "PASS",
                     "reason": "；".join(reasons) or "-", "expect": want,
                     "size": f"{actual[0]}x{actual[1]}"})
    if not expect:
        for p in sorted(frames.glob("*.png")):
            with Image.open(p) as im:
                actual = im.size
            reasons = []
            if actual != size:
                reasons.append(f"SIZE {actual[0]}x{actual[1]} != {size[0]}x{size[1]}")
            if any(k in p.name.upper() for k in POLLUTE):
                reasons.append("资产污染：文件名含拼图标记")
            rows.append({"shot": p.stem, "status": "FAIL" if reasons else "PASS",
                         "reason": "；".join(reasons) or "-", "expect": None,
                         "size": f"{actual[0]}x{actual[1]}"})
    return rows


def make_contact_sheet(frames, out):
    files = sorted(frames.glob("*.png"))
    if not files:
        return None
    w, h, cols = 360, 205, 3
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (w * cols, (h + 24) * rows), "white")
    dr = ImageDraw.Draw(sheet)
    for i, p in enumerate(files):
        with Image.open(p) as im:
            im = im.convert("RGB")
            im.thumbnail((w, h))
            x = (i % cols) * w + (w - im.width) // 2
            y = (i // cols) * (h + 24) + 22
            sheet.paste(im, (x, y))
            dr.text(((i % cols) * w + 4, (i // cols) * (h + 24) + 4), p.stem, fill="black")
    dest = out / "_审核总览.png"
    sheet.save(dest)
    return dest


def check_props(text, props):
    """逐镜检查人工报告是否写明关键道具核验（EP001「两杯咖啡」事故防线）。"""
    fails = []
    lines = text.splitlines()
    for sid, names in props.items():
        starts = [i for i, line in enumerate(lines) if sid in line]
        if not starts:
            fails.append(f"{sid}: 人工报告无该镜核验行")
            continue
        start = starts[-1]
        end = len(lines)
        for j in range(start + 1, len(lines)):
            stripped = lines[j].lstrip("# ").strip()
            if (lines[j].startswith("#") or
                    (stripped.startswith("SHOT-") and stripped.split()[0] != sid)):
                end = j
                break
        chunk = "\n".join(lines[start:end])
        for name in names:
            if str(name) not in chunk:
                fails.append(f"{sid}: 未核验关键道具 {name}")
    return fails


def check_manual_report(report_path, skip=False, props=None):
    if skip:
        return {"status": "SKIP", "reason": "--no-report-check：仅调试可用，生产禁用的绕过口"}
    if not report_path or not report_path.exists():
        return {"status": "FAIL", "reason": f"人工静帧审核报告不存在：{report_path}"}
    text = report_path.read_text(encoding="utf-8", errors="replace")
    hits = [w for w in FAIL_WORDS if w in text]
    if hits:
        return {"status": "FAIL", "reason": f"人工报告含未通过标记：{', '.join(hits)}"}
    result = {"status": "PASS", "reason": str(report_path)}
    if props:
        fails = check_props(text, props)
        result["props_checked"] = bool(props)
        result["props_fail"] = fails
        if fails:
            result["status"] = "FAIL"
            result["reason"] = "关键道具未逐镜核验：" + "；".join(fails)
    return result


def main():
    ap = argparse.ArgumentParser(description="N5 静帧出图审核硬门禁")
    ap.add_argument("--frames", required=True, help="静帧目录")
    ap.add_argument("--expect", help="镜号->期望人数 JSON（可选）")
    ap.add_argument("--props", help="镜号->关键道具列表 JSON（可选，EP001 两杯咖啡事故防线）")
    ap.add_argument("--size", default="1344x768", help="期望像素，默认 1344x768")
    ap.add_argument("--report", help="人工静帧审核报告路径；不传即 FAIL")
    ap.add_argument("--out", help="机器报告与总览落点，默认 <frames>/../out")
    ap.add_argument("--no-report-check", action="store_true", help="仅调试用的绕过口")
    a = ap.parse_args()

    frames = Path(a.frames)
    if not frames.is_dir():
        print(f"[错误] 静帧目录不存在：{frames}", file=sys.stderr)
        return 2
    out = Path(a.out) if a.out else frames.parent / "out"
    out.mkdir(parents=True, exist_ok=True)
    expect = json.loads(Path(a.expect).read_text(encoding="utf-8")) if a.expect else {}
    props = json.loads(Path(a.props).read_text(encoding="utf-8")) if a.props else {}
    w, h = (int(x) for x in a.size.lower().split("x"))

    rows = check_frames(frames, expect, (w, h), out)
    manual = check_manual_report(Path(a.report) if a.report else None, a.no_report_check, props)
    sheet = make_contact_sheet(frames, out)
    fails = [r for r in rows if r["status"] == "FAIL"]
    result = {"tool": "check_storyboard_frames", "frames": str(frames),
              "expect_specified": bool(expect), "size": f"{w}x{h}",
              "machine": {"pass": len(rows) - len(fails), "fail": len(fails), "rows": rows},
              "manual_report": manual, "contact_sheet": str(sheet) if sheet else None,
              "status": "FAIL" if fails or manual["status"] == "FAIL" else
                        ("SKIP" if manual["status"] == "SKIP" else "PASS")}
    dest = out / "_静帧机器门禁.json"
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for r in rows:
        if r["status"] == "FAIL":
            print(f"  FAIL {r['shot']}: {r['reason']}")
    print(f"静帧门禁：{result['status']}  机器 PASS {len(rows) - len(fails)} / FAIL {len(fails)}"
          f"；人工报告 {manual['status']}")
    print(f"待人工 ViewImage：{len(list(frames.glob('*.png')))} 张 -> {sheet}")
    print(f"报告：{dest}")
    return 1 if result["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
