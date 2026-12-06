#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_frame_pairing.py — 首尾帧/边界衔接门禁（边界台账完整性 + 出入画方向）。

方法论来源：super-director《25_剪辑衔接与首尾帧圣经》（成对帧四段逐字一致/尾帧复用
四检/出入画方向）与 tudou-shotlist-builder《MINIMAX_H3_CROSS_CLIP_EDIT_CONTINUITY》
（SCENE_SHOT_LADDER + 边界台账 N-1 条 + 四种合法边界策略 + 头尾余量）。
vendor/参考SKILLS 只作阅读参考，本脚本是自有独立实现，不 import 任何 vendor
参考件（2026-12-06 吸收）。

分工：check_axis_continuity（N09）管镜间方向连续性；本脚本（N16）管**片段边界**——
独立生成的片段剪在一起时的隐性跳切防线。互补，都过才算衔接干净。

检查：
  E1 台账缺失：镜数 >1 且找不到「边界台账」节 → ERROR（先建台账再生成）。
  E2 台账数量：N 个相邻片段必须有 N-1 条台账；不足 → ERROR。
  E3 台账字段不全：每条台账须有 策略/出段尾帧/入段首帧 三列（按表头列名映射，
     也兼容「策略：x」内联行）→ ERROR。
  E4 策略非法：边界策略必须四选一（exact_match_continuation/contrast_cut/
     neutral_bridge/scene_transition 或中文 精确匹配续接/对比切/中性桥接/场景转换）。
  E5 出入画同侧：尾帧出画右而首帧入画右 → ERROR（右出左入铁律）。
  W1 头尾余量：未声明或偏小（推荐 头0.5s + 尾0.8–1.0s；尾幅 <0.3s 标「不可安全剪辑」）。

台账识别：「边界台账」标题节下的 Markdown 表格；无标题时含 策略+尾帧+首帧 列头的
表格也收（宽容模式）。镜数：--shots 覆盖，否则数 `镜号`/`SHOT-` 行。

用法：
  python SKILLS/check_frame_pairing.py --plan 分镜.md
  python SKILLS/check_frame_pairing.py --plan 分镜.md --shots 16

退出码：0 = PASS（WARN 不阻断）；1 = 有 ERROR。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LEDGER_TITLE_RE = re.compile(r"^#{1,4}\s*.*边界台账")
SHOT_HEAD_RE = re.compile(r"(?:镜号|SHOT-)\s*[:：\-]?\s*\S+|^\d+\.\s*\*\*SHOT")
STRATEGY_VALID = {
    "exact_match_continuation", "contrast_cut", "neutral_bridge", "scene_transition",
    "精确匹配续接", "对比切", "中性桥接", "场景转换",
}
EXIT_DIR_RE = re.compile(
    r"出画\s*[:：]?\s*(左|右)|(左|右)(?:侧)?[走离跑行]{0,2}出画|向(左|右)走|"
    r"exits?\s+(?:frame\s+)?(?:to\s+)?the\s+(left|right)", re.IGNORECASE)
ENTRY_DIR_RE = re.compile(
    r"入画\s*[:：]?\s*(左|右)|(左|右)(?:侧)?[走进来]{0,2}入画|从画?(左|右)(?:侧)?入画|"
    r"enters?\s+(?:frame\s+)?from\s+the\s+(left|right)", re.IGNORECASE)
HANDLE_RE = re.compile(r"([\d.]+)\s*s?")

COL_KEYS = {
    "strategy": ("策略", "strategy", "边界策略"),
    "tail": ("出段尾帧", "尾帧", "outgoing", "out_last", "出段尾帧描述"),
    "head": ("入段首帧", "首帧", "incoming", "in_first", "入段首帧描述"),
    "head_handle": ("头部余量", "头余量", "head_handle"),
    "tail_handle": ("尾部余量", "尾余量", "tail_handle"),
}


def split_table(lines: list[str]) -> tuple[int, list[str] | None, list[list[str]]]:
    """返回 (台账节起始行号, 表头 cells, 数据行 cells 列表)。"""
    start = 0
    header: list[str] | None = None
    rows: list[list[str]] = []
    in_section = False
    for i, line in enumerate(lines, 1):
        s = line.strip()
        if LEDGER_TITLE_RE.match(s):
            if not start:
                start = i
            in_section = True
            continue
        if s.startswith("|"):
            if set(s) <= set("|-: "):
                continue
            cells = [c.strip() for c in s.strip("|").split("|")]
            joined = " ".join(cells)
            looks_like_header = ("策略" in joined and ("尾帧" in joined or "首帧" in joined))
            if looks_like_header and header is None:
                header = cells
                if not start:
                    start = i
                in_section = True
                continue
            if in_section or (header is not None) or ("尾帧" in joined and "首帧" in joined):
                if header is None and not in_section:
                    # 无表头的内联行（策略：x 式）也收
                    rows.append(cells)
                    continue
                rows.append(cells)
        elif in_section and s and not s.startswith("#") and not s.startswith("|"):
            in_section = False
    return start, header, rows


def col_index(header: list[str] | None, keys: tuple[str, ...]) -> int:
    if not header:
        return -1
    for i, c in enumerate(header):
        for k in keys:
            if k.lower() in c.lower():
                return i
    return -1


def inline_value(cells: list[str], keys: tuple[str, ...]) -> str | None:
    """内联格式兜底：单元格里写「策略：contrast_cut」。"""
    for c in cells:
        for k in keys:
            if k in c.lower():
                after = c.split(k, 1)[1]
                if ":" in after:
                    return after.split(":", 1)[1].strip() or None
                if "：" in after:
                    return after.split("：", 1)[1].strip() or None
                return None
    return None


def get_value(header: list[str] | None, cells: list[str], keys: tuple[str, ...]) -> str | None:
    idx = col_index(header, keys)
    if idx >= 0 and idx < len(cells):
        return cells[idx] or None
    return inline_value(cells, keys)


def get_dir(text: str, which: str) -> str | None:
    m = (EXIT_DIR_RE if which == "exit" else ENTRY_DIR_RE).search(text)
    if not m:
        return None
    for g in m.groups():
        if g and g.lower() in ("左", "右", "left", "right"):
            return "left" if g.lower() in ("左", "left") else "right"
    return None


def parse_handle(val: str | None) -> float | None:
    if not val:
        return None
    m = HANDLE_RE.search(val)
    return float(m.group(1)) if m else None


def check(lines: list[str], shots: int | None) -> tuple[list, list]:
    errors, warns = [], []
    if shots is None:
        shots = sum(1 for l in lines if SHOT_HEAD_RE.search(l))
    start, header, rows = split_table(lines)

    if shots > 1 and start == 0:
        errors.append(("-", "E1 边界台账缺失：镜数 %d >1 但分镜无「边界台账」节——"
                          "先按 11 层四边界策略建 N-1 条台账，再进生成（病根在首尾帧）。" % shots))
        return errors, warns

    need = shots - 1
    if need > 0 and len(rows) < need:
        errors.append(("-", "E2 台账数量不足：镜 %d 需 %d 条边界台账，实有 %d 条；缺第 %d–%d 号边界。"
                          % (shots, need, len(rows), len(rows) + 1, need)))

    for idx, cells in enumerate(rows, 1):
        where = "台账#%d" % idx
        strategy = get_value(header, cells, COL_KEYS["strategy"])
        tail = get_value(header, cells, COL_KEYS["tail"])
        head = get_value(header, cells, COL_KEYS["head"])
        missing = [name for name, v in
                   (("策略", strategy), ("出段尾帧", tail), ("入段首帧", head)) if not v]
        if missing:
            errors.append((where, "E3 字段不全：缺 " + "、".join(missing)))
        if strategy:
            val = strategy.strip()
            if val.lower() not in STRATEGY_VALID and val not in STRATEGY_VALID:
                errors.append((where, "E4 策略非法：「%s」不在四选一"
                                      "（exact_match_continuation/contrast_cut/neutral_bridge/scene_transition）" % val))
        exit_dir = get_dir(tail or "", "exit") if tail else None
        entry_dir = get_dir(head or "", "entry") if head else None
        if exit_dir and entry_dir and exit_dir == entry_dir:
            errors.append((where, "E5 出入画同侧：尾帧出画%s 而首帧入画%s——右出左入铁律，"
                                  "同侧=撞墙折返；需反向插空镜/中性镜。" % (exit_dir, entry_dir)))
        hh = parse_handle(get_value(header, cells, COL_KEYS["head_handle"]))
        th = parse_handle(get_value(header, cells, COL_KEYS["tail_handle"]))
        if hh is None and th is None:
            warns.append((where, "W1 未声明头尾余量（推荐 头0.5s + 尾0.8–1.0s 稳定把手）"))
        else:
            if hh is not None and hh < 0.5:
                warns.append((where, "W1 头部余量 %.1fs 偏小（推荐 0.5s）" % hh))
            if th is not None and th < 0.8:
                warns.append((where, "W1 尾部余量 %.1fs 偏小（推荐 0.8–1.0s）；"
                                     "尾幅 <0.3s 必须标「不可安全剪辑」" % th))
    return errors, warns


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="首尾帧/边界衔接门禁")
    ap.add_argument("--plan", help="分镜.md 路径")
    ap.add_argument("--shots", type=int, help="镜数覆盖（默认自动数）")
    args = ap.parse_args(argv)
    if not args.plan:
        ap.error("需要 --plan")

    lines = Path(args.plan).read_text(encoding="utf-8").splitlines()
    errors, warns = check(lines, args.shots)

    print("== 首尾帧/边界衔接门禁 ==")
    for where, msg in errors:
        print("  [ERROR] %s｜%s" % (where, msg))
    for where, msg in warns:
        print("  [WARN ] %s｜%s" % (where, msg))
    print("结果：ERROR %d / WARN %d" % (len(errors), len(warns)))
    if errors:
        print("修复方向：能改一帧解决的不改两帧；能插空镜断开死结的不重生（见 11 层首尾帧衔接层）。")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
