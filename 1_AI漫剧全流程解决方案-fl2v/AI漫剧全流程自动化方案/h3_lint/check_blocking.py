#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
check_blocking.py — 画面站位契约门禁（fl2v / r2v 共用）

为什么需要这道门禁（2026-11-30 排查）
------------------------------------
「分镜图片人物站位经常不对」的根因不是模型随机，而是**链路没有站位数据层**：

    分镜.md「对位」（抽象世界坐标）
        →✗ CSV 19 字段无站位列，信息整段丢失
        →✗ 出图 prompt 无站位段，全片通用句只约束「相对朝向」不指定「谁左谁右」
        →✗ 门禁零站位断言，站位错必然逃逸
        →✗ fl2v 首帧像素锁把错误钉死并放大，且下游无独立基准可查

本门禁把「站位」变成**可被拦截的显式契约**，检查五件事：

  1. **格式**：blocking 列必须能解析成 `<角色名> frame <LEFT|RIGHT|CENTER> <depth>`
  2. **缺项**：双人镜必须有站位契约（单人镜不要求——一个人没有谁左谁右的问题）
  3. **占用冲突**：同一画面位置不能被两个角色占用（画面上会重叠）
  4. **跨镜跳变**：同组内同一角色的左右忽然互换（最常见的可见症状）
  5. **与正文打架**：blocking 说左、正文只说右（经验库 §28.12 的语义/像素打架前兆）

用法：
  python check_blocking.py shotlist.csv
  python check_blocking.py shotlist.csv --route fl2v
  python check_blocking.py shotlist.csv --strict-unknown-cast   # 角色数判不出也报错
  python check_blocking.py 出图prompt.json --mode prompt          # 查出图产物里站位段

退出码：0 = PASS；1 = 有 ERROR。WARN 不阻断。
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from blocking import (  # noqa: E402
    BLOCKING_COLUMN,
    blocking_syntax_errors,
    cross_shot_jumps,
    detect_sides,
    needs_blocking,
    parse_blocking,
    sides_conflict,
)

# 出图 prompt 里的站位段（frames_common.compose_prompt 生成）
PROMPT_BLOCKING_RE = re.compile(r"\[2\s*站位\]\s*\n(.*?)(?:\n\n|\Z)", re.S)
# 站位句里的画面坐标关键词
PROMPT_SIDE_RE = re.compile(r"\b(LEFT|RIGHT|CENTER)\b")
PROMPT_DEPTH_RE = re.compile(r"\b(foreground|midground|background)\b", re.I)


def load_csv_rows(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = [dict(r) for r in reader]
    return [{k: (v or "").strip() for k, v in r.items()} for r in rows]


def check_csv(rows: list[dict], strict_unknown_cast: bool = False) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warns: list[str] = []

    has_col = any(BLOCKING_COLUMN in r for r in rows)
    if not has_col:
        errors.append(
            f"分镜表没有 {BLOCKING_COLUMN} 列——站位无处安放，模型会逐镜自由决定左右。"
            f"加列并按 '<角色名> frame LEFT foreground; <角色名> frame RIGHT midground' 填写；"
            f"可用 blocking_from_storyboard.py 从分镜.md 半自动生成"
        )
        return errors, warns

    duo_count = 0
    for r in rows:
        sid = (r.get("shot_id") or "(空 shot_id)").strip()
        raw = (r.get(BLOCKING_COLUMN) or "").strip()
        if raw:
            errs = blocking_syntax_errors(raw, sid)
            errors.extend(errs)
            items = parse_blocking(raw)
            errors.extend(sides_conflict(items, r.get("detailed_description")))
        else:
            if needs_blocking(r):
                duo_count += 1
                errors.append(
                    f"{sid}: 双人镜缺 {BLOCKING_COLUMN} 站位契约——"
                    "出图端无法写死谁在画面左/右，模型逐镜自由决定 → 跨镜左右跳变"
                )
            elif strict_unknown_cast:
                warns.append(f"{sid}: 无法判定角色数（未识别到双人特征），"
                             f"未强制要求 {BLOCKING_COLUMN}")

    errors.extend(cross_shot_jumps(rows))

    if duo_count:
        warns.append(f"共 {duo_count} 个双人镜缺站位契约（已按 ERROR 计入）")
    return errors, warns


def check_prompt_file(path: Path) -> tuple[list[str], list[str]]:
    """检查出图产物（frames_common 生成的 prompt 文本或含 prompt 的 JSON）。"""
    errors: list[str] = []
    warns: list[str] = []

    raw = path.read_text(encoding="utf-8")
    texts: list[str] = []
    if raw.lstrip().startswith("{"):
        try:
            doc = json.loads(raw)
        except json.JSONDecodeError as e:
            return [f"JSON 解析失败：{e}"], []
        texts = _collect_prompts(doc)
    else:
        texts = [raw]

    if not texts:
        return ["产物里找不到任何出图 prompt 文本"], []

    for i, t in enumerate(texts, 1):
        m = PROMPT_BLOCKING_RE.search(t)
        if not m:
            errors.append(f"第 {i} 段出图 prompt 缺 [2 站位] 段——"
                          "站位未写进 prompt，模型无从知道谁在画面左/右")
            continue
        seg = m.group(1)
        sides = set(PROMPT_SIDE_RE.findall(seg))
        if not sides:
            errors.append(f"第 {i} 段 [2 站位] 段里没有 LEFT/RIGHT/CENTER 画面坐标")
        if not PROMPT_DEPTH_RE.search(seg):
            warns.append(f"第 {i} 段 [2 站位] 段缺景深（foreground/midground/background）")
    return errors, warns


def _collect_prompts(doc) -> list[str]:
    """从 JSON 里递归捞出所有像出图 prompt 的字符串（含 [1 身份锚] 标记）。"""
    out: list[str] = []

    def walk(x):
        if isinstance(x, str):
            if "[1 身份锚]" in x or "[2 站位]" in x:
                out.append(x)
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(doc)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="画面站位契约门禁")
    ap.add_argument("target", help="shotlist.csv（默认）或出图产物（--mode prompt）")
    ap.add_argument("--mode", choices=["csv", "prompt"], default="csv")
    ap.add_argument("--route", choices=["fl2v", "r2v"], default="fl2v",
                    help="仅作记录；站位契约两条路线通用")
    ap.add_argument("--strict-unknown-cast", action="store_true",
                    help="角色数判不出的镜也提醒（默认不打扰）")
    args = ap.parse_args()

    path = Path(args.target)
    if not path.is_file():
        print("FAIL: 文件不存在:", path)
        return 1

    if args.mode == "prompt":
        errors, warns = check_prompt_file(path)
        print("=== 出图产物站位检查 ===")
    else:
        rows = load_csv_rows(path)
        errors, warns = check_csv(rows, args.strict_unknown_cast)
        print("=== 分镜表站位契约检查（route=%s）===" % args.route)
        print("%-12s %-34s %s" % ("SHOT", "BLOCKING", "状态"))
        for r in rows:
            sid = (r.get("shot_id") or "(空)").strip()
            raw = (r.get(BLOCKING_COLUMN) or "").strip()
            if raw:
                items = parse_blocking(raw)
                state = "OK" if not blocking_syntax_errors(raw, sid) else "格式错"
                shown = "; ".join(f"{b.name} {b.horiz}" for b in items)
            elif needs_blocking(r):
                state = "缺(双人镜)"
                shown = "(空)"
            else:
                state = "无需(单人镜)"
                shown = "(空)"
            print("%-12s %-34s %s" % (sid, shown[:34], state))

    print()
    if errors:
        print("=== FAIL %d 项 ===" % len(errors))
        for e in errors:
            print("  -", e)
    if warns:
        print("=== 提醒 %d 项 ===" % len(warns))
        for w in warns:
            print("  -", w)
    if not errors and not warns:
        print("=== PASS：站位契约齐、格式对、无跨镜跳变、与正文不打架 ===")
    elif not errors:
        print("=== PASS（仅提醒）===")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
