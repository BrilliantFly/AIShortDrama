#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""出图流程顺序链级锁（2026-12-22 双锁固化）：校验四批次逐层放行的凭据链完整。

解决根因：批次1/2（角色板/场景道具板）→ 批次3（首帧）→ 批次4（入库）的
「出图→自动审核→人工复核放行」闭环此前只写在规则层，执行层没有跨层顺序锁，
导致可以跳过资产板直接放行首帧（本项目曾发生）。本脚本是聚合 FAIL-closed 链锁：

  L1 资产板 C0 自检报告存在（_资产板机器自检.json）
  L2 资产板 C12 人工放行（静帧审核报告_vN.md 含显式「放行结论：放行」行）
  L3 首帧 C9 机器门禁（_静帧机器门禁.json status=PASS）
  L4 首帧放行凭据（_首帧放行凭据.json status=PASS 且 verdict=放行）
  + 时序锁：资产板放行报告 mtime <= 首帧放行凭据 mtime（防事后补审/顺序倒置）

任一级缺或不放行 → FAIL。全部 PASS 才证明四批次闭环走完，才允许进视频生成。

用法：
  python check_pipeline_order.py --asset-audit-dir <项目/分镜/资产> \
      --frames-audit-dir <项目/分镜/最终出产/审核报告> [--expect-shots N]
  # 纯只读，不写任何文件。返回 0=PASS，1=FAIL。

设计纪律：自包含（仅标准库），不 import 需 Pillow 的模块，任何 python 可跑。
已有脚本优先——本门是"跨层串接"，功能不与 C0/C9/C12/首帧闸重叠（那些各管单层）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

VERDICT_RE = re.compile(r"^\s*(?:审核)?放行结论\s*[:：]\s*(\S+)", re.M)
NEG = {"不放行", "FAIL", "待补", "未通过", "部分通过", "待审", "待审核"}
POS = {"放行", "PASS", "通过"}
ASSET_C0 = "_资产板机器自检.json"
ASSET_MANUAL_GLOB = "静帧审核报告_v*.md"
FRAMES_C9 = "_静帧机器门禁.json"
FRAMES_RECEIPT = "_首帧放行凭据.json"


def _read_json(p: Path) -> dict | None:
    try:
        return json.loads(p.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return None


def check_chain(asset_dir: Path, frames_dir: Path, expect_shots: int = 0) -> tuple[bool, list[str], str]:
    """返回 (ok, errs, 链摘要)"""
    errs: list[str] = []
    chain: list[str] = []

    # ---- L1 资产板 C0 ----
    c0 = asset_dir / ASSET_C0
    if not c0.is_file():
        errs.append(f"L1 缺资产板 C0 自检报告：{c0}")
    else:
        chain.append("L1资产板C0✓")

    # ---- L2 资产板 C12 人工放行 ----
    reports = sorted(asset_dir.glob(ASSET_MANUAL_GLOB))
    asset_report_mtime = 0
    if not reports:
        errs.append(f"L2 缺资产板人工审核报告：{ASSET_MANUAL_GLOB}")
    else:
        rec = reports[-1]
        text = rec.read_text(encoding="utf-8", errors="replace")
        v = VERDICT_RE.findall(text)
        neg = [x for x in v if x in NEG]
        pos = [x for x in v if x in POS]
        if neg:
            errs.append(f"L2 资产板放行结论={neg[0]}——批次1/2 未放行")
        elif not pos:
            errs.append("L2 资产板审核报告缺显式「放行结论：放行」行")
        else:
            asset_report_mtime = rec.stat().st_mtime_ns
            chain.append("L2资产板放行✓")

    # ---- L3 首帧 C9 机器门禁 ----
    c9 = frames_dir / FRAMES_C9
    c9data = _read_json(c9) if c9.is_file() else None
    if c9data is None:
        errs.append(f"L3 缺首帧 C9 机器门禁：{FRAMES_C9}")
    elif c9data.get("status") != "PASS":
        errs.append(f"L3 首帧 C9 门禁状态={c9data.get('status')}——机器自检未过")
    else:
        chain.append("L3首帧C9✓")

    # ---- L4 首帧放行凭据 ----
    receipt = frames_dir / FRAMES_RECEIPT
    rdata = _read_json(receipt) if receipt.is_file() else None
    if rdata is None:
        errs.append(f"L4 缺首帧放行凭据：{FRAMES_RECEIPT}")
    else:
        if rdata.get("status") != "PASS":
            errs.append(f"L4 首帧凭据状态={rdata.get('status')}")
        if rdata.get("verdict") != "放行":
            errs.append(f"L4 首帧凭据 verdict={rdata.get('verdict')}——未放行")
        ap = rdata.get("asset_prereq")
        if ap is not None and ap != "PASS":
            errs.append(f"L4 首帧凭据记录的资产板前置={ap}——放行时资产板未过")
        if not errs:
            chain.append("L4首帧放行✓")

    # ---- 时序锁：资产板放行 <= 首帧放行 ----
    if asset_report_mtime and receipt.is_file():
        if asset_report_mtime > receipt.stat().st_mtime_ns:
            errs.append("时序倒置：资产板放行报告晚于首帧放行凭据——事后补审/顺序不合法")
        else:
            chain.append("时序✓")

    # ---- 逐镜覆盖（可选）----
    if expect_shots > 0 and rdata:
        n = rdata.get("frame_count", 0)
        if n < expect_shots:
            errs.append(f"首帧凭据覆盖 {n}/{expect_shots} 镜——首帧未出齐")

    return not errs, errs, " → ".join(chain) or "无"


def main() -> int:
    ap = argparse.ArgumentParser(description="出图流程顺序链级锁（四批次闭环凭据校验，FAIL-closed）")
    ap.add_argument("--asset-audit-dir", required=True, help="资产板审核目录（项目/分镜/资产）")
    ap.add_argument("--frames-audit-dir", required=True, help="首帧审核目录（项目/分镜/最终出产/审核报告）")
    ap.add_argument("--expect-shots", type=int, default=0, help="首帧期望镜数，0=不查")
    a = ap.parse_args()

    asset_dir = Path(a.asset_audit_dir)
    frames_dir = Path(a.frames_audit_dir)
    ok, errs, summary = check_chain(asset_dir, frames_dir, a.expect_shots)
    print(f"=== 出图顺序链级锁：资产板={asset_dir.name}，首帧={frames_dir.name} ===")
    print(f"链：{summary}")
    if errs:
        for e in errs:
            print("ERROR:", e)
        print(f"FAIL {len(errs)} 项——四批次闭环未走完，禁止进视频生成")
        return 1
    print("PASS 四批次闭环完整，允许进视频生成")
    return 0


if __name__ == "__main__":
    sys.exit(main())
