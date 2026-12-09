#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_theme_song_track.py — 主题曲轨机检（OST「音乐专属时刻」排他登记）。

方法论来源：第三轮类型片审计 R3·台偶 OST（2026-12-09 吸收）——主题曲是稀缺
资源，只在登记的心动/高光时刻出现，稀缺性=条件反射；漏到非启用集按违例处理。
条文见 SKILLS/10-声音设计/SKILL.md「音乐专属时刻登记」。本脚本是自有独立实现，
不 import 任何 vendor 参考件。

输入：
  --registry <文件>      主题曲启用登记（10 层产出或剪辑单侧均可）：
                           md 行   - 主题曲启用：EP01,EP03,EP05（场景类型：心动/高光，人工定）
                           JSON    {"enabled_episodes": ["EP01", 3, "05"]}
                         集号格式 EP01 / 01 / 1 归一化为同一集。
  --cut-list <剪辑单.md> 读 `## 混音记录` 区块，检测主题曲轨标识
                         （主题曲 | theme song | OST 轨）
  --episode <N>          当前集号（必传）

检查：
  MISSING_MARK        WARN   登记含本集，但混音记录无主题曲轨标识（登记了却没做）
  UNAUTHORIZED_TRACK  ERROR  登记不含本集，但混音记录出现主题曲轨标识（稀缺性破坏）
  NO_REGISTRY         SKIP   未传 --registry 或登记文件无登记行（老项目豁免）→ 退出 0
  MIX_RECORD_MISSING  WARN   混音记录区块不存在，无法核验（请先执行 14 层混音接线）
  --strict            WARN 升 ERROR

退出码：0 = PASS / SKIP（WARN 不阻断）；1 = 有 ERROR 或解析失败（FAIL-closed）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# 主题曲轨标识：主题曲 / theme song / OST 轨
TRACK_MARK_RE = re.compile(r"主题曲|theme\s*song|OST\s*轨", re.IGNORECASE)
# 否定写法不算标识（如「无主题曲」「未接入主题曲」是替代乐档说明，不是轨标识）
NEG_MARK_RE = re.compile(r"无主题曲|没有主题曲|未用主题曲|不用主题曲|未接入主题曲|非主题曲")
# 登记行：- 主题曲启用：EP01,EP03,EP05（…）
REGISTRY_LINE_RE = re.compile(r"^[-*]\s*主题曲启用\s*[：:](.*)$")
# 混音记录区块标题
MIX_HEAD_RE = re.compile(r"^#{1,6}\s*混音记录\s*$")
ANY_HEAD_RE = re.compile(r"^#{1,6}\s")
EP_NUM_RE = re.compile(r"\d+")


def norm_episode(token: str) -> int | None:
    """集号归一化：EP01 / 01 / 1 / 第1集 → 1；无数字返回 None。"""
    m = EP_NUM_RE.search(token)
    return int(m.group(0)) if m else None


def parse_registry(path: Path) -> list[int] | None:
    """解析登记文件，返回启用集号列表；无登记行返回 None（=SKIP）。

    md 行格式与 JSON 格式均可；文件不存在由调用方 FAIL-closed。
    """
    text = path.read_text(encoding="utf-8-sig")
    # 先试 JSON
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, ValueError):
        data = None
    if isinstance(data, dict):
        eps = data.get("enabled_episodes")
        if not isinstance(eps, list):
            return None  # JSON 但无登记字段 → 老项目豁免
        out = []
        for tok in eps:
            n = norm_episode(str(tok))
            if n is not None:
                out.append(n)
        return out
    # md 行解析
    out = []
    for line in text.splitlines():
        m = REGISTRY_LINE_RE.match(line.strip())
        if not m:
            continue
        for tok in re.split(r"[，,、;；\s]+", m.group(1)):
            n = norm_episode(tok)
            if n is not None:
                out.append(n)
    return out if out else None


def extract_mix_record(lines: list[str]) -> str | None:
    """取 `## 混音记录` 区块正文；区块不存在返回 None。"""
    buf: list[str] = []
    in_block = False
    for line in lines:
        s = line.rstrip()
        if MIX_HEAD_RE.match(s.strip()):
            in_block = True
            continue
        if in_block:
            if ANY_HEAD_RE.match(s.strip()):
                break
            buf.append(s)
    return "\n".join(buf) if in_block else None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="主题曲轨机检（音乐专属时刻排他登记）")
    ap.add_argument("--registry", help="主题曲启用登记文件（md 行或 JSON）")
    ap.add_argument("--cut-list", required=True, help="剪辑单.md 路径（含 ## 混音记录）")
    ap.add_argument("--episode", help="当前集号（如 EP01 / 01 / 1）")
    ap.add_argument("--strict", action="store_true", help="WARN 升 ERROR")
    args = ap.parse_args(argv)

    # ---- FAIL-closed：解析失败退出 1 ----
    ep = norm_episode(args.episode or "")
    if ep is None:
        print(f"[FAIL ] 解析失败：--episode 非法或未传（得到 {args.episode!r}）——FAIL-closed")
        return 1
    cut_path = Path(args.cut_list)
    if not cut_path.is_file():
        print(f"[FAIL ] 解析失败：剪辑单不存在 {cut_path}——FAIL-closed")
        return 1

    registry: list[int] | None = None
    if args.registry:
        reg_path = Path(args.registry)
        if not reg_path.is_file():
            print(f"[FAIL ] 解析失败：登记文件不存在 {reg_path}——FAIL-closed")
            return 1
        registry = parse_registry(reg_path)

    # ---- NO_REGISTRY：老项目豁免，SKIP 退出 0 ----
    if registry is None:
        print("== 主题曲轨机检 ==")
        print("  [SKIP ] NO_REGISTRY｜未传 --registry 或登记文件无「主题曲启用」行——老项目豁免")
        print("结果：SKIP（退出 0）")
        print("SKIP")
        return 0

    cut_lines = cut_path.read_text(encoding="utf-8-sig").splitlines()
    mix_block = extract_mix_record(cut_lines)

    errors: list[str] = []
    warns: list[str] = []

    if mix_block is None:
        warns.append("MIX_RECORD_MISSING｜混音记录区块不存在，无法核验——请先执行 14 层混音接线")
        has_mark = None
    else:
        has_mark = bool(TRACK_MARK_RE.search(NEG_MARK_RE.sub("", mix_block)))

    in_registry = ep in registry

    if has_mark is False:
        if in_registry:
            warns.append(f"MISSING_MARK｜EP{ep:02d} 在主题曲启用登记中，但混音记录无主题曲轨标识（登记了却没做）")
        # 未启用集 + 无标识 = 正确的稀缺性维持，PASS，不报
    elif has_mark is True:
        if not in_registry:
            errors.append(f"UNAUTHORIZED_TRACK｜EP{ep:02d} 不在主题曲启用登记中，混音记录却出现主题曲轨——稀缺性破坏，按违例处理")

    if args.strict:
        errors.extend(warns)
        warns = []

    print(f"== 主题曲轨机检 ==  EP{ep:02d}  启用集 {sorted(set(registry))}  "
          f"主题曲轨标识 {'有' if has_mark else ('无' if has_mark is False else '未知（区块缺失）')}"
          f"{' [strict]' if args.strict else ''}")
    for msg in errors:
        print(f"  [ERROR] {msg}")
    for msg in warns:
        print(f"  [WARN ] {msg}")
    print(f"结果：ERROR {len(errors)} / WARN {len(warns)}")
    if errors:
        print("修复方向：启用集补主题曲轨（对照登记场景类型：心动/高光）；非启用集换替代乐档后重接 14 层混音。")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
