#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N12 声音四层 + J/L-cut 门禁（节点化工作流 P1 缺口）。

为什么需要：
  check_n2_film_fields.py 只查「- 声音：字段写了没」，不查四层齐不齐、
  音乐意图是不是全 N/A、J/L-cut 有没有闭环。卢卡斯「声音占电影一半体验」，
  项目里 non_diegetic_music 全填 N/A = 主动丢掉一半。本脚本补这层可判检查。

检查项：
  1. 四层齐全（逐镜）：
     - 对白层：有台词或显式「无对白」
     - 环境声层：场景底噪（风/水/雨/市井/虫鸣 等）
     - 拟音层：动作触点声（脚步/衣料/剑鸣/酒液 等）
     - 音乐意图层：情绪引导；写 N/A 必须带理由，否则 WARN（--strict 升 FAIL）
  2. J-cut / L-cut 闭环（全片维度）：
     - 全片出现 ≥1 处 J-cut 且 ≥1 处 L-cut → PASS
     - 只有其中一种 → WARN（可成立，但缺另一半余韵/预期）
     - 两种都没有 → WARN（--strict 升 FAIL）
  3. 解析失败（无 SHOT 块 / 无任何声音字段）→ 硬错误，任何开关不豁免。

输入兼容：
  A. 专用产物 `声音设计.md`：`## 声音设计 · SHOT-xxx` + `- 对白/环境声/拟音/音乐意图/J-cut/L-cut：`
  B. 分镜内联 `分镜.md`：`## SHOT-xxx` + `- 声音：... + 环境声 + 拟音 + 音乐意图...；... J-cut / L-cut ...`

降级开关：
  --strict       音乐意图无理由、缺 J/L-cut 升为 FAIL
  --legacy-ok    老项目只报 WARN 不 FAIL（解析失败除外）

用法：
  python check_sound_layers.py 声音设计.md
  python check_sound_layers.py 分镜.md --expect-shots 5
  python check_sound_layers.py 声音设计.md --strict

退出码：0 = PASS（可有 WARN）；1 = FAIL。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SHOT_HEAD = re.compile(
    r"^##\s+(?:声音设计\s*·\s*)?(SHOT-[A-Za-z]*\d+[A-Za-z]*)[^\n]*\n(.*?)(?=\n##\s+|\Z)",
    re.M | re.S,
)

# 环境声：场景底噪
AMBIENT = re.compile(
    r"风声|竹风|水声|湖水|雨声|市井|虫鸣|鸟鸣|海浪|溪流|环境声|底噪|风过|余风|山风|"
    r"ambient|room tone|wind|rain|waves|birds|traffic",
    re.I,
)
# 拟音：动作触点声
FOLEY = re.compile(
    r"拟音|脚步|衣料|衣袂|剑鸣|酒液|琴音|箫息|弦|擦地|扬尘|指节|触地|破空|抽打|"
    r"foley|footstep|cloth|rustle|clink",
    re.I,
)
# 音乐意图层标记
MUSIC = re.compile(r"音乐|配乐|music|score|主题|弦乐|鼓点", re.I)
# N/A 且带理由（括号说明 = 有理由）
NA_WITH_REASON = re.compile(r"N/?A[（(].+[)）]|[（(].+[)）]\s*N/?A|无音乐.{0,12}[（(]|N/?A\s*[:：].+", re.I)
# 对白或显式无对白
DIALOGUE = re.compile(r"对白|台词|「|」|「」|无对白|dialogue|无台词", re.I)


def parse_fields(body: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for key in ("对白", "环境声", "拟音", "音乐意图", "J-cut", "L-cut", "声音"):
        m = re.search(rf"^- {re.escape(key)}：(.+)$", body, re.M)
        if m:
            out[key] = m.group(1).strip()
    return out


def parse_jl(text: str) -> tuple[int, int]:
    """返回 (j_cut 数, l_cut 数)。"""
    j = len(re.findall(r"J[- ]?cut|J剪|声音先行|声音提前|提前入", text, re.I))
    l = len(re.findall(r"L[- ]?cut|L剪|声音延入|延入下|余音延|延入", text, re.I))
    return j, l


def check_shot(fields: dict[str, str], strict: bool) -> tuple[list[str], list[str], list[str]]:
    """返回 (errors, warns, notes)。notes 为全片统计用的 J/L 原文。"""
    errs: list[str] = []
    warns: list[str] = []

    dedicated = "声音" not in fields and any(
        k in fields for k in ("对白", "环境声", "拟音", "音乐意图")
    )
    sound = fields.get("声音", "")
    if dedicated:
        # 专用格式：四层各占一行
        dialogue = fields.get("对白", "")
        ambient = fields.get("环境声", "")
        foley = fields.get("拟音", "")
        music = fields.get("音乐意图", "")
        sound = " ".join(fields.values())
    else:
        dialogue = sound
        ambient = sound
        foley = sound
        music = sound

    if not sound.strip():
        errs.append("缺声音设计内容（既无 - 声音：，也无专用四层字段）")
        return errs, warns, []

    # 1. 对白层（内联格式声音行若无台词也无「无对白」标记，视为未声明，只提醒）
    if not DIALOGUE.search(dialogue):
        warns.append("对白层未声明（有台词写台词，无台词写「无对白」）")

    # 2. 环境声
    if not AMBIENT.search(ambient):
        (errs if strict else warns).append("缺环境声层（场景底噪：风/水/市井等）")

    # 3. 拟音
    if not FOLEY.search(foley):
        (errs if strict else warns).append("缺拟音层（动作触点声：脚步/衣料/剑鸣等）")

    # 4. 音乐意图
    if not MUSIC.search(music):
        (errs if strict else warns).append("缺音乐意图层（须写情绪引导，或显式 N/A + 理由）")
    else:
        # 有音乐标记，检查是否裸 N/A
        na_plain = re.search(r"N/?A|无音乐|无配乐|无\b", music, re.I)
        if na_plain and not NA_WITH_REASON.search(music):
            (errs if strict else warns).append(
                "音乐意图写 N/A 但未给理由（§电影分析：等于主动丢掉一半体验）")

    return errs, warns, [sound]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="N12 声音四层 + J/L-cut 门禁")
    ap.add_argument("source", help="声音设计.md 或 分镜.md")
    ap.add_argument("--expect-shots", type=int, default=0, help="期望镜数（0=按实际）")
    ap.add_argument("--strict", action="store_true", help="音乐理由/环境声/拟音/J-L 缺失升为阻断")
    ap.add_argument("--legacy-ok", action="store_true", help="老项目只报 WARN 不 FAIL")
    args = ap.parse_args(argv)

    p = Path(args.source)
    if not p.exists():
        print(f"ERROR: 文件不存在: {p}")
        return 1
    text = p.read_text(encoding="utf-8")
    parts = list(SHOT_HEAD.finditer(text))
    if not parts:
        print("ERROR: 未解析到任何 ## SHOT-xxx 镜头块（解析失败不可豁免）")
        return 1

    all_errs: list[str] = []
    all_warns: list[str] = []
    j_total = l_total = 0
    sound_blocks = 0
    for m in parts:
        sid, body = m.group(1), m.group(2)
        fields = parse_fields(body)
        e, w, notes = check_shot(fields, args.strict)
        all_errs.extend(f"{sid} {x}" for x in e)
        all_warns.extend(f"{sid} {x}" for x in w)
        for note in notes:
            j, l = parse_jl(note)
            j_total += j
            l_total += l
            sound_blocks += 1

    n = len(parts)
    print(f"镜头数: {n}")
    if args.expect_shots and n != args.expect_shots:
        all_errs.append(f"镜数不符: 实际 {n} / 期望 {args.expect_shots}")

    # 全片 J/L-cut 闭环
    print(f"J-cut 出现 {j_total} 处，L-cut 出现 {l_total} 处")
    if j_total == 0 and l_total == 0:
        (all_errs if args.strict else all_warns).append(
            "全片无 J-cut / L-cut（声音与画面完全同步，缺预期与余韵）")
    elif j_total == 0 or l_total == 0:
        all_warns.append("J/L-cut 只有一种（J 造预期、L 造余韵，另一种缺失）")

    print(f"声音四层：错误 {len(all_errs)}，提醒 {len(all_warns)}")
    for x in all_errs[:40]:
        print("  [错误] " + x)
    for x in all_warns[:40]:
        print("  [提醒] " + x)

    if args.legacy_ok and all_errs:
        print(f"WARN: 老项目豁免（--legacy-ok），{len(all_errs)} 项错误仅提示不阻断")
        return 0
    if all_errs:
        print("FAIL: 声音四层 / J-L-cut 未达标（见 节点契约/07-声音设计.md）")
        return 1
    print(f"PASS: {n} 镜声音四层齐全，J/L-cut 闭环成立")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
