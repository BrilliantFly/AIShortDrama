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
（--strict 时 --require-location-ref 的地点条目检查亦计入 FAIL。）

第二轮审计新增（2026-12-09，均为 WARN 级新增项，不改变既有 ERROR 行为）：
  A1#6 场景框回指地点条目（opt-in，默认关闭，老项目零影响）：
    开启 --require-location-ref 后，区块头（场景框行）若未出现任一显式引用格式
    ——「地点条目：XXX」/「（地点：XXX）」/「视觉设定#XXX」→ WARN；
    场景框行含「首场」声明 → 豁免（首场建立时地点条目可能未定）；
    区块内含 `<!-- 允许 -->` → 豁免。--strict 时升 ERROR。
    判定设计：宁漏勿误，只认显式引用格式，不做名称模糊匹配。
  A1#8 简版站位人数计数（默认开启的 WARN，仅对标「简版」的区块生效）：
    解析「站位:」行——按 逗号/顿号/分号 切分，每段必须含位置词
    （左侧|右侧|中间|后方|门前|窗边|台阶|栏杆|桌旁|角落 等）才算一个主体；
    主体 ≥3 且标「简版」→ WARN（简版豁免限双人静态对话；非简版 ≥3 正常不报）；
    区块内含 `<!-- 允许 -->` → 豁免。切分后识别不出主体（0 个）视为无法判定，不报。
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

# --- A1#6：场景框回指《视觉设定》地点条目（location-and-view.md 的 Location 主数据）---
# 显式引用格式（任一即通过）：「地点条目：XXX」/「（地点：XXX）」/「视觉设定#XXX」
LOC_REF_RE = re.compile(
    r"地点条目\s*[:：]\s*\S+"
    r"|[（(]\s*地点\s*[:：]\s*[^）)]+\s*[）)]"
    r"|视觉设定\s*#\S+"
)
# 豁免标记（两个新 WARN 共用）：区块内出现即豁免
LOC_EXEMPT_MARK = "<!-- 允许 -->"
# A1#6 专用豁免：首场建立时地点条目可能未定
FIRST_SCENE_MARK = "首场"

# --- A1#8：站位人数计数 —— 位置词（保守清单，宁漏勿误；可按项目格式追加）---
POSITION_WORDS = ("左侧", "右侧", "中间", "后方", "门前", "窗边", "台阶", "栏杆",
                  "桌旁", "角落", "左边", "右边", "门口", "窗前", "桌前", "墙边",
                  "床边", "柜台", "沙发",
                  "LEFT", "RIGHT", "CENTER", "left", "right", "center")
SUBJECT_SPLIT_RE = re.compile(r"[，、；,;]")

# A1#6 开关（模块级，避免改动既有 check_block 签名；默认关闭 = 老项目零影响）
REQUIRE_LOC_REF = False
STRICT = False


def count_subjects(line: str) -> int:
    """A1#8：统计站位行主体数（保守规则）。

    仅按 逗号/顿号/分号 切分，且每段必须含位置词才算一个主体；
    识别不出主体（返回 0）视为无法判定，调用方不触发 WARN（宁漏勿误）。
    """
    n = 0
    for seg in SUBJECT_SPLIT_RE.split(line):
        if any(w in seg for w in POSITION_WORDS):
            n += 1
    return n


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

    # --- A1#8：简版区块站位人数计数（新增 WARN，仅对简版区块生效；非简版 ≥3 正常不报）---
    if simple and LOC_EXEMPT_MARK not in body:
        sline = next((l for l in body.splitlines()
                      if re.match(r"\s*站位\s*[:：]", l)), "")
        subjects = count_subjects(sline)
        if subjects >= 3:
            warns.append(f"{tag} 标了简版但站位行识别到 {subjects} 个主体（≥3）"
                         f"——简版豁免限双人静态对话，必须全图"
                         f"（如确需简版可加 `<!-- 允许 -->` 豁免）")

    # --- A1#6：场景框回指地点条目（opt-in --require-location-ref；--strict 升 ERROR）---
    if REQUIRE_LOC_REF:
        if (LOC_REF_RE.search(head) or FIRST_SCENE_MARK in head
                or LOC_EXEMPT_MARK in body):
            pass  # 显式引用 / 首场豁免 / 允许豁免
        else:
            msg = (f"{tag} 场景框行未回指《视觉设定》地点条目"
                   f"（写「地点条目：XXX」/「（地点：XXX）」/「视觉设定#XXX」任一；"
                   f"首场可标「首场」豁免，或加 `<!-- 允许 -->`）")
            if STRICT:
                errs.append(msg)
            else:
                warns.append(msg)
    return errs, warns


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="调度图完整性硬门禁（先画图后拆镜）")
    ap.add_argument("--plan", required=True, help="含调度图区块的 markdown 文档")
    ap.add_argument("--min-blocks", type=int, default=0, help="最少区块数（通常=场景数）")
    ap.add_argument("--require-location-ref", action="store_true",
                    help="A1#6（opt-in，默认关闭）：场景框行未回指《视觉设定》地点条目 → WARN")
    ap.add_argument("--strict", action="store_true",
                    help="将 --require-location-ref 的 WARN 升级为 ERROR（不影响其他既有 WARN）")
    a = ap.parse_args(argv)

    global REQUIRE_LOC_REF, STRICT
    REQUIRE_LOC_REF = a.require_location_ref
    STRICT = a.strict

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
