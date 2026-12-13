#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""资产审核总览防漏总闸（C0 机器自检 + C10 分层总览 + C10-b 逐镜粗审的"是否已走"硬门）。

解决的根因：审核门（check_asset_plates / check_staging_coarse）虽挂在 registry N05，
但 run_quality_chain.py 的 GATES 里没有它们——走质量链也拦不住"漏出总览/漏审核"。
本门是一个聚合 FAIL-closed 总闸：出完图后没生成总览、没落审核记录，直接 FAIL，
从机制上杜绝靠人记导致的遗漏。

查项：
  1. 四类总览 HTML 存在且非空（人物/场景/道具/逐镜；按需：台账里有的层才要求）；
  2. 逐镜总览覆盖期望镜数（可选 --expect-shots）；
  3. 审核记录存在 + 有显式放行行 + 无未通过词（FAIL_WORDS）。
  4. C0 机器自检报告存在（--no-c0 可关，仅验证样本/调试用）；
  5. 换脸层放行（--skip-swap 可关，验证样本无换脸层时）。

用法：
  python check_asset_review.py --audit-dir <项目/分镜/资产> \
      [--assets-json <台账>] [--frames-json <台账>] \
      [--expect-shots N] [--no-c0] [--skip-swap] [--c0-report <路径>]
  # 产出由 build_asset_overview.py 生成；本门只读不写。

返回 0=PASS，1=FAIL。ERROR 阻断，WARN 提醒。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# 只看"结论行"的显式值，不做全文 FAIL 词扫描——避免机制说明文字
# （如"含未通过/FAIL/待补字样即 FAIL-closed"）误杀合法报告（F58/F66 教训）。
VERDICT_RE = re.compile(r"^\s*(?:审核)?放行结论\s*[:：]\s*(\S+)", re.M)
NEG_VERDICTS = {"不放行", "FAIL", "待补", "未通过", "部分通过", "待审"}
POS_VERDICTS = {"放行", "PASS", "通过"}
# 重 roll 清单：值若非"无/—/空"等，视为还有未清项
REROLL_RE = re.compile(r"^\s*[-*]?\s*(?:重 ?roll|返工)\s*清单\s*[:：]\s*(.+)$", re.M)
EMPTY_VALUES = {"无", "—", "-", "无。", "无）", "N/A", "none"}
OVERVIEW_FILES = {
    "人物": "资产总览-人物板.html",
    "场景": "资产总览-场景板.html",
    "道具": "资产总览-道具板.html",
    "锚定帧": "资产总览-锚定帧.html",
    "逐镜": "资产总览-逐镜站位粗审.html",
    "换脸": "资产总览-换脸前后对比.html",
}
# prefix 前缀 -> 层（与 build_asset_overview 一致）
LAYER_PREFIX = {
    "人物": ("IMG-CHAR", "CAST", "IMG-CAST"),
    "场景": ("IMG-LOC", "SCENE", "IMG-SCENE", "STYLE"),
    "道具": ("IMG-PROP", "PROP", "COSTUME", "IMG-COSTUME"),
}


def layers_from_ledger(assets_json: str, frames_json: str) -> set[str]:
    """从台账推断应该有哪些总览层；没给台账则默认要求四类。"""
    layers: set[str] = set()
    if assets_json:
        try:
            data = json.loads(Path(assets_json).read_text(encoding="utf-8"))
            for aid in data:
                for layer, prefixes in LAYER_PREFIX.items():
                    if aid.startswith(prefixes):
                        layers.add(layer)
                        break
        except Exception:
            pass
    if frames_json:
        layers.add("逐镜")
    return layers


def main() -> int:
    ap = argparse.ArgumentParser(description="资产审核总览防漏总闸")
    ap.add_argument("--audit-dir", required=True, help="总览审核产物目录（项目/分镜/资产）")
    ap.add_argument("--assets-json", help="资产板台账（用于推断应有哪些层）")
    ap.add_argument("--frames-json", help="首帧台账（用于推断逐镜层/镜数）")
    ap.add_argument("--expect-shots", type=int, default=0, help="逐镜总览期望覆盖镜数")
    ap.add_argument("--no-c0", action="store_true", help="跳过 C0 机器自检报告检查（验证样本/调试）")
    ap.add_argument("--c0-report", help="C0 机器自检报告路径（默认 audit-dir/_资产板机器自检.json）")
    ap.add_argument("--skip-swap", action="store_true", help="跳过换脸层放行检查（验证样本无换脸层）")
    ap.add_argument("--swap-dir", help="换脸输出目录（给了就必查 换脸 前后对比总览，C11）")
    ap.add_argument("--anchors-json", help="锚定帧计划 JSON（给了就必查 锚定帧 总览层）")
    a = ap.parse_args()

    audit = Path(a.audit_dir)
    errs: list[str] = []
    warns: list[str] = []

    # 1. 总览 HTML 存在且非空
    need = layers_from_ledger(a.assets_json, a.frames_json)
    if not need:
        need = {"人物", "场景", "道具", "逐镜"}
    if a.anchors_json:
        need.add("锚定帧")
    if a.swap_dir and not a.skip_swap:
        need.add("换脸")
    made = []
    for layer in ("人物", "场景", "道具", "锚定帧", "逐镜", "换脸"):
        if layer not in need:
            continue
        f = audit / OVERVIEW_FILES[layer]
        if not f.exists():
            errs.append(f"缺 {layer}层总览：{OVERVIEW_FILES[layer]}——C10 分层门要求出总览才放行")
            continue
        size = f.stat().st_size
        if size < 2000:
            errs.append(f"{OVERVIEW_FILES[layer]} 过小（{size} 字节）——疑为空壳，缩略图未内嵌")
        text = f.read_text(encoding="utf-8", errors="replace")
        if "base64," not in text:
            errs.append(f"{OVERVIEW_FILES[layer]} 未内嵌缩略图（无 base64）——不可脱离路径查看")
        made.append(layer)

    # 2. 逐镜覆盖
    if "逐镜" in need and a.expect_shots > 0:
        ov = audit / OVERVIEW_FILES["逐镜"]
        if ov.exists():
            t = ov.read_text(encoding="utf-8", errors="replace")
            hits = sum(1 for m in range(1, a.expect_shots + 1) if f"SHOT-EP001-{m:03d}" in t)
            if hits < a.expect_shots:
                errs.append(f"逐镜总览只覆盖 {hits}/{a.expect_shots} 镜——缺镜不放行")

    # 3. 审核记录
    reports = sorted(audit.glob("静帧审核报告_v*.md"))
    if not reports:
        errs.append("缺《静帧审核报告_vN.md》——C10 要求人工审核结论落盘，FAIL-closed")
    else:
        rec = reports[-1]
        text = rec.read_text(encoding="utf-8", errors="replace")
        # 显式放行结论行（唯一判据，避免说明文字误伤 F58/F66）
        verdicts = VERDICT_RE.findall(text)
        neg = [v for v in verdicts if v in NEG_VERDICTS]
        pos = [v for v in verdicts if v in POS_VERDICTS]
        if neg:
            errs.append(f"审核记录放行结论={neg[0]}——先清重 roll 项再放行")
        elif not pos:
            warns.append("审核记录缺显式「放行结论：放行」行——请补（模板未填）")
        # 重 roll 清单非空即拦
        for m in REROLL_RE.findall(text):
            val = m.strip().strip("）)").strip()
            if val and val not in EMPTY_VALUES and not val.startswith("填"):
                errs.append(f"重 roll 清单仍有未清项：{val[:40]}——清完再放行")

    # 4. C0 机器自检报告
    if not a.no_c0:
        c0 = Path(a.c0_report) if a.c0_report else audit / "_资产板机器自检.json"
        if not c0.exists():
            errs.append(f"缺 C0 机器自检报告：{c0.name}——C0 先于 C10，顺序不可跳（--no-c0 调试绕过）")

    # 5. 换脸层
    if not a.skip_swap:
        swap_report = audit / "换脸审核报告.md"
        if not swap_report.exists():
            warns.append("缺换脸层审核报告（C11）——无换脸层的项目用 --skip-swap")

    print(f"=== 资产审核防漏总闸：目录={audit.name}，要求层={','.join(sorted(need))}，已出={','.join(made) or '无'} ===")
    for w in warns:
        print("WARN:", w)
    if errs:
        for e in errs:
            print("ERROR:", e)
        print(f"FAIL {len(errs)} 项——未出总览/未审核，禁止进视频生成")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
