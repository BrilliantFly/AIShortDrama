#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_continuity_selfcheck.py — C-to-C / S-to-S 连续性自检机检门（N16）。

方法论来源：director-storyboard《导演分镜表》C-to-C 七项 + S-to-S 六项
（vendor/参考SKILLS 只作阅读参考；本脚本为自有独立实现，2026-12-08 吸收）。

与既有门禁分工（不重复）：
  check_axis_continuity  —— 视线/运动方向跨镜反转（facing LEFT↔RIGHT）
  check_frame_pairing    —— 段边界台账 N-1 条 / 四策略 / 出入画同侧
  本脚本                 —— 同场景镜间（C-to-C）的状态连续性与构图雷同、
                            跨场景（S-to-S）的光线/时间标注缺失；
                            语义项（删镜/动作/视线/情绪）输出人工清单，不机检、不阻断。

机检项：
  E1 状态互斥：相邻镜同一具名道具/人物控制描述命中互斥状态词两端且两镜均无变化声明 → ERROR
  E2 跨场无转场：相邻镜「来源」场景不同且两镜均无 `- 转场：` 行 → ERROR
  W1 构图雷同：同场景相邻两镜「景别/机位」归一文本完全相同且无「有意跳切」声明 → WARN
      第三轮类型片审计 E3 追加豁免词：「结构重复」（库布里克式结构性重复、
      同一构图回归每次只改一个细节，是合法叙事句法，不按构图雷同误伤）
  W2 光线突变：相邻镜光线词由日/暖跨到夜/冷（或反向）且无「变化/时间变化/光线变化」声明 → WARN
  W3 表情跳变：相邻镜「表演」行命中表情反向词对两端（如 哭↔笑）且两镜均无「变化/情绪转折/表情变化/转折」声明 → WARN

可选 --report 人工《连续性自检报告.md》：文件缺失或含 FAIL/未通过/不通过/待补 → FAIL-closed。

用法：
  python SKILLS/check_continuity_selfcheck.py --shots 分镜.md
  python SKILLS/check_continuity_selfcheck.py --shots 分镜.md --report out/连续性自检报告.md
  python SKILLS/check_continuity_selfcheck.py --shots 分镜.md --strict

退出码：0 = PASS（WARN 与人工清单不阻断）；1 = 有 ERROR。
  --strict：把 WARN（W1/W2/W3）升为 ERROR。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SHOT_HEAD_RE = re.compile(r"^##\s+SHOT[-_ ]\s*([^\s·]+)", re.MULTILINE)
SCENE_HEAD_RE = re.compile(r"^##\s+场景站位\s*·\s*([^\s·]+)", re.MULTILINE)
FIELD_RE = re.compile(r"^-\s*([^：:]+)[：:]\s*(.+)$")
ASSET_RE = re.compile(r"(道具|人物|地点)「([^」]+)」（控制：([^）]+)）")

OPPOSITES = (
    ("空", "满"), ("干", "湿"), ("灯亮", "灯灭"),
    ("站着", "坐着"), ("睁眼", "闭眼"), ("开门", "关门"),
)
LIGHT_WORDS = (
    "冷光", "冷蓝", "屏幕冷光", "夜", "顶灯", "烛光", "逆光",
    "日光", "自然光", "白昼", "暖光", "暖黄", "黄昏",
)
DAY_LIGHT = {"日光", "自然光", "白昼", "暖光", "暖黄", "黄昏"}
NIGHT_LIGHT = {"冷光", "冷蓝", "屏幕冷光", "夜", "顶灯", "烛光", "逆光"}
CHANGE_DECL = re.compile(r"变化|有意跳切|时间变化|光线变化|状态变化|转场|切换|结构重复")
FAIL_WORDS = ("FAIL", "未通过", "不通过", "待补")

# W3 表情跳变词对：只收明确反向的「哭↔笑」类极端对（宁漏勿误，避免中性情绪词误伤）
EXPRESSION_PAIRS = (
    ("大哭", "大笑"), ("痛哭", "微笑"), ("流泪", "大笑"),
    ("狞笑", "落泪"), ("啜泣", "大笑"),
)
EMOTION_DECL = re.compile(r"变化|情绪转折|表情变化|转折")


def parse(text: str) -> list[dict]:
    shots: list[dict] = []
    scene_ctx = ""
    cur = None
    for line in text.splitlines():
        if line.startswith("## 场景站位"):
            m = SCENE_HEAD_RE.match(line)
            scene_ctx = m.group(1) if m else ""
            continue
        if re.match(r"^##\s+SHOT", line):
            m = SHOT_HEAD_RE.match(line)
            sid = m.group(1) if m else f"SHOT{len(shots) + 1}"
            cur = {"id": sid, "scene_ctx": scene_ctx, "fields": {},
                   "has_transition": False, "declared_change": False}
            shots.append(cur)
            continue
        if cur is None:
            continue
        fm = FIELD_RE.match(line)
        if fm:
            key = fm.group(1).strip()
            value = fm.group(2).strip()
            cur["fields"][key] = value
            if "转场" in key:
                cur["has_transition"] = True
            # 变化声明可能写在字段名（- 变化：…）或字段值里，两处都要认
            if CHANGE_DECL.search(key) or CHANGE_DECL.search(value):
                cur["declared_change"] = True
    return shots


def scene_of(shot: dict) -> str:
    return shot["fields"].get("来源", "").strip() or shot["scene_ctx"]


def assets_of(shot: dict) -> dict[tuple[str, str], str]:
    out: dict[tuple[str, str], str] = {}
    for kind, name, ctrl in ASSET_RE.findall(shot["fields"].get("视觉依据", "")):
        out[(kind.strip(), name.strip())] = ctrl.strip()
    return out


def declared_change(shot: dict) -> bool:
    return shot["declared_change"]


def light_of(shot: dict) -> set[str]:
    text = " ".join(shot["fields"].get(k, "")
                    for k in ("景别/机位", "视觉依据", "终点", "起点"))
    return {w for w in LIGHT_WORDS if w in text}


def frame_norm(shot: dict) -> str:
    text = shot["fields"].get("景别/机位", "")
    return re.sub(r"[\s，。；、,.;:：/]", "", text)


def has_opposite(a: str, b: str) -> bool:
    return any((x in a and y in b) or (y in a and x in b)
               for x, y in OPPOSITES)


def performance_text(shot: dict) -> str:
    """沿用现有 parse 的字段表，取「表演」行文本（键名含「表演」即认，宁漏勿误不扩到其他字段）。"""
    return " ".join(v for k, v in shot["fields"].items() if "表演" in k)


def has_emotion_decl(shot: dict) -> bool:
    """任一字段行（名或值）含 W3 豁免声明词即视为已声明。"""
    return any(EMOTION_DECL.search(k) or EMOTION_DECL.search(v)
               for k, v in shot["fields"].items())


def expression_flip(a: str, b: str) -> tuple[str, str] | None:
    for x, y in EXPRESSION_PAIRS:
        if (x in a and y in b) or (y in a and x in b):
            return (x, y) if x in a and y in b else (y, x)
    return None


def check(shots: list[dict]) -> tuple[list[str], list[str], list[str]]:
    errors: list[str] = []
    warns: list[str] = []
    if len(shots) < 2:
        return errors, warns, ["仅 1 镜，C-to-C/S-to-S 无相邻对，人工项仍须逐镜确认"]

    for i, (a, b) in enumerate(zip(shots, shots[1:]), start=1):
        pair = f"{a['id']} → {b['id']}"
        both_declared = declared_change(a) or declared_change(b)

        # E1 状态互斥（同具名资产的控制词出现反义两端）
        for key, ca in assets_of(a).items():
            cb = assets_of(b).get(key)
            if cb and not both_declared and has_opposite(ca, cb):
                errors.append(f"E1 {pair} 资产「{key[1]}」控制词互斥："
                              f"前镜「{ca}」/ 后镜「{cb}」，且无状态变化声明")

        # E2 跨场景无转场声明
        sa, sb = scene_of(a), scene_of(b)
        if sa and sb and sa != sb and not (a["has_transition"] or b["has_transition"]):
            errors.append(f"E2 {pair} 跨场景 {sa} → {sb}，两镜均无「- 转场：」行")

        # W1 构图雷同（同场景相邻两镜景别/机位归一文本相同）
        na, nb = frame_norm(a), frame_norm(b)
        if na and na == nb and sa == sb and not both_declared:
            warns.append(f"W1 {pair} 同场景且「景别/机位」文本完全相同——"
                         f"构图相似度风险，改构图或声明「有意跳切」")

        # W2 光线突变（日/暖 ↔ 夜/冷 无变化声明）
        la, lb = light_of(a), light_of(b)
        if not both_declared and ((la & DAY_LIGHT and lb & NIGHT_LIGHT) or
                                  (la & NIGHT_LIGHT and lb & DAY_LIGHT)):
            warns.append(f"W2 {pair} 光线/时间由「{'/'.join(sorted(la & (DAY_LIGHT | NIGHT_LIGHT)))}」"
                         f"跨到「{'/'.join(sorted(lb & (DAY_LIGHT | NIGHT_LIGHT)))}」"
                         f"且无时间/光线变化声明")

        # W3 表情跳变（哭↔笑类明确反向词对，两镜均无变化/情绪转折/表情变化/转折声明）
        if not (has_emotion_decl(a) or has_emotion_decl(b)):
            flip = expression_flip(performance_text(a), performance_text(b))
            if flip:
                warns.append(f"W3 {pair} 表演表情跳变：前镜「{flip[0]}」/ 后镜「{flip[1]}」"
                             f"且无变化/情绪转折声明（表情板↔17项表演清单需人工对账）")

    manual = [
        f"{len(shots)} 镜共 {len(shots) - 1} 个相邻对，以下语义项须人工逐对确认（不可机检、不阻断）：",
        "  C-to-C 删镜测试：删掉任一镜是否不丢动作/情绪/信息/连续性",
        "  C-to-C 动作匹配：动作是否在动作中段切、接缝连续",
        "  C-to-C 视线匹配：A 看向的目标在下一镜是否从其视角近似呈现",
        "  S-to-S 情绪能量：跨场景情绪反转是否有过渡或标为「情绪冲击」设计",
    ]
    return errors, warns, manual


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="C-to-C / S-to-S 连续性自检（可机检项 + 人工清单）")
    ap.add_argument("--shots", required=True, help="分镜.md（含 SHOT 段落与字段行）")
    ap.add_argument("--report", help="人工《连续性自检报告.md》；缺失或含 FAIL 即 FAIL-closed")
    ap.add_argument("--strict", action="store_true",
                    help="把 WARN（W1/W2/W3）升为 ERROR（默认 WARN 不阻断）")
    a = ap.parse_args(argv)

    p = Path(a.shots)
    if not p.exists():
        print("FAIL: 分镜文件不存在:", p)
        return 1
    shots = parse(p.read_text(encoding="utf-8-sig", errors="replace"))
    errors, warns, manual = check(shots)
    if a.strict and warns:
        errors.extend(warns)
        warns = []

    print(f"=== C-to-C / S-to-S 连续性自检：{len(shots)} 镜 ===")
    for w in warns:
        print("WARN:", w)
    for line in manual:
        print("人工:", line)

    if a.report:
        rp = Path(a.report)
        if not rp.exists():
            errors.append(f"人工连续性自检报告不存在：{rp}")
        else:
            rtext = rp.read_text(encoding="utf-8", errors="replace")
            hits = [w for w in FAIL_WORDS if w in rtext]
            if hits:
                errors.append(f"人工连续性自检报告含未通过标记：{hits}")

    if errors:
        for e in errors:
            print("ERROR:", e)
        print(f"FAIL {len(errors)} 项")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
