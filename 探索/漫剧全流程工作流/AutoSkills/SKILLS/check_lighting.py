#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N15 光影门禁（L3 三字段 + 情绪一致 + 色板校验，2026-12-04 新增）。

为什么需要：
  此前 L3 光影层是唯一没有独立门禁的要素层，只靠审片层人工验收。
  字段契约把 光线/构图/色彩情绪 列为 L3 硬字段，但 check_n2_film_fields 不查，
  出现"SKILL 要求但门禁不查"的断链。本脚本补齐机械可判的部分。

检查项：
  1. L3 三字段存在（逐镜）：- 光线: / - 构图: / - 色彩情绪: 缺任一即错误
  2. 情绪一致（可选 --require-emotion-link）：光线或色彩情绪行须含 L2 表演情绪依据引用
     （"依据 L2-表演" / "情绪" / 具体情绪词），否则 WARN；--strict 升 FAIL
  3. 色板占比（可选 --require-palette，审查判据非硬门）：
     若写了百分比，检查本镜各色占比之和 ≈100%（±5%）；
     若出现"转折"beat 却无任何 shift 标注，WARN 提醒。
  4. 解析失败（无 SHOT 块 / 无任何 L3 字段）→ 硬错误，任何开关不豁免。
  5. 光源实体（opt-in --require-light-source）：- 光线: 行不含任何光源实体词
     （窗/门/灯/烛/月/日/阳光/天光/屏/火/闪电/灯笼/烛光/月光/晨光/夕照，允许行内自由组合）→ WARN；
     行内含「无源之光」类负面声明或 <!-- 允许 --> 豁免则跳过；--strict 升 FAIL；
     未传开关时完全不检查（老项目零影响）。

设计边界（drama 纪律）：
  色板/情绪一致只做 WARN 与审查判据，不做机械 FAIL——"不用固定词表/数值比例阻断交付"。
  只有"字段缺失"这种客观事实才是硬错误。--strict 才把 WARN 升 FAIL。

输入：分镜.md（含 ## SHOT-xxx 块 + - 光线:/- 构图:/- 色彩情绪: 行）
用法：
  python check_lighting.py 分镜.md
  python check_lighting.py 分镜.md --require-emotion-link --require-palette
  python check_lighting.py 分镜.md --strict --expect-shots 5
  python check_lighting.py 分镜.md --require-light-source --strict
退出码：0 = PASS（可有 WARN）；1 = FAIL。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SHOT_HEAD = re.compile(
    r"^##\s+(?:SHOT-)?([A-Za-z]*\d+[A-Za-z]*)?[^\n]*\n(.*?)(?=\n##\s+|\Z)",
    re.M | re.S,
)
L3_FIELDS = ("光线", "构图", "色彩情绪")
EMOTION_HINT = re.compile(r"依据\s*L2|表演.*情绪|情绪|愤怒|恐惧|悲伤|喜悦|压抑|孤独|悬念|紧张|温柔", re.I)
PCT = re.compile(r"(\d{1,3})\s*%")
TURN_BEAT = re.compile(r"beat类型[:：]\s*转折|转折")
SHIFT = re.compile(r"shift|占比.*变|色板.*变|转变色|情绪强调色", re.I)

# A1#5 光源实体词表（opt-in --require-light-source；单字+多字混排，允许行内自由组合）
LIGHT_SOURCE_WORDS = (
    "窗", "门", "灯", "烛", "月", "日", "阳光", "天光", "屏", "火",
    "闪电", "灯笼", "烛光", "月光", "晨光", "夕照",
)
LIGHT_SOURCE_RE = re.compile("|".join(LIGHT_SOURCE_WORDS))
# 「无源之光」类负面声明：与 09-光影构图 三域负面词包「无源之光」语义对齐
NO_SOURCE_DECL = re.compile(r"无源|无光源|不交代光源")
ALLOW_EXEMPT_RE = re.compile(r"<!--\s*允许\s*-->")


def parse_shots(text: str) -> list[tuple[str, str]]:
    parts = SHOT_HEAD.findall(text)
    # 只保留含 L3 字段或明确 SHOT 块的段（过滤全场诊断段等噪声）
    out = []
    for sid, body in parts:
        if any(re.search(rf"^-\s*{f}\s*[:：]", body, re.M) for f in L3_FIELDS):
            out.append((sid or "?", body))
    return out


def field_value(body: str, name: str) -> str | None:
    m = re.search(rf"^-\s*{name}\s*[:：]\s*(.+)$", body, re.M)
    return m.group(1).strip() if m else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="N15 光影门禁：L3 三字段 + 情绪一致 + 色板校验")
    ap.add_argument("storyboard", help="分镜.md")
    ap.add_argument("--expect-shots", type=int, default=0)
    ap.add_argument("--require-emotion-link", action="store_true", help="要求光线/色彩情绪行含 L2 情绪依据")
    ap.add_argument("--require-palette", action="store_true", help="校验色板占比之和与转折 shift")
    ap.add_argument("--require-light-source", action="store_true",
                    help="要求 - 光线: 行含光源实体词（opt-in，未传时零影响）")
    ap.add_argument("--strict", action="store_true", help="把 WARN 升为 FAIL")
    ap.add_argument("--legacy-ok", action="store_true", help="老项目只报 WARN 不 FAIL")
    args = ap.parse_args(argv)

    p = Path(args.storyboard)
    if not p.exists():
        print(f"ERROR: 文件不存在: {p}")
        return 1
    text = p.read_text(encoding="utf-8")
    shots = parse_shots(text)
    if not shots:
        print("ERROR: 未找到任何含 L3 字段的 SHOT 块（解析失败不可豁免）")
        return 1

    errs: list[str] = []
    warns: list[str] = []
    print(f"光影门禁：{p.name}，镜头数 {len(shots)}")
    if args.expect_shots and len(shots) != args.expect_shots:
        errs.append(f"镜数不符: 实际 {len(shots)} / 期望 {args.expect_shots}")

    for sid, body in shots:
        for f in L3_FIELDS:
            v = field_value(body, f)
            if not v or v in ("N/A", "无", "略", "-"):
                errs.append(f"SHOT-{sid}: 缺 - {f}: 字段")
                continue
            if args.require_emotion_link and f in ("光线", "色彩情绪"):
                if not EMOTION_HINT.search(v):
                    (errs if args.strict else warns).append(
                        f"SHOT-{sid}: - {f}: 未引用 L2 表演情绪依据（光可能与表演情绪不一致）")
            if args.require_light_source and f == "光线":
                if not (LIGHT_SOURCE_RE.search(v) or NO_SOURCE_DECL.search(v)
                        or ALLOW_EXEMPT_RE.search(v)):
                    (errs if args.strict else warns).append(
                        f"SHOT-{sid}: - 光线: 行无光源实体词（窗/门/灯/烛/月/日/阳光/天光/屏/火/"
                        f"闪电/灯笼/烛光/月光/晨光/夕照 任一），光源动机不明")
        if args.require_palette:
            vals = [int(x) for x in PCT.findall(body)]
            if vals:
                total = sum(vals)
                if abs(total - 100) > 5:
                    (errs if args.strict else warns).append(
                        f"SHOT-{sid}: 色板占比之和 {total}% ≠ 100%（±5%）")
            if TURN_BEAT.search(body) and not SHIFT.search(body):
                warns.append(f"SHOT-{sid}: beat=转折 但未标注色板 shift（占比改变才成立）")

    print(f"L3 检查：错误 {len(errs)}，提醒 {len(warns)}")
    for e in errs[:40]:
        print("  [错误] " + e)
    for w in warns[:40]:
        print("  [提醒] " + w)

    if args.legacy_ok and errs:
        print(f"WARN: 老项目豁免（--legacy-ok），{len(errs)} 项错误仅提示不阻断")
        return 0
    if errs:
        print("FAIL: L3 光影三字段缺失（见 SKILLS/字段契约.md）")
        return 1
    extra = " + 情绪/色板校验通过" if (args.require_emotion_link or args.require_palette) else ""
    print(f"PASS: {len(shots)} 镜 L3 三字段齐全{extra}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
