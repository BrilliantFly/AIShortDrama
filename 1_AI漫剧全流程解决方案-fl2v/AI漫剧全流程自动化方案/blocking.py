#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
blocking.py — 「画面站位」契约模块（fl2v / r2v 共用）

背景与根因（2026-11-30 排查）
----------------------------
「分镜图片人物站位经常不对」不是模型随机出错，而是**链路里没有"站位"这个数据层**：

  1. 分镜.md 有「对位」字段，但那是**世界坐标 + 抽象关系**
     （"隔三步正面对峙"、"并肩同向"），从不写成**画面坐标**（谁在画面左、谁在右）。
  2. shotlist.csv 19 字段契约里没有站位列 → 分镜层产出的对位**无处安放**，直接丢失。
  3. 出图 prompt 四段重组里没有站位段；全片通用约束只有
     "if two characters share the frame they face each other left and right"，
     只约束**相对朝向**、不指定**谁左谁右** → 模型每镜自由决定 → 跨镜左右跳变。
  4. H3 侧也没有站位约束，于是"语义"与"首帧像素"可能互相打架
     （经验库 §28.12：prompt 写 LUCHEN frame LEFT 而首帧实际 SUWAN 左 → 男主被重画）。

本模块提供**站位的唯一真源**：一份可被出图端、H3 端、门禁端共同读取的结构化契约。

站位契约格式（CSV 新增可选列 `blocking`）
------------------------------------------
    blocking = "LUCHEN frame LEFT foreground; SUWAN frame RIGHT midground"

  · 用分号分隔若干「角色站位项」
  · 每项 = `<角色名> frame <LEFT|RIGHT|CENTER> <foreground|midground|background>`
  · 角色名 = 该镜出场角色的标识（与出图材料 identity_block / 分镜出场设定一致）
  · 画面坐标语义：
      LEFT  = 画面左侧（viewer's left，即观众视角的左）
      RIGHT = 画面右侧
      CENTER= 画面中央
  · 景深：foreground / midground / background

为什么必须是「画面坐标」而不是「相对关系」
----------------------------------------
  "甲在乙左边" 这类相对关系，在模型重绘时会被重新解算 → 每镜可能翻转。
  "甲在画面左侧" 是**绝对画面坐标**，与参考图/首帧像素同一坐标系 → 可被逐字核对。

端到端数据流（本模块是枢纽）
--------------------------
    分镜.md「对位」──(人工/半自动坐标化，见 blocking_from_storyboard.py)──▶
    CSV `blocking` 列  ──┬──▶ 出图端 frames_common.compose_prompt()
                         │        → 注入 [2 站位] 段 → 首帧像素即带正确站位
                         ├──▶ H3 端  csv_to_timeline.build_prompt()
                         │        → r2v：注入站位声明；fl2v：声明"以首帧为准"
                         └──▶ 门禁   h3_lint/check_blocking.py
                                  → 格式 / 缺项 / 跨镜跳变 / 与正文方位词冲突

fl2v 与 r2v 的关键差别（不可混用）
----------------------------------
  · fl2v：首帧是唯一像素锚。段 prompt 里**任何**方位描述都可能与首帧打架
    （经验库 §28.12 就是这么翻车的）。因此 fl2v 下 H3 段 prompt
    **不复制** blocking 的具体左右，而是声明"站位以首帧为准，不得交换"。
    真正把站位钉死的是**出图阶段**：blocking 进了出图 prompt，首帧像素就正确。
  · r2v：refs 带角色板/服装板，语义与像素双约束。把 blocking 注入段 prompt
    可让语义侧与像素侧同源，避免"文字说左、画面在右"。

本模块不 import 其它业务模块，保持零依赖、可被门禁单独调用。
"""

from __future__ import annotations

import re
from typing import NamedTuple

# ---------------------------------------------------------------- 词表

#: 站位契约在 CSV 里的列名（可选列）
BLOCKING_COLUMN = "blocking"

#: 合法画面水平位置
HORIZONTAL = ("LEFT", "RIGHT", "CENTER")

#: 合法景深
DEPTH = ("foreground", "midground", "background")

#: 站位项解析：<角色名> frame <水平> <景深>
BLOCKING_ITEM_RE = re.compile(
    r"(?P<name>[^;]+?)\s+frame\s+(?P<horiz>LEFT|RIGHT|CENTER)\s+"
    r"(?P<depth>foreground|midground|background)",
    re.IGNORECASE,
)

#: 中文方位词（检测 detailed_description 里是否有方位描述）
_CN_BODY_PARTS = (
    "左手", "右手", "左臂", "右臂", "左肩", "右肩", "左腿", "右腿", "左脚", "右脚",
    "左手边", "右手边", "左首", "右首", "左颊", "右颊", "左耳", "右耳", "左眼", "右眼",
)
_EN_BODY_PARTS = (
    "left hand", "right hand", "left arm", "right arm", "left shoulder",
    "right shoulder", "left leg", "right leg", "left foot", "right foot",
    "left eye", "right eye", "left cheek", "right cheek", "left ear", "right ear",
)

_CN_LEFT = re.compile(r"左")
_CN_RIGHT = re.compile(r"右")
_EN_LEFT = re.compile(r"\bleft\b", re.IGNORECASE)
_EN_RIGHT = re.compile(r"\bright\b", re.IGNORECASE)


class Blocking(NamedTuple):
    """一条站位项。"""
    name: str       # 角色名（去空白）
    horiz: str      # LEFT / RIGHT / CENTER
    depth: str      # foreground / midground / background

    @property
    def short(self) -> str:
        return f"{self.name} {self.horiz}"


class BlockingError(ValueError):
    """站位契约不合法。"""


# ---------------------------------------------------------------- 解析

def parse_blocking(text: str | None) -> list[Blocking]:
    """解析 blocking 列。宽松模式：只返回能识别出的合法项，非法项由 lint 单独报。"""
    if not text:
        return []
    out: list[Blocking] = []
    for chunk in re.split(r"[;\n；]+", text):
        chunk = chunk.strip()
        if not chunk:
            continue
        m = BLOCKING_ITEM_RE.search(chunk)
        if not m:
            continue
        out.append(Blocking(
            name=m.group("name").strip(),
            horiz=m.group("horiz").upper(),
            depth=m.group("depth").lower(),
        ))
    return out


def blocking_syntax_errors(text: str | None, sid: str = "") -> list[str]:
    """检查 blocking 列的**格式**。返回错误串列表（空 = 格式合法）。

    判定"非空但一条也解析不出来"为错误——多半是写了自然语言而非契约格式。
    """
    raw = (text or "").strip()
    if not raw:
        return []
    errs: list[str] = []
    items = parse_blocking(raw)
    if not items:
        return [f"{sid}: blocking 非空但无法解析出任何站位项——"
                f"格式须为 '<角色名> frame LEFT foreground; <角色名> frame RIGHT midground'"]
    # 逐段检查是否有无法解析的残段（避免整段被忽略）
    for chunk in re.split(r"[;\n；]+", raw):
        chunk = chunk.strip()
        if chunk and not BLOCKING_ITEM_RE.search(chunk):
            errs.append(f"{sid}: blocking 片段无法解析：{chunk!r}")
    # 角色名重复
    names = [b.name for b in items]
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        errs.append(f"{sid}: blocking 角色重复：{', '.join(dup)}")
    # 同一水平位置被两人占用（画面上不可能重叠）
    horiz = [b.horiz for b in items if b.horiz != "CENTER"]
    dup_h = sorted({h for h in horiz if horiz.count(h) > 1})
    if dup_h:
        errs.append(f"{sid}: blocking 中 {', '.join(dup_h)} 被多个角色占用（画面上会重叠）")
    return errs


def blocking_to_english(items: list[Blocking]) -> str:
    """站位契约 → 一句可直接进 prompt 的英文站位句。

    例：LUCHEN frame LEFT foreground; SUWAN frame RIGHT midground
      → "LUCHEN stands at the LEFT of the frame in the foreground,
         SUWAN stands at the RIGHT of the frame in the midground."
    """
    if not items:
        return ""
    parts = []
    for b in items:
        parts.append(
            f"{b.name} stands at the {b.horiz} of the frame in the {b.depth}"
        )
    if len(parts) == 1:
        return parts[0] + "."
    return "; ".join(parts[:-1]) + "; and " + parts[-1] + "."


def blocking_phrase(items: list[Blocking]) -> str:
    """紧凑短语形式，用于 H3 段 prompt（比整句更省 token）。"""
    return "; ".join(f"{b.name} {b.horiz} {b.depth}" for b in items)


# ---------------------------------------------------------------- 正文方位词检测

def _strip_body_parts(text: str) -> str:
    """去掉"左手/right hand"这类身体部位词，避免把身体侧当成画面方位。"""
    t = text
    for p in _CN_BODY_PARTS:
        t = t.replace(p, "")
    for p in _EN_BODY_PARTS:
        t = re.sub(re.escape(p), "", t, flags=re.IGNORECASE)
    return t


def detect_sides(text: str | None) -> set[str]:
    """从自然语言正文里检测画面方位词。返回 {"LEFT"} / {"RIGHT"} / {"LEFT","RIGHT"} / set()。

    只用于**发现冲突**，不做语义归属——自然语言里"左"指谁需要上下文，
    强行归属容易误判，因此这里只判断"这一镜有没有左右描述"。
    """
    if not text:
        return set()
    t = _strip_body_parts(text)
    sides: set[str] = set()
    if _CN_LEFT.search(t) or _EN_LEFT.search(t):
        sides.add("LEFT")
    if _CN_RIGHT.search(t) or _EN_RIGHT.search(t):
        sides.add("RIGHT")
    return sides


def sides_conflict(items: list[Blocking], desc: str | None) -> list[str]:
    """blocking 契约与正文方位词是否冲突。

    规则：
      · blocking 写了 LEFT，正文却只说 RIGHT（或反之）→ 冲突（很可能正反了）
      · 正文同时说左右都有（"两人分立画面两侧"）而 blocking 只给了一侧 → 提示
    """
    if not items:
        return []
    sides = detect_sides(desc)
    if not sides:
        return []
    declared = {b.horiz for b in items if b.horiz != "CENTER"}
    if not declared:
        return []
    errs: list[str] = []
    if declared == {"LEFT"} and "RIGHT" in sides and "LEFT" not in sides:
        errs.append("blocking 声明角色在画面左侧，但正文只描述了「右」侧——"
                    "两者可能正反了（经验库 §28.12 的语义/像素打架）")
    if declared == {"RIGHT"} and "LEFT" in sides and "RIGHT" not in sides:
        errs.append("blocking 声明角色在画面右侧，但正文只描述了「左」侧——"
                    "两者可能正反了（经验库 §28.12 的语义/像素打架）")
    return errs


# ---------------------------------------------------------------- 跨镜跳变

def cross_shot_jumps(rows: list[dict]) -> list[str]:
    """同一 continuity_group 内，同一角色的画面左右位置跳变检测。

    这是"站位经常不对"最常见的可见症状：相邻两镜同一角色忽然左右互换。
    合法例外（有意越轴）由 blocking 契约本身表达——越轴就换 LEFT/RIGHT，
    但换的同时应当是**剧情需要**，因此这里只报 ERROR 并附镜号，供人工确认。

    单人镜不参与（无对照对象）。
    """
    from collections import defaultdict

    by_group: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        g = (r.get("continuity_group") or "").strip()
        if g:
            by_group[g].append(r)

    errs: list[str] = []
    for group, items in by_group.items():
        # 按镜号排序
        items = sorted(items, key=lambda r: _shot_sort_key(r.get("shot_id", "")))
        last_pos: dict[str, tuple[str, str]] = {}   # name -> (horiz, shot_id)
        for r in items:
            sid = (r.get("shot_id") or "").strip()
            for b in parse_blocking(r.get("blocking")):
                if b.horiz == "CENTER":
                    continue
                prev = last_pos.get(b.name)
                if prev and prev[0] != b.horiz:
                    errs.append(
                        f"{sid}: 角色 {b.name} 画面位置从 {prev[0]}（{prev[1]}）跳到 {b.horiz}"
                        f"（同组 {group}）——跨镜左右互换，若非有意越轴请改 blocking"
                    )
                last_pos[b.name] = (b.horiz, sid)
    return errs


def _shot_sort_key(sid: str) -> tuple:
    digits = re.sub(r"\D", "", sid or "")
    return (int(digits) if digits else 10**9, sid or "")


# ---------------------------------------------------------------- 缺项判定

# 场景类关键词：出现在 <Subject N> 的描述里就不是人物，不能算角色
SCENE_WORDS = (
    "grove", "lake", "boat", "cliff", "terrace", "corridor", "path", "room",
    "hall", "night", "scene", "forest", "stone", "valley", "street", "rain",
    "bamboo", "pine", "reed", "terrazzo", "floor", "sky", "moon", "sun",
    "竹林", "湖", "舟", "崖", "台", "走廊", "山径", "石", "地面", "天空",
    "夜", "雾", "雨", "月", "日", "灯", "光",
)

#: 参考板 / 道具板类描述——是**素材**不是人物，不能算角色
BOARD_WORDS = (
    "reference", "board", "sheet", "plate", "pair board", "costume master",
    "character sheet", "anchor", "cue for", "costume pair",
    "参考板", "定妆板", "场景板", "服装板", "锚",
)


def subject_is_character(desc: str) -> bool:
    """判断 <Subject N> 的描述是否是**人物**（而非场景/道具/参考图）。

    实测 CSV 写法（东方不败 EP）：
        <Subject 1> is the swordsman in a moon-white robe   → 人物
        <Subject 2> is the night bamboo grove                → 场景
        <Subject 3> is the cliff-top stone terrace           → 场景
        <Subject 4> is the costume pair board                → 参考板
    把 Subject 2/3 当成"第二、第三个角色"会让单人镜被误判成双人镜。
    """
    d = (desc or "").strip().lower()
    if not d:
        return False
    if any(w in d for w in SCENE_WORDS):
        return False
    # 参考板 / 道具板是素材，不是人物
    if any(w in d for w in BOARD_WORDS):
        return False
    # 人物特征词
    person_words = (
        "man", "woman", "boy", "girl", "swordsman", "swordswoman", "figure",
        "person", "people", "character", "player", "musician", "monk", "warrior",
        "robe", "suit", "coat", "dress", "uniform", "hair", "face", "he ", "she ",
        "客", "师", "僧", "侠", "女", "男", "长衫", "长袍", "白袍", "剑",
    )
    return any(w in d for w in person_words)


def cast_names_from_row(row: dict) -> list[str]:
    """从一行 CSV 里提取**人物**角色名。

    只收被描述为人物的 <Subject N>；场景/道具/参考板一律排除。
    """
    names: list[str] = []
    for b in parse_blocking(row.get("blocking")):
        if b.name not in names:
            names.append(b.name)
    if names:
        return names
    subj = row.get("subject_definitions") or ""
    for m in re.finditer(r"<Subject\s*(\d+)>\s*(?:is|are)\s*([^.,;\n]{2,60})", subj):
        desc = m.group(2).strip()
        if subject_is_character(desc):
            tag = f"<Subject {m.group(1)}>"
            if tag not in names:
                names.append(tag)
    return names


def needs_blocking(row: dict) -> bool:
    """这一镜是否**应当**有站位契约。

    判定：出现两个及以上**人物** → 双人镜，必须写站位。
    单人镜写不写都允许（一个人没有"谁左谁右"的问题）。
    角色数无法可靠判定时返回 False（不误伤）。
    """
    names = cast_names_from_row(row)
    if len(names) >= 2:
        return True
    # 退而求其次：正文里明确出现"两人/双人/二人"等表述 → 视为双人镜
    desc = (row.get("detailed_description") or "") + " " + (row.get("summary") or "")
    if re.search(r"两人|双人|二人|同框\s*两", desc):
        return True
    return False


# ---------------------------------------------------------------- 自检

if __name__ == "__main__":  # pragma: no cover
    demo = "LUCHEN frame LEFT foreground; SUWAN frame RIGHT midground"
    items = parse_blocking(demo)
    print("parse:", items)
    print("english:", blocking_to_english(items))
    print("syntax_errors:", blocking_syntax_errors(demo, "S002"))
    print("syntax_errors(乱写):", blocking_syntax_errors("两人面对面站着", "S002"))
    print("sides(LUCHEN在左, 正文说右):",
          sides_conflict(items, "the man stands at the right of the frame"))
    rows = [
        {"shot_id": "S001", "continuity_group": "G01", "blocking": "A frame LEFT foreground; B frame RIGHT midground"},
        {"shot_id": "S002", "continuity_group": "G01", "blocking": "A frame RIGHT foreground; B frame LEFT midground"},
    ]
    print("cross_shot_jumps:", cross_shot_jumps(rows))
