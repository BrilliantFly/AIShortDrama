#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""首帧放行硬闸：出图 → 机器自检 → 审核总览 → 人工放行 → 凭据 → 才许渲染。

固化自 2026-12-22《只只与桃花眼》EP001 复审事故：出图后跳过自动审核与总览人工审核
直接渲染，审核在成片后才补跑（时序倒置），缺陷流入成片。经验库 §91 F124/F126。

两模式：
  --audit   出图后执行：机器自检 + 生成总览 + 校验人工结论行 + 时序 + 帧签名 → 写放行凭据
  --verify  渲染前执行：只校验凭据有效/帧签名匹配/报告仍有效 → 不写任何文件

判据（F126：只读结论行，不全文扫 FAIL 词）：
  1. 机器自检全部 PASS（存在/尺寸/文件名污染），复用 check_storyboard_frames。
  2. 人工报告必须有显式「放行结论：放行」行；待审/不放行/缺行一律 FAIL。
  3. 重 roll / 返工清单仍有未清项 → FAIL。
  4. 报告 mtime 必须 >= 全部首帧 mtime —— 防"事前空模板"或"事后补审"。
  5. 帧签名（数量 + 各文件名/size/mtime_ns）锁进凭据；放行后改帧 → verify FAIL。
  6. 【门级锁 2026-12-22】给了 --asset-audit-dir 时，写首帧放行凭据前强制校验
     资产板层已放行：C0 机器自检报告存在 + 人工审核报告含显式「放行结论：放行」行。
     缺任一 → FAIL，禁止跳过批次1/2直接放行首帧。不给参数则 SKIP（老项目/直出路线兼容）。

用法：
  python check_frames_release_gate.py --audit --frames <dir> --size 768x1344 \
      --expect-shots 48 --report <人工审核报告.md> --out <审核目录> \
      [--asset-audit-dir <项目/分镜/资产>]
  python check_frames_release_gate.py --verify --frames <dir> --out <审核目录>
返回 0=PASS，1=FAIL（FAIL-closed）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

try:
    import check_storyboard_frames as csf
except ImportError:
    print("[错误] 需与 check_storyboard_frames.py 同目录或用 ComfyUI python 运行", file=sys.stderr)
    sys.exit(2)

VERDICT_RE = re.compile(r"^\s*(?:审核)?放行结论\s*[:：]\s*(\S+)", re.M)
NEG = {"不放行", "FAIL", "待补", "未通过", "部分通过", "待审", "待审核"}
POS = {"放行", "PASS", "通过"}
REROLL_RE = re.compile(r"^\s*[-*]?\s*(?:重 ?roll|返工)\s*清单\s*[:：]\s*(.+)$", re.M)
EMPTY = {"无", "—", "-", "无。", "N/A", "none"}
RECEIPT = "_首帧放行凭据.json"
# 门级锁：资产板层前置产物（与 check_asset_review.py 的命名契约一致）
ASSET_C0_REPORT = "_资产板机器自检.json"
ASSET_MANUAL_GLOB = "静帧审核报告_v*.md"


def verify_asset_prereq(asset_dir: Path) -> tuple[bool, list[str]]:
    """门级锁：首帧放行前，资产板层必须先过 C0 自检 + C12 人工放行。

    依据 00-项目路由 F196 关口④ + 05-视觉资产 C0/C12「顺序不可跳」。
    缺 C0 报告或缺人工放行结论行 → FAIL，堵住"跳过批次1/2直接冲首帧"的漏洞。
    """
    errs: list[str] = []
    if not asset_dir or not asset_dir.is_dir():
        return False, [f"资产审核目录不存在：{asset_dir}——批次1/2（角色板/场景道具板）未出"]
    c0 = asset_dir / ASSET_C0_REPORT
    if not c0.exists():
        errs.append(f"缺 C0 机器自检报告：{c0.name}——资产板出图后须先过 C0 机器门")
    reports = sorted(asset_dir.glob(ASSET_MANUAL_GLOB))
    if not reports:
        errs.append(f"缺资产板人工审核报告：{ASSET_MANUAL_GLOB}——C12 要求人工放行结论落盘")
    else:
        rec = reports[-1]
        text = rec.read_text(encoding="utf-8", errors="replace")
        verdicts = VERDICT_RE.findall(text)
        neg = [v for v in verdicts if v in NEG]
        pos = [v for v in verdicts if v in POS]
        if neg:
            errs.append(f"资产板放行结论={neg[0]}——批次1/2 未放行，禁止放行首帧")
        elif not pos:
            errs.append("资产板审核报告缺显式「放行结论：放行」行——C12 未放行，禁止放行首帧")
    return not errs, errs


def frame_signature(frames: Path) -> dict:
    rows = []
    for p in sorted(frames.glob("*.png")):
        st = p.stat()
        rows.append((p.name, st.st_size, st.st_mtime_ns))
    blob = json.dumps(rows, ensure_ascii=False).encode("utf-8")
    return {
        "count": len(rows),
        "sha256": hashlib.sha256(blob).hexdigest(),
        "max_mtime_ns": max((r[2] for r in rows), default=0),
    }


def verify_report(report: Path, expect_shots: int, frames: Path) -> tuple[bool, list[str]]:
    if not report or not report.exists():
        return False, [f"人工审核报告不存在：{report}"]
    text = report.read_text(encoding="utf-8", errors="replace")
    errs: list[str] = []

    verdicts = VERDICT_RE.findall(text)
    neg = [v for v in verdicts if v in NEG]
    pos = [v for v in verdicts if v in POS]
    if neg:
        errs.append(f"放行结论={neg[0]}——未放行，禁止渲染")
    elif not pos:
        errs.append("缺显式「放行结论：放行」行——模板未填，FAIL-closed")

    for m in REROLL_RE.findall(text):
        v = m.strip().strip("）)").strip()
        if v and v not in EMPTY and not v.startswith("填"):
            errs.append(f"返工清单仍有未清项：{v[:40]}")

    if expect_shots > 0:
        covered = 0
        for a, b in re.findall(r"(\d+)\s*/\s*(\d+)", text):
            covered = max(covered, int(a))
        if covered < expect_shots:
            errs.append(f"人工报告逐镜覆盖声明 {covered}/{expect_shots}——未逐镜审核")

    sig = frame_signature(frames)
    if sig["count"] and report.stat().st_mtime_ns < sig["max_mtime_ns"]:
        errs.append("报告 mtime 早于首帧 mtime——事前空模板或事后补审，顺序不合法")
    return not errs, errs


def audit(args) -> int:
    frames = Path(args.frames)
    out = Path(args.out)
    report = Path(args.report)
    if not frames.is_dir():
        print(f"[GATE FAIL] 静帧目录不存在：{frames}", file=sys.stderr)
        return 1
    out.mkdir(parents=True, exist_ok=True)
    w, h = (int(x) for x in args.size.lower().split("x"))

    rows = csf.check_frames(frames, {}, (w, h), out)
    sheet = csf.make_contact_sheet(frames, out)
    fails = [r for r in rows if r["status"] == "FAIL"]
    if fails:
        for r in fails[:10]:
            print(f"  MACHINE FAIL {r['shot']}: {r['reason']}", file=sys.stderr)
        print(f"[GATE FAIL] 机器自检 {len(fails)} 项未过", file=sys.stderr)
        return 1
    print(f"机器自检 PASS {len(rows)}/{len(rows)}；审核总览：{sheet}")

    ok, errs = verify_report(report, args.expect_shots, frames)
    if not ok:
        for e in errs:
            print(f"  MANUAL FAIL {e}", file=sys.stderr)
        print("[GATE FAIL] 人工放行未过，未写凭据", file=sys.stderr)
        return 1

    # 门级锁：资产板层前置（给了 --asset-audit-dir 才强制，老项目/直出路线兼容）
    asset_ok = None
    if getattr(args, "asset_audit_dir", None):
        adir = Path(args.asset_audit_dir)
        aok, aerrs = verify_asset_prereq(adir)
        if not aok:
            for e in aerrs:
                print(f"  ASSET-PREREQ FAIL {e}", file=sys.stderr)
            print("[GATE FAIL] 资产板层未放行——批次1/2 未过，禁止放行首帧（顺序不可跳）", file=sys.stderr)
            return 1
        print(f"资产板层前置 PASS：{adir}")
        asset_ok = True

    sig = frame_signature(frames)
    receipt = {
        "tool": "check_frames_release_gate",
        "status": "PASS",
        "frames_dir": str(frames),
        "frame_count": sig["count"],
        "frame_signature": sig["sha256"],
        "report": str(report),
        "report_mtime_ns": report.stat().st_mtime_ns,
        "verdict": "放行",
        "overview": str(sheet) if sheet else None,
        "asset_prereq": ("PASS" if asset_ok else "N/A-legacy"),
        "asset_audit_dir": str(args.asset_audit_dir) if getattr(args, "asset_audit_dir", None) else None,
        "gate_time": datetime.now().isoformat(timespec="seconds"),
    }
    dest = out / RECEIPT
    dest.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[GATE PASS] 放行凭据已写：{dest}（{sig['count']} 帧，签名 {sig['sha256'][:12]}）")
    return 0


def verify(args) -> int:
    frames = Path(args.frames)
    out = Path(args.out)
    rp = out / RECEIPT
    if not rp.exists():
        print(f"[RENDER BLOCK] 缺放行凭据 {rp.name}——先跑 --audit 完成机器自检+总览人工审核", file=sys.stderr)
        return 1
    r = json.loads(rp.read_text(encoding="utf-8", errors="replace"))
    if r.get("status") != "PASS":
        print(f"[RENDER BLOCK] 凭据状态={r.get('status')}——非 PASS", file=sys.stderr)
        return 1
    cur = frame_signature(frames)
    if cur["count"] != r["frame_count"] or cur["sha256"] != r["frame_signature"]:
        print(f"[RENDER BLOCK] 帧签名不符：凭据 {r['frame_count']} 帧/{r['frame_signature'][:12]}，"
              f"当前 {cur['count']} 帧/{cur['sha256'][:12]}——放行后改过帧，必须重审", file=sys.stderr)
        return 1
    ok, errs = verify_report(Path(r["report"]), args.expect_shots, frames)
    if not ok:
        for e in errs:
            print(f"[RENDER BLOCK] {e}", file=sys.stderr)
        return 1
    print(f"[GATE VERIFY PASS] 凭据有效：{cur['count']} 帧，签名 {cur['sha256'][:12]}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="首帧放行硬闸（渲染前 FAIL-closed）")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--audit", action="store_true", help="出图后：自检+总览+人工结论+写凭据")
    mode.add_argument("--verify", action="store_true", help="渲染前：只校验凭据，不写")
    ap.add_argument("--frames", required=True, help="首帧目录")
    ap.add_argument("--size", default="1344x768", help="期望像素，默认 1344x768")
    ap.add_argument("--expect-shots", type=int, default=0, help="人工报告逐镜覆盖声明下限，0=不查")
    ap.add_argument("--report", help="人工审核报告路径（--audit 必填）")
    ap.add_argument("--out", required=True, help="审核产物目录（凭据落点）")
    ap.add_argument("--asset-audit-dir", help="资产板审核目录（项目/分镜/资产）；给了则 --audit 前强制校验资产板层 C0+C12 已放行")
    a = ap.parse_args()
    if a.audit and not a.report:
        print("[错误] --audit 需 --report", file=sys.stderr)
        return 2
    return audit(a) if a.audit else verify(a)


if __name__ == "__main__":
    sys.exit(main())
