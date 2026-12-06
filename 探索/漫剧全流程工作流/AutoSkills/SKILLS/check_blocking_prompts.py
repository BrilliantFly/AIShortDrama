#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N5 出图提示词站位文本门禁（2026-12-06，补图片路线站位缺口）。

背景：视频提示词路线有 check_blocking.py（五维站位契约），出图提示词路线
只有人工粗审（05 SKILL C10-b 站位粗图门），站位段缺失 / 令牌写错 / 左右互换
禁令漏写只能等粗图出完才暴露——返工烧整条换脸放大链。本门禁在文本层先拦。

检查项（对 `图片提示词.md` / `视频提示词.md` 通用）：
  每镜：
  - ERROR 缺 [2 站位] 段（单人镜不豁免，同 C5 教训 v2）
  - ERROR 站位段缺 frame / facing 两硬维（depth/anchor 缺 → WARN）
  - WARN 本镜正文整段无空间词（画面左/右、桌后、门口、栏杆……）
  全局：
  - ERROR 缺「站位不得互换」禁令（跨镜左右跳变的文本级防线）
  - WARN 缺固定轴 / 方位声明（办公桌恒右 / 落地窗恒左式）

用法：
  python check_blocking_prompts.py --prompts 分镜/图片提示词.md
"""
import argparse
import re
import sys
from pathlib import Path

SHOT_RE = re.compile(r"^##\s+(SHOT-\d+|S\d+)\b", re.M)
# 一行卡格式：`- SHOT-S001：空操场远景……`（晚风经过跑道式挂板出帧卡）
CARD_RE = re.compile(r"^[-*]\s+(SHOT-S?\d+|S\d{3})\s*[：:]", re.M)
STAGE_HDR_RE = re.compile(r"\[\s*2\s*站位\s*\]|站位(?:令牌|段)?\s*[:：]")
FRAME_RE = re.compile(r"\bframe\b", re.I)
FACING_RE = re.compile(r"\bfacing\b", re.I)
DEPTH_RE = re.compile(r"\bdepth\b|\bforeground\b|\bmidground\b|\bbackground\b", re.I)
ANCHOR_RE = re.compile(r"\banchor\b|锚", re.I)
ANGLE_RE = re.compile(r"\bangle\b", re.I)
BODY_HDR_RE = re.compile(r"\[\s*3\s*本镜正文\s*\]|提示词\s*[:：]|正文\s*[:：]")
SPATIAL_RE = re.compile(
    r"画面[左右]|[左右]侧|[左右]边|桌后|桌前|桌旁|桌沿|门口|门边|门后|窗边|窗前|窗侧|"
    r"台阶|栏杆|灯柱|走廊|床边|床头|沙发|墙边|柜台|吧台|货架|柱子|桥上|桥下|跑道"
)
AXIS_DECL_RE = re.compile(r"固定轴|恒在画面|画面右为|画面左为|画面左是|画面右是")
SWAP_BAN_RE = re.compile(r"不得互换|不可互换|不换位|不互换|站位固定|不越轴")
SOLO_RE = re.compile(r"\bSOLO\b|单人|仅.{0,6}一人|只.{0,4}一人")
# 「她左他右」式相对站位（一行卡格式的站位简写）
LR_RE = re.compile(r"[^\s，。；]{1,4}左[^\s，。；]{1,4}右")


def split_shots(text):
    marks = list(SHOT_RE.finditer(text))
    shots = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        shots.append((m.group(1), text[m.start():end]))
    return shots


def split_cards(text):
    marks = list(CARD_RE.finditer(text))
    cards = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        cards.append((m.group(1), text[m.start():end]))
    return cards


def check_card(tag, line):
    """一行卡模式：站位信息内联在画面事实里，查空间词/相对站位/锚点。

    分级：空镜/无人物 SKIP；单人特写/近景 WARN（特写无左右坐标需求）；
    双人/中景以上缺空间信息 ERROR（跨镜左右跳变主战场）。
    """
    errs, warns = [], []
    if re.search(r"空镜|空操场|无人物|远景.*无人物", line):
        return errs, warns
    has_spatial = bool(SPATIAL_RE.search(line) or LR_RE.search(line))
    closeup = bool(re.search(r"特写|近景|中近景", line)) and not re.search(r"双人|两人", line)
    if not has_spatial:
        if closeup:
            warns.append(f"{tag} 单人近景/特写卡无锚点或空间词——建议补地标锚（如：看台第二级台阶）")
        else:
            errs.append(f"{tag} 卡内无空间坐标/相对站位（画面左右、她左他右、栏杆/台阶锚点）")
    return errs, warns


def seg(section, header_re):
    """取某字段段文本：从头内行尾到下一个 `- [` 字段行。"""
    m = header_re.search(section)
    if not m:
        return ""
    tail = section[m.start():]
    nxt = re.search(r"\n\s*[-*]\s*\[\s*\d", tail[1:])
    return tail[1:nxt.start() + 1] if nxt else tail[1:]


def check_shot(tag, body):
    errs, warns = [], []
    stage = seg(body, STAGE_HDR_RE)
    if not stage:
        errs.append(f"{tag} 缺 [2 站位] 段——单人镜也不豁免（C5 教训 v2）")
        return errs, warns
    if not FRAME_RE.search(stage):
        errs.append(f"{tag} 站位段缺 frame 维（画面左右坐标）")
    if not FACING_RE.search(stage):
        errs.append(f"{tag} 站位段缺 facing 维（人物朝向）")
    if not DEPTH_RE.search(stage):
        warns.append(f"{tag} 站位段缺 depth 维（前景/中景/背景）")
    if not ANCHOR_RE.search(stage):
        warns.append(f"{tag} 站位段缺 anchor 维（地标锚点）")
    if not ANGLE_RE.search(stage):
        warns.append(f"{tag} 站位段缺 angle 维（机位角度，合法机位变化与跳位的区分维）")

    body_text = seg(body, BODY_HDR_RE) or body
    if SOLO_RE.search(body) and not re.search(r"frame|facing", stage, re.I):
        errs.append(f"{tag} 标为单人/SOLO 但站位无坐标令牌——SOLO 不豁免")
    if body_text and not SPATIAL_RE.search(body_text):
        warns.append(f"{tag} 正文无空间词（画面左/右、桌后、门口……）——模型难以定位站位")
    return errs, warns


def check_global(text):
    errs, warns = [], []
    head = text[:text.find("## SHOT")] if "## SHOT" in text else text[:4000]
    if not SWAP_BAN_RE.search(text):
        errs.append("全文缺「站位不得互换/不越轴」禁令——跨镜左右跳变无文本防线")
    if not AXIS_DECL_RE.search(head):
        warns.append("全局段缺固定轴/方位声明（如：办公桌恒在画面右、落地窗恒在画面左）")
    return errs, warns


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="出图提示词站位文本门禁（N5，图片路线补位）")
    ap.add_argument("--prompts", required=True, help="图片/视频提示词 markdown 路径")
    ap.add_argument("--min-shots", type=int, default=1, help="最少镜数")
    a = ap.parse_args(argv)

    p = Path(a.prompts)
    if not p.exists():
        print("FAIL: 文件不存在:", p)
        return 1
    text = p.read_text(encoding="utf-8", errors="replace")
    shots = split_shots(text)
    cards = split_cards(text) if not shots else []
    errs, warns = check_global(text)

    if shots:
        if len(shots) < a.min_shots:
            errs.append(f"只解析到 {len(shots)} 镜，要求 ≥{a.min_shots}——镜头标题需为「## SHOT-XXX」")
        for tag, body in shots:
            e, w = check_shot(tag, body)
            errs += e
            warns += w
    elif cards:
        if len(cards) < a.min_shots:
            errs.append(f"只解析到 {len(cards)} 镜，要求 ≥{a.min_shots}")
        for tag, line in cards:
            e, w = check_card(tag, line)
            errs += e
            warns += w
    else:
        errs.append("未解析到任何镜（既无「## SHOT-XXX」标题也无「- SHOT-XXX：」一行卡）")

    print(f"=== 站位文本门禁：{p.name}，{len(shots) or len(cards)} 镜"
          f"（{'五段式' if shots else '一行卡'}模式） ===")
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
