#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N06 特效归属表门禁（2026-12-07，吸收自 seedance-vfx 后自有实现）。

背景：AutoSkills 原有「画面级动态效果查」（05 第五查）只判断模型能不能出动态，
但没在分镜层登记「生成内 / 后期 / 不做」与特效的源、路径、光物交互和终点。
多段生成剪辑时特效是无归属的孤儿：模型画不准、后期没清单、特效无限循环。
本门禁在骨架阶段拦：有动态效果镜必须建特效归属表，逐镜逐条写清七字段与归属。

检查项：
  - 分镜含画面级动态效果词却无「## 特效归属表」节 → ERROR
  - 表项格式 `- S003 | 效果 | 归属 | 键=值 | ...` 解析失败 → ERROR
  - 归属非 生成内/后期/不做 → ERROR；后期缺 `后处理=` → ERROR
  - 缺 源/材质/路径/光/物/消散/终点 七字段 → ERROR
  - 同一镜 >1 条「生成内」→ ERROR（一镜一主特效）
  - 层级非法/缺失 → WARN；同镜 >3 条特效 → WARN
  - 终点无收束词（淡出/消散/残留…）→ WARN；有后期项但全文无后处理清单 → WARN

用法：
  python check_vfx_plan.py --storyboard 分镜/007-分镜.md
"""
import argparse
import re
import sys
from pathlib import Path

SECTION_RE = re.compile(r"^##\s*特效归属表\s*$", re.M)
NEXT_H2_RE = re.compile(r"^##\s+", re.M)
ENTRY_RE = re.compile(r"^[-*]\s+(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|(.*)$")
SHOT_RE = re.compile(r"^(?:SHOT-)?S?(\d+)(?:-\d+)?$", re.I)
VFX_RE = re.compile(
    r"雨丝|落雨|暴雨|下雨|雪|雾|烟|火焰|火光|爆炸|闪电|粒子|光效|冲击波|"
    r"水花|扬尘|火花|光晕|魔法|energy|particle|explosion|smoke"
)
ROUTES = {"生成内", "后期", "不做"}
KEYS = ("源", "材质", "路径", "光", "物", "消散", "终点")
TIERS = {"Primary", "Secondary", "Tertiary", "Environment"}
END_RE = re.compile(
    r"消散|淡出|熄灭|收束|停|落定|落|沉淀|残留|无残|蒸发|冻结|坍缩|出画|即止|"
    r"settle|fade|evaporat|freeze|collapse|glow|residue"
)
POST_LIST_RE = re.compile(r"后处理清单|剪辑端.*清单|后期清单|post.?list", re.I)


def norm_shot(tag):
    m = SHOT_RE.match(tag.strip())
    return m.group(1) if m else None


def fields(rest):
    out = {}
    for part in rest.split("|"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def parse_table(text):
    """返回 (entries, 解析错误列表)。"""
    m = SECTION_RE.search(text)
    if not m:
        return [], []
    tail = text[m.end():]
    nxt = NEXT_H2_RE.search(tail)
    section = tail[: nxt.start()] if nxt else tail
    entries, errs = [], []
    for line in section.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        em = ENTRY_RE.match(line)
        if not em:
            if line.startswith(("-", "*")):
                errs.append(f"表项格式无法解析：{line[:60]}")
            continue
        entries.append((em.group(1).strip(), em.group(2).strip(),
                        em.group(3).strip(), fields(em.group(4))))
    return entries, errs


def check(text):
    errs, warns = [], []
    entries, parse_errs = parse_table(text)
    errs += parse_errs

    if VFX_RE.search(text) and not SECTION_RE.search(text):
        errs.append("分镜含画面级动态效果（雨/雪/雾/烟/火/爆炸/粒子/光效等）却无「## 特效归属表」节")
    if SECTION_RE.search(text) and not entries:
        errs.append("「特效归属表」节存在但无任何 `- Sxxx | 效果 | 归属 | ...` 条目")

    counts = {}
    for tag, fx, route, kv in entries:
        shot = norm_shot(tag)
        if not shot:
            errs.append(f"表项镜号非法：{tag!r}（应为 S003 / SHOT-003）")
            continue
        counts[shot] = counts.get(shot, 0) + 1
        if route not in ROUTES:
            errs.append(f"{tag} 归属 {route!r} 非法（生成内/后期/不做 三选一）")
        if route == "后期" and "后处理" not in kv and "后处理清单" not in kv:
            errs.append(f"{tag} 归属=后期 但缺 `后处理=` 指向剪辑端清单")
        for k in KEYS:
            if k not in kv or not kv[k]:
                errs.append(f"{tag}「{fx}」缺七字段之一：{k}")
        tier = kv.get("层级", "")
        if not tier:
            warns.append(f"{tag}「{fx}」缺层级声明（多特效同镜必填 Primary/Secondary/Tertiary/Environment）")
        elif tier not in TIERS:
            warns.append(f"{tag}「{fx}」层级 {tier!r} 非法")
        end = kv.get("终点", "") + kv.get("消散", "")
        if end and not END_RE.search(end):
            warns.append(f"{tag}「{fx}」终点无收束词（消散/淡出/残留/出画…），开放式特效会循环")

    for shot, n in counts.items():
        hero = 0
        for tag, fx, route, kv in entries:
            if norm_shot(tag) == shot and route == "生成内":
                hero += 1
        if hero > 1:
            errs.append(f"S{shot} 有 {hero} 条「生成内」特效——一镜一主特效，其余改后期或删")
        if n > 3:
            warns.append(f"S{shot} 同镜登记 {n} 条特效（>3）——先删再分层，超量会视觉混乱")

    if any(route == "后期" for _, _, route, _ in entries) and not POST_LIST_RE.search(text):
        warns.append("有归属=后期的特效，但全文未见「后处理清单」——核对剪辑端清单是否落盘")
    return errs, warns


def main(argv=None):
    ap = argparse.ArgumentParser(description="N06 特效归属表门禁")
    ap.add_argument("--storyboard", required=True, help="分镜.md 路径")
    a = ap.parse_args(argv)
    p = Path(a.storyboard)
    if not p.exists():
        print(f"ERROR: 文件不存在：{p}")
        return 1
    text = p.read_text(encoding="utf-8", errors="replace")
    errs, warns = check(text)
    print(f"=== 特效归属表门禁：{p.name} ===")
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
