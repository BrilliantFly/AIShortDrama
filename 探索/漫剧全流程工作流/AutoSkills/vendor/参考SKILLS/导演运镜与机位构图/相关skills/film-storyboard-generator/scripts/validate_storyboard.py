#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分镜脚本表格铁则校验工具。

用法:
  python validate_storyboard.py storyboard.md [--aspect 16:9|9:16] [--max-duration 15]

校验项:
  1. 12 列表头齐全
  2. 镜号 S01、S02… 连续不跳号
  3. 单镜时长 ≤ max-duration（默认 15s）
  4. 每条 AI 提示词含对应画幅的固定技术参数
  5. 每条 AI 提示词含防崩坏描述

全部通过退出码 0，否则 1。无第三方依赖，Python 3.7+。
"""

import argparse
import re
import sys

EXPECTED_HEADERS = ["镜号", "景别", "镜头角度", "运镜方式", "构图方式", "画面内容",
                    "台词/同期声", "音效设计", "光效方案", "AI生成提示词", "单镜时长", "导演备注"]

ASPECT_MARKERS = {
    "16:9": ["16:9 aspect ratio", "2.39:1"],
    "9:16": ["9:16 aspect ratio", "vertical frame"],
}

# 防崩坏描述的任一命中即算通过
ANTIGLITCH_MARKERS = [
    "anatomically correct", "natural joint", "no deformed", "well-formed",
    "correct anatomy", "natural proportions", "no extra fingers", "proper hand",
    "防崩坏", "解剖结构正确", "手指正常",
]


def split_row(line: str):
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return cells


def is_separator(line: str) -> bool:
    return bool(re.match(r"^\|[\s:|-]+\|$", line.strip()))


def main():
    parser = argparse.ArgumentParser(description="分镜脚本表格铁则校验")
    parser.add_argument("file", help="含 12 列分镜表的 Markdown 文件")
    parser.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"])
    parser.add_argument("--max-duration", type=float, default=15.0)
    args = parser.parse_args()

    text = open(args.file, encoding="utf-8").read()
    problems = []

    # 定位 12 列分镜表
    lines = text.splitlines()
    header_idx = None
    for i, line in enumerate(lines):
        cells = split_row(line)
        if len(cells) == 12 and cells[0] == "镜号" and cells[10] == "单镜时长":
            header_idx = i
            missing = [h for h in EXPECTED_HEADERS if h not in cells]
            if missing:
                problems.append(f"表头缺列: {', '.join(missing)}")
            break
    if header_idx is None:
        print("[违规] 未找到 12 列分镜表（需包含 镜号…单镜时长…表头）")
        sys.exit(1)

    # 收集数据行
    rows = []
    for line in lines[header_idx + 1:]:
        if not line.strip().startswith("|"):
            break
        if is_separator(line):
            continue
        cells = split_row(line)
        if len(cells) != 12:
            problems.append(f"行列数不是 12: {line[:40]}…")
            continue
        rows.append(cells)

    if not rows:
        problems.append("分镜表没有数据行")

    # 2. 镜号连续性
    for expect, cells in enumerate(rows, start=1):
        want = f"S{expect:02d}"
        if cells[0] != want:
            problems.append(f"镜号不连续: 期望 {want}，实际 {cells[0]}")

    # 3-5. 逐镜校验
    for cells in rows:
        shot = cells[0]
        dur_raw = cells[10]
        m = re.match(r"(\d+(?:\.\d+)?)\s*s?", dur_raw, re.I)
        if not m:
            problems.append(f"{shot} 单镜时长无法解析: {dur_raw!r}")
        else:
            dur = float(m.group(1))
            if dur > args.max_duration:
                problems.append(f"{shot} 单镜时长 {dur}s 超过上限 {args.max_duration}s")

        prompt = cells[9]
        for marker in ASPECT_MARKERS[args.aspect]:
            if marker.lower() not in prompt.lower():
                problems.append(f"{shot} AI 提示词缺少画幅参数: {marker}")
        if not any(k.lower() in prompt.lower() for k in ANTIGLITCH_MARKERS):
            problems.append(f"{shot} AI 提示词缺少防崩坏描述（如 anatomically correct hands）")

    for p in problems:
        print(f"[违规] {p}")
    if not problems:
        print(f"[通过] {len(rows)} 镜全部通过（画幅 {args.aspect}，单镜 ≤{args.max_duration}s）")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
