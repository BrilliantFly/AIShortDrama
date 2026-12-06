#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_blocking_plan.py — 调度图（文字版地面图）完整性硬门禁。

方法论来源：super-director/cinema-director《29_调度图圣经》（vendor/参考SKILLS 只作
阅读参考，本脚本是自有独立实现，不 import 任何 vendor 参考件；2026-12-06 吸收）。

纪律：**先画图，后拆镜。** 每场戏进分镜表之前必须有一张文字版调度图
（正俯视视角：人物站位、走位线、机位、灯位、轴线全标在图上）。
图一画，三类错误开机前就死掉：跳轴、无源之光、空间失忆。

区块识别（满足其一即为一个调度图区块）：
  - 行首 `【调度图`（全角括号开头）
  - 行首 `## 调度图` / `### 调度图` / `#### 调度图`（markdown 标题）
  - 行首 `### 调度图 ·` 等带后缀写法

每区块六要素（缺一即 FAIL）：
  1. 场景框/标题行（区块头本身）
  2. 站位行：含 `站位` 标签
  3. 机位行：含 `机位` 标签，且**必须引用镜号**（S\\d+）——无孤儿机位
  4. 灯位行：含 `灯位` 标签，且**必须写动机源括号**（`(` 或 `（`）——无源之光 = AI 感
  5. 轴线声明：含 `轴线`（简版可并入机位行）
  6. 图例/节拍/表：可选，不强制

三行简版豁免（单人场、双人静态对话场，无走位、≤2 机位）：
  区块头标 `简版`，只需 站位/机位/灯位 三行，轴线并入机位行即可。
  三人以上、有走位、打斗、群像戏**必须全图**（区块头不得标简版，
  若正文出现该类场景关键词且区块标了简版 → WARN）。

用法：
  python SKILLS/check_blocking_plan.py --plan 分镜.md --min-blocks 3
  python SKILLS/check_blocking_plan.py --plan 调度图.md          # 不限最少区块数

退出码：0 = PASS；1 = FAIL（缺区块 / 区块缺要素 / 简版越权 / 无源之光）。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

BLOCK_HEAD_RE = re.compile(r"^(?:【调度图|#{2,4}\s*调度图)")
SIMPLE_MARK = re.compile(r"简版")
AXIS_RE = re.compile(r"轴线")
# 走位/打斗/群像场景 → 不允许简版
FULL_PLAN_HINTS = ("三人", "3 人", "走位", "打斗", "群像", "多人")


def find_blocks(text: str) -> list[dict]:
    """切出调度图区块。区块 = 头行到下一个头行/文末。"""
    lines = text.splitlines()
    starts = [i for i, l in enumerate(lines) if BLOCK_HEAD_RE.match(l.strip())]
    blocks = []
    for idx, s in enumerate(starts):
        e = starts[idx + 1] if idx + 1 < len(starts) else len(lines)
        blocks.append({"head": lines[s].strip(), "body": "\n".join(lines[s:e])})
    return blocks


def check_block(b: dict) -> tuple[list[str], list[str]]:
    """返回 (errors, warns)。"""
    errs: list[str] = []
    warns: list[str] = []
    head, body = b["head"], b["body"]
    tag = head[:28]

    simple = bool(SIMPLE_MARK.search(head + body.splitlines()[0]))

    def has(label: str) -> bool:
        return bool(re.search(rf"^{re.escape(label)}\s*[:：]", body, re.M)) or \
               bool(re.search(label + r"\s*[:：]", body))

    if not has("站位"):
        errs.append(f"{tag} 缺「站位:」行")
    if not has("机位"):
        errs.append(f"{tag} 缺「机位:」行")
    else:
        # 机位必须引用镜号（无孤儿机位）
        mline = next((l for l in body.splitlines() if re.match(r"\s*机位\s*[:：]", l)), "")
        if not re.search(r"S\d+", mline):
            errs.append(f"{tag} 机位行未引用镜号（S\\d+）——无孤儿机位纪律")
        if not AXIS_RE.search(mline) and not AXIS_RE.search(body):
            errs.append(f"{tag} 缺轴线声明（机位行写「轴线=谁↔谁，机位全X侧」）")

    if not has("灯位"):
        errs.append(f"{tag} 缺「灯位:」行")
    else:
        lline = next((l for l in body.splitlines() if re.match(r"\s*灯位\s*[:：]", l)), "")
        if "(" not in lline and "（" not in lline:
            errs.append(f"{tag} 灯位行无动机源括号——无源之光（写不出实体来源的灯不许打）")

    if simple:
        for hint in FULL_PLAN_HINTS:
            if hint in body:
                warns.append(f"{tag} 标了简版但正文含「{hint}」——此类场景必须全图")
                break
    return errs, warns


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="调度图完整性硬门禁（先画图后拆镜）")
    ap.add_argument("--plan", required=True, help="含调度图区块的 markdown 文档")
    ap.add_argument("--min-blocks", type=int, default=0, help="最少区块数（通常=场景数）")
    a = ap.parse_args(argv)

    p = Path(a.plan)
    if not p.exists():
        print("FAIL: 文件不存在:", p)
        return 1
    blocks = find_blocks(p.read_text(encoding="utf-8", errors="replace"))
    errs: list[str] = []
    warns: list[str] = []

    if a.min_blocks and len(blocks) < a.min_blocks:
        errs.append(f"调度图区块只有 {len(blocks)} 个，要求 ≥{a.min_blocks}（每场一张，先画图后拆镜）")

    for b in blocks:
        e, w = check_block(b)
        errs += e
        warns += w

    print(f"=== 调度图完整性检查：{len(blocks)} 个区块 ===")
    for w in warns:
        print("WARN:", w)
    if errs:
        for e in errs:
            print("ERROR:", e)
        print(f"FAIL {len(errs)} 项")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
