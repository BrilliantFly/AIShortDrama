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

站位契约 v2（2026-11-30 第二轮扩展：朝向 + 场景地标）
--------------------------------------------------
第一轮只解决了「谁在画面左/右」，但真实分镜的「对位」字段还携带两类信息没被承接：

    「对位：两人隔三步正面对峙，机位守 180° 轴线同侧，固定正面双人中景。」
    「对位：两人并肩同向，机位守 180° 轴线同侧，固定背面双人中景。」
    「出场设定：白衣琴师…坐于舟首抚琴；青衫客…坐于舟尾按箫。」

  → **朝向**（正面对峙 / 并肩同向 / 背对镜头 / 侧对镜头）——决定人物面朝哪
  → **场景地标**（舟首 / 舟尾 / 矮几 / 竹林空地 / 石台）——决定人物贴在场景的哪个位置

于是契约项扩展为：

    blocking = "LUCHEN frame LEFT foreground facing RIGHT anchor BOAT_BOW; \
                SUWAN frame RIGHT midground facing LEFT anchor BOAT_STERN"

  · `facing <LEFT|RIGHT|CAMERA|AWAY>`：
      LEFT   = 面朝画面左侧
      RIGHT  = 面朝画面右侧
      CAMERA = 面向镜头
      AWAY   = 背对镜头
  · `anchor <地标名>`：人物相对**场景固定物**的位置（如舟首 / 矮几 / 石台）

**为什么必须加 anchor（场景地标）**
------------------------------------
「人物相对场景的位置」和「人物相对另一人的位置」是**两件事**：
  · frame/facing 管的是**画面内**关系——谁在左、面朝哪
  · anchor 管的是**场景内**关系——他站在舟首还是舟尾、靠着矮几还是竹林空地

多人物镜切单人物镜时，画面坐标必然要变（只剩一个人，占满画面是合理的），
但**场景地标不能变**：他还在舟首，还靠着那张矮几。若不写死 anchor，
单人物镜就会把人物"挪"到场景别处（这正是「相对场景的位置也会变」的症状）。

**为什么必须加 facing（朝向）**
--------------------------------
切到单人物镜时，画面里没了对手，模型会重新决定人物面朝哪 →
多人物镜里"面朝对手"的人，切过去可能突然背对镜头。
facing 把"面朝哪个方向"钉死，与 anchor 一起构成单人物镜的继承依据。

**单人镜不再豁免（这是 v2 的核心修正）**
------------------------------------------
v1 的 `needs_blocking()` 认为「一个人没有谁左谁右的问题」→ 单人镜豁免站位契约。
**这个判断是错的**：多→单切换时，单人镜恰恰是**继承断裂点**——
  · 双人镜有契约（谁左谁右 + 朝向 + 地标）
  · 单人镜契约为空 → 出图 prompt 没有 [2 站位] 段 → 模型自由发挥
  · 结果：人物相对场景的位置、朝向全变，且**没有任何门禁能发现**
所以 v2 起：**凡是有人物的镜头都必须写站位契约**（单人镜也要写 facing + anchor）。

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
                                  → v2 新增：多→单切镜继承一致性 / 单人物镜缺地标

v2 相对 v1 的变化（2026-11-30 第二轮，治「多→单切换时位置与方向也变」）
---------------------------------------------------------------------
v1 只解决了「谁在画面左/右」这一维，实测仍出现：
    「分镜出的图片多人物场景切换单人物场景，人物相对场景的位置、方向也会变」

拆开看是两个独立维度，v1 完全没有承接：
  1. **相对场景的位置**（人物贴在场景的哪个固定物旁：舟首 / 矮几 / 石台）
  2. **朝向**（面朝哪：正对镜头 / 侧对 / 背对）

且 v1 的 `needs_blocking()` 显式豁免了单人镜 → 切到单人物镜时契约列为空
→ 出图 prompt 没有 [2 站位] 段 → 模型完全自由发挥 → 位置与方向一起变。

v2 的三处结构性修改：
  1. 契约项扩展 `facing` + `anchor`（见上方格式说明），老格式仍可解析
  2. **单人镜不再豁免**（needs_blocking 改为有人物就必须写契约）
  3. 新增切镜继承门禁（cut_inheritance_errors / solo_missing_anchor）：
     多→单切镜时，单人镜必须承接前一镜的 facing 与 anchor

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

#: 合法朝向（v2 新增）
FACING = ("LEFT", "RIGHT", "CAMERA", "AWAY")

#: 站位项解析：<角色名> frame <水平> <景深> [facing <朝向>] [anchor <地标>]
#:
#: v1：`<name> frame LEFT foreground`
#: v2：`<name> frame LEFT foreground facing RIGHT anchor BOAT_BOW`
#:
#: facing / anchor 均为**可选**：老 CSV（v1 格式）继续可解析，不破坏兼容。
# v3：加 "angle <机位角度>" 维度。
#   契约格式：<角色名> frame LEFT foreground facing RIGHT anchor BOAT_BOW [angle PROFILE]
#
#   为什么要有它：同一场景里从**正面机位**换到**侧面机位**（都在 180° 轴线
#   同侧），人物相对场景**没动**，但画面左右必然互换、朝向表达必然改写。
#   这是合法的机位变化，不是人物跳位。没有这一维，门禁分不清
#   「换机位」与「人物乱动」——只能一律报错，把真问题淹在假问题里。
#
#   机位角度：FRONT 正面 / PROFILE 侧面 / BACK 背面 / OTS 过肩 / HIGH 俯拍 / LOW 仰拍
BLOCKING_ITEM_RE = re.compile(
    r"(?P<name>[^;]+?)\s+frame\s+(?P<horiz>LEFT|RIGHT|CENTER)\s+"
    r"(?P<depth>foreground|midground|background)"
    r"(?:\s+facing\s+(?P<facing>LEFT|RIGHT|CAMERA|AWAY))?"
    r"(?:\s+anchor\s+(?P<anchor>[A-Za-z0-9_\u4e00-\u9fff]+))?"
    r"(?:\s+angle\s+(?P<angle>FRONT|PROFILE|BACK|OTS|HIGH|LOW))?",
    re.IGNORECASE,
)

# ---------------------------------------------------------------- 台词提取（真源）

#: CSV 里逐字台词的两种实测格式：
#:   1. 中文引号： 「这酒，敬无名。」        —— 视频提示词.md / 早期 CSV
#:   2. 官方标签： <d>[Chinese] 这酒，敬无名。</d>  —— 东方不败等按官方 base-en
#:      格式产出的 CSV
#:
#: v4：旧实现只认第 1 种，第 2 种会被静默漏掉 → fl2v 下台词不进 prompt，
#: **口型无驱动**，而门禁又因找不到「」而报"无逐字台词"——
#: 看起来像数据缺失，实际是提取器认不出格式。
_DIALOGUE_PATTERNS = (
    re.compile(r"「(.+?)」"),
    re.compile(r"<d>\s*\[Chinese\]\s*(.+?)\s*</d>", re.I | re.S),
    re.compile(r"<d>\s*(?:\[Chinese\]\s*)?(.+?)\s*</d>", re.I | re.S),
)


def extract_dialogue(text: str) -> list[str]:
    """从正文里抽出逐字台词列表（支持两种实测格式）。

    返回按出现顺序的台词文本（不含引号/标签本身）。
    """
    if not text:
        return []
    # 按**出现位置**收集再排序去重——同一句台词可能被多个 pattern 命中
    # （如 <d>[Chinese] X。</d> 同时匹配第 2、3 条），按内容去重会漏。
    hits: list[tuple[int, str]] = []
    for pat in _DIALOGUE_PATTERNS:
        for m in pat.finditer(text):
            q = m.group(1).strip()
            if q:
                hits.append((m.start(), q))
    hits.sort(key=lambda kv: kv[0])
    out: list[str] = []
    for _, q in hits:
        # 剥掉语言标记（[Chinese] / [English]…），那是标签不是台词
        q = re.sub(r"^\[[A-Za-z]+\]\s*", "", q).strip()
        if q and (not out or out[-1] != q):
            out.append(q)
    return out


def has_dialogue(text: str) -> bool:
    """正文里是否含逐字台词（任一格式）。"""
    return bool(extract_dialogue(text))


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
    facing: str = ""   # v2：LEFT / RIGHT / CAMERA / AWAY，空=未声明
    anchor: str = ""   # v2：场景地标锚点（舟首 / 矮几 / 石台…），空=未声明
    angle: str = ""    # v3：机位角度 FRONT/PROFILE/BACK/OTS/HIGH/LOW，空=未声明

    @property
    def short(self) -> str:
        return f"{self.name} {self.horiz}"

    @property
    def has_direction(self) -> bool:
        """是否声明了朝向。单人镜靠它保证"切过去别把人物转个向"。"""
        return bool(self.facing)

    @property
    def has_anchor(self) -> bool:
        """是否声明了场景地标。单人镜靠它保证"人物还站在原地"。"""
        return bool(self.anchor)

    @property
    def has_angle(self) -> bool:
        """是否声明了机位角度。"""
        return bool(self.angle)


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
            facing=(m.group("facing") or "").upper(),
            anchor=(m.group("anchor") or "").strip(),
            angle=(m.group("angle") or "").upper(),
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
    # v2：facing / anchor 字段合法性
    for b in items:
        if b.facing and b.facing not in FACING:
            errs.append(f"{sid}: 角色 {b.name} 的 facing={b.facing!r} 非法"
                        f"（合法值：{', '.join(FACING)}）")
        if b.anchor and not re.fullmatch(r"[A-Za-z0-9_一-鿿]+", b.anchor):
            errs.append(f"{sid}: 角色 {b.name} 的 anchor={b.anchor!r} 非法"
                        f"（只能用字母/数字/下划线/中文，不要带空格或标点）")
    # v2：facing 与 frame 的语义打架
    #   站在画面最左却面朝画面最右 → 合理（朝对手）；站最左面朝最左 → 背对对手
    #   站在画面最左却背对镜头 → 常见（背身）也合理。
    #   真正矛盾的是「facing AWAY + foreground」：前景人物几乎不会完全背对
    #   镜头，容易是写反了 → 放 warns（见 blocking_warnings），不阻断。
    return errs


def blocking_warnings(text: str | None, sid: str = "") -> list[str]:
    """blocking 的**软提醒**（不阻断，但值得人工看一眼）。"""
    warns: list[str] = []
    for b in parse_blocking(text):
        if b.facing == "AWAY" and b.depth == "foreground":
            warns.append(f"{sid}: 角色 {b.name} 同时 facing AWAY 与 foreground，"
                         f"前景人物通常不会完全背对镜头，请确认是否写反")
    return warns


#: 朝向 → 进 prompt 的英文表述
#:
#: 注意用词区分「面朝方向」与「背对」：
#:   facing LEFT  = 面朝画面左侧（profile, looking to the viewer's left）
#:   facing AWAY  = 背对镜头（back to camera）
#: 这两个不能混：模型对 "looking away" 与 "back to camera" 的理解不同。
FACING_PHRASE = {
    "LEFT": "turned toward the left side of the frame",
    "RIGHT": "turned toward the right side of the frame",
    "CAMERA": "facing the camera",
    "AWAY": "with his back to the camera",
}


def blocking_to_english(items: list[Blocking]) -> str:
    """站位契约 → 一句可直接进 prompt 的英文站位句。

    例：LUCHEN frame LEFT foreground facing RIGHT anchor BOAT_BOW
      → "LUCHEN stands at the LEFT of the frame in the foreground, turned
         toward the right side of the frame, positioned beside the boat's bow."

    单人镜场景下这句尤其重要：它是"切过去时人物还在原地、还朝着那个方向"
    的唯一载体（画面坐标会变，地标与朝向不会）。
    """
    if not items:
        return ""
    parts = []
    for b in items:
        seg = f"{b.name} stands at the {b.horiz} of the frame in the {b.depth}"
        if b.facing:
            seg += f", {FACING_PHRASE.get(b.facing, b.facing.lower())}"
        if b.anchor:
            seg += f", positioned beside the {b.anchor.replace('_', ' ').lower()}"
        parts.append(seg)
    if len(parts) == 1:
        return parts[0] + "."
    return "; ".join(parts[:-1]) + "; " + parts[-1] + "."


def blocking_phrase(items: list[Blocking]) -> str:
    """紧凑短语形式，用于 H3 段 prompt（比整句更省 token）。"""
    out = []
    for b in items:
        seg = f"{b.name} {b.horiz} {b.depth}"
        if b.facing:
            seg += f" facing {b.facing}"
        if b.anchor:
            seg += f" anchor {b.anchor}"
        out.append(seg)
    return "; ".join(out)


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

    v2：改用 canonical_key 归一角色名，避免同一角色在相邻镜里写法不同
    （中文名 / <Subject N> / 英文名）导致漏判。

    v2：只在**同一场景**内检查——换了场景（场景板不同）时人物位置本就该重设。
    实测一个 continuity_group 内可跨多个场景（GROVE/LAKE/CLIFF/TRAIL），
    不加限定会大量误报。

    单人镜不参与（无对照对象）——但单人镜的**朝向/地标继承**由
    cut_inheritance_errors 单独把关。
    """
    errs: list[str] = []
    for group, items in _group_rows(rows).items():
        last_pos: dict[str, tuple[str, str]] = {}   # key -> (horiz, shot_id)
        last_scene = ""
        last_angle = ""
        for r in items:
            sid = (r.get("shot_id") or "").strip()
            scene = _scene_key(r)
            if scene != last_scene:
                # 换场景 → 画面坐标重新起算，清空基准
                last_pos.clear()
                last_scene = scene
                last_angle = ""
            angle = _row_angle(r)
            # v3：**换了机位角度时，画面左右互换是合法结果**。
            # 同一场景从正面机位换到侧面机位（仍在 180° 轴线同侧），
            # 人物相对场景没动，但观众视角转了 90° → 左右必然互换。
            # 这不是越轴，不该报错——否则真问题会被假问题淹没。
            moved = angle_changed(last_angle, angle)
            if moved:
                last_pos.clear()
            for key, b in _row_cast_map(r).items():
                if b.horiz == "CENTER":
                    continue
                prev = last_pos.get(key)
                if prev and prev[0] != b.horiz and not moved:
                    errs.append(
                        f"{sid}: 角色 {b.name} 画面位置从 {prev[0]}（{prev[1]}）跳到 {b.horiz}"
                        f"（同组 {group}）——跨镜左右互换，若非有意越轴请改 blocking"
                    )
                last_pos[key] = (b.horiz, sid)
            if angle:
                last_angle = angle
    return errs


#: 机位角度对「画面左右 / 朝向」的约束力。
#:
#: 电影常识：**180° 轴线**约束的是「谁在轴线哪一侧」，不是「谁在画面左」。
#: 同一场景里从正面机位换到侧面机位（仍在轴线同侧），人物相对场景没动，
#: 但画面左右必然互换——因为观众视角转了 90°。
#:
#: 所以：
#:   · angle 相同或未声明 → 画面左右/朝向变化 = 真的跳位，要报
#:   · angle 不同（合法的换机位）→ 画面左右/朝向变化 = 视角变化的必然结果，不报
#:   · **场景地标（anchor）任何情况下都不该变** —— 换机位不改变人物在场景里的位置
_ANGLE_ORIENTATION_LOOSE = {"FRONT", "PROFILE", "BACK", "OTS", "HIGH", "LOW"}


def angle_changed(prev_angle: str, cur_angle: str) -> bool:
    """两镜机位角度是否发生了**有意义的**变化。

    都未声明 → False（无从判断，按没变处理，保持严格）。
    声明了不同的角度 → True（换机位，屏幕左右/朝向的改写是合法结果）。
    """
    a = (prev_angle or "").upper()
    b = (cur_angle or "").upper()
    if not a or not b:
        return False
    return a != b


def _row_angle(row: dict) -> str:
    """取本镜的机位角度（契约里任一项声明了 angle 即取之）。"""
    for b in parse_blocking(row.get(BLOCKING_COLUMN) or ""):
        if b.angle:
            return b.angle
    return ""


def _shot_sort_key(sid: str) -> tuple:
    digits = re.sub(r"\D", "", sid or "")
    return (int(digits) if digits else 10**9, sid or "")


# ---------------------------------------------------------------- 多→单切镜继承

def _group_rows(rows: list[dict]) -> dict[str, list[dict]]:
    """按 continuity_group 分组，组内按镜号排序。"""
    from collections import defaultdict
    by_group: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        g = (r.get("continuity_group") or "").strip()
        if g:
            by_group[g].append(r)
    for g in by_group:
        by_group[g].sort(key=lambda r: _shot_sort_key(r.get("shot_id", "")))
    return by_group


def _scene_key(row: dict) -> str:
    """本镜的**场景标识**（同一场景 = 同一处）。

    取 ref_scene_plate（场景板路径）：同一场景在同一个 continuity_group 里
    通常共用同一张场景板，实测：
        S001 GROVE / S002 LAKE / S003 CLIFF / S004 CLIFF / S005 TRAIL
    → S003→S004 才是真正的"同场景相邻"，其余都是换了场景。

    没有场景板时回落到 continuity_group（保守：宁可少查，也不误报）。
    """
    plate = (row.get("ref_scene_plate") or "").replace("\\", "/").strip()
    if plate:
        return plate
    return (row.get("continuity_group") or "").strip()


def cut_inheritance_errors(rows: list[dict]) -> list[str]:
    """**多→单切镜的继承一致性**检查（本轮核心，v2 新增）。

    症状：「分镜出的图片，多人物场景切换到单人物场景，人物相对场景的位置、
    方向也会变」。

    根因：多人物镜的契约写死了每个人的画面坐标，但**切到单人物镜时**：
      · 若单人镜没有站位契约 → 出图 prompt 没有 [2 站位] 段
        → 模型自由发挥，人物相对场景的位置与朝向全变
      · 若单人镜只写了 frame（画面坐标）而没写 facing / anchor
        → 画面坐标会变（合理，单人镜常居中），但**朝向与场景地标也会跟着变**
          （不合理：他还在舟首，怎么切过去就跑到竹林空地了？）

    本检查做两件事：
      1. **漏写**：切到单人物镜时，该角色必须带 facing + anchor，
         否则模型无据可依 → 人物相对场景的位置与朝向会漂
      2. **不一致**：同一个角色在相邻两镜里，anchor 变了 / facing 变了，
         而中间没有交代「他走了」「他转身」→ 判为跳变

    **只在同一场景内检查**：换了场景（场景板不同）时，人物的位置与朝向
    本来就该重新确定，此时报"跳变"是误报。
    同组 ≠ 同场景——实测一个 continuity_group 内可跨 4 个场景。
    """
    errs: list[str] = []
    for group, items in _group_rows(rows).items():
        for prev, cur in zip(items, items[1:]):
            pid = (prev.get("shot_id") or "").strip()
            cid = (cur.get("shot_id") or "").strip()
            # 换了场景 → 位置与朝向本就该重设，不做继承检查
            if _scene_key(prev) != _scene_key(cur):
                continue
            prev_cast = _row_cast_map(prev)
            cur_cast = _row_cast_map(cur)
            if not prev_cast or not cur_cast:
                # 前镜有契约、后镜没有 → 单独在 needs_blocking 报；这里不重复
                continue
            # v3：换了机位角度 → 朝向的改写是视角变化的必然结果（合法）。
            # 但**地标（anchor）任何情况下都不该变**——换机位不改变人物
            # 在场景里的位置，那是人物自己走了。
            angle_moved = angle_changed(_row_angle(prev), _row_angle(cur))
            # 只对两镜共有的人物做继承检查
            for key, cb in cur_cast.items():
                pb = prev_cast.get(key)
                if pb is None:
                    continue
                # ---- 1. 漏写 facing / anchor ----
                if not cb.has_direction:
                    errs.append(
                        f"{cid}: 角色 {cb.name} 缺 facing（朝向）——"
                        f"承接自 {pid}，切到单人物镜时模型会自己决定面朝哪，"
                        f"人物方向会变（写成 'facing LEFT/RIGHT/CAMERA/AWAY'）"
                    )
                if not cb.has_anchor:
                    errs.append(
                        f"{cid}: 角色 {cb.name} 缺 anchor（场景地标）——"
                        f"承接自 {pid}，切到单人物镜时人物会脱离原来的场景位置"
                        f"（他还在舟首/矮几旁，不能切过去就跑到别处）。"
                        f"写成 'anchor <地标名>'，与 {pid} 保持一致"
                    )
                # ---- 2. 不一致 ----
                if pb.has_anchor and cb.has_anchor and pb.anchor != cb.anchor:
                    errs.append(
                        f"{cid}: 角色 {cb.name} 的场景地标从 {pb.anchor}（{pid}）"
                        f"变成 {cb.anchor}——人物相对场景的位置跳变；"
                        f"若确为走位，请在分镜「对位」里写明并同步更新契约"
                    )
                if (pb.has_direction and cb.has_direction
                        and pb.facing != cb.facing and not angle_moved):
                    errs.append(
                        f"{cid}: 角色 {cb.name} 的朝向从 {pb.facing}（{pid}）"
                        f"变成 {cb.facing}——人物方向跳变；"
                        f"若确为转身，请用 'facing CAMERA/AWAY' 明确表达并同步更新契约"
                    )
    return errs


def solo_missing_anchor(rows: list[dict]) -> list[str]:
    """单人物镜必须有 anchor（场景地标）。

    与 cut_inheritance_errors 的分工：
      · 这里管"**所有**单人物镜"（哪怕它是本组第一镜，没有前镜可比）
      · 那里管"多→单切镜"的**继承一致性**

    两者互补：单人物镜若没有 anchor，人物相对场景的位置永远无从约束。
    """
    errs: list[str] = []
    for r in rows:
        sid = (r.get("shot_id") or "").strip()
        cast = _row_cast_map(r)
        if not cast:
            continue
        roster = shot_roster(r)
        # 出场人数：取"契约人数"与"权威名单人数"的较大值——
        # 契约可能只写了一部分人，不能据此认为这是单人物镜。
        n_people = max(len(cast), len(roster))
        if n_people != 1:
            continue
        only = next(iter(cast.values()))
        if not only.has_anchor:
            errs.append(
                f"{sid}: 单人物镜缺 anchor（场景地标）——"
                "人物相对场景的位置无从约束；切镜时模型会把人物挪到场景别处。"
                "写成 'anchor <地标名>'（如 BOAT_BOW / LOW_TABLE / BAMBOO_CLEARING）"
            )
    return errs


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

#: 人物特征词（通用品词）——用于判定 <Subject N> 是人还是场景
#:
#: 注意："he "/"she " 这类**必须带前导空格**（词边界），
#: 否则 "the night bamboo grove" 里的 "t**he** " 会被误判成人物。
#: 这里统一用带空格的写法；精确的代词判定在下面用正则补。
PERSON_WORDS = (
    "man", "woman", "boy", "girl", "swordsman", "swordswoman", "figure",
    "person", "people", "character", "player", "musician", "monk", "warrior",
    "robe", "suit", "coat", "dress", "uniform", "hair", "face",
    "客", "师", "僧", "侠", "女", "男", "长衫", "长袍", "白袍", "剑",
)

#: 代词/主语类人物信号（需词边界，避免 "the" 命中 "he"）
_PERSON_PRONOUN_RE = re.compile(
    r"\b(he|she|his|her|him|hers)\b", re.I)

#: ---------------------------------------------------------------- Subject 解析真源
#:
#: v2 缺陷修正（2026-11-30 第三轮排查）：
#:
#: 真实 CSV 的 subject_definitions 用**全角**分号「；」分隔各 Subject 的描述：
#:
#:     <Subject 1> is Jiang Chi in <Picture 2>：flat brow bones；short tousled
#:     black hair；<Subject 2> is Lin Wan in <Picture 3>：long black hair；…
#:
#: 而旧正则 `([^.,;\n]{2,60})` 的字符类只排除了**半角** `.;,` 与换行，
#: **全角「；」不在其中** → `<Subject 1>` 的描述一路吞掉 `<Subject 2>`，
#: 于是 `<Subject 2>` 整个从解析结果里消失。
#:
#: 后果是三处连锁失效：
#:   1. 出图层 `_subject_display_names` 丢 Subject → prompt 残留 "Subject 2"，
#:      模型不知道那是谁（站位语义直接丢失）
#:   2. `subject_is_character` 把被吞的描述当人物/场景判错
#:   3. `canonical_key` 的名字→Subject 映射错位 → 跨镜继承比对张冠李戴
#:
#: 修复：把「描述终止符」显式列全（半角 + 全角 + 换行），并集中到本正则，
#: 全模块共用一份，杜绝各处正则漂移。
SUBJECT_DEF_RE = re.compile(
    r"<Subject\s*(\d+)>\s*(?:is|are)\s*"
    r"([^.,;；：:\n\r]{2,80})"
)

#: 从 subject_definitions 解析出的「Subject 编号 → 描述」映射。
#: 编号用字符串键（"1"/"2"…），与 blocking 契约里的 `<Subject N>` 对应。
def subject_definitions_map(row: dict) -> dict[str, str]:
    """subject_definitions → {"1": "Jiang Chi in <Picture 2>：…", "2": "…"}。"""
    out: dict[str, str] = {}
    subj = row.get("subject_definitions") or ""
    for m in SUBJECT_DEF_RE.finditer(subj):
        out[m.group(1)] = m.group(2).strip()
    return out


def subject_is_character(desc: str) -> bool:
    """判断 <Subject N> 的描述是否是**人物**（而非场景/道具/参考图）。

    实测 CSV 写法（东方不败 EP）：
        <Subject 1> is the swordsman in a moon-white robe   → 人物
        <Subject 2> is the night bamboo grove                → 场景
        <Subject 3> is the cliff-top stone terrace           → 场景
        <Subject 4> is the costume pair board                → 参考板
    把 Subject 2/3 当成"第二、第三个角色"会让单人镜被误判成双人镜。

    v2 修正：补上**专有名词人物**。实测「EP001 同学会」CSV 写法：
        <Subject 1> is Jiang Chi in <Picture 2>：flat brow bones；…  → 人物（专有名）
        <Subject 2> is the third-floor corridor in <Picture 3>：…  → 场景
    原判定只认通用品词（man/woman/swordsman…），把 "Jiang Chi" 判成非人物
    → 单人镜被误判为"无人物镜"→ 门禁与契约全漏。

    判定顺序（分层，先排除后肯定）：
      1. 剥掉 H3 引用尾巴（"Jiang Chi in <Picture 2>" → "Jiang Chi"）
      2. 参考板/道具板 → 非人物
      3. 人物品词（man/woman/robe…）→ 人物
      4. 场景品词（grove/lake/corridor…）→ 非人物
      5. 专有名词（"Jiang Chi"）→ 人物
    """
    raw = (desc or "").strip()
    if not raw:
        return False
    # 剥掉 H3 引用尾巴与中文分句，取主语部分
    head = re.sub(r"\s+in\s*<Picture\s*\d+>", "", raw)
    head = re.split(r"[：:；;]", head)[0].strip()
    if not head:
        return False
    d = head.lower()
    # 参考板 / 道具板是素材，不是人物（先于人物品词判定：
    # "the costume pair board" 里也有 "pair"，不能被当成人物）
    if any(w in d for w in BOARD_WORDS):
        return False
    # 人物品词（通用品词）——最可靠的信号
    if any(w in d for w in PERSON_WORDS):
        return True
    # 代词/主语（带词边界，"the" 不会命中 "he"）
    if _PERSON_PRONOUN_RE.search(d):
        return True
    # 场景品词
    if any(w in d for w in SCENE_WORDS):
        return False
    # v2：**专有名词人物**——"Jiang Chi"、"Lin Wan" 这类人名。
    # 必须在**原始大小写**上判（前面已 lower()，大小写信息丢了）。
    # 规则：去掉冠词后是 2 个以上首字母大写的词 → 人名。
    stripped = re.sub(r"^(the|a|an|The|A|An)\s+", "", head)
    words = re.findall(r"[A-Za-z][A-Za-z'\-]*", stripped)
    if len(words) >= 2 and all(w[0].isupper() for w in words):
        return True
    # 单个大写词（"Jiang"）→ 可能是人名也可能是一词场景，保守判非人物
    return False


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
    for tag, desc in subject_definitions_map(row).items():
        if subject_is_character(desc):
            t = f"<Subject {tag}>"
            if t not in names:
                names.append(t)
    return names


# ---------------------------------------------------------------- 角色身份归一

def shot_roster(row: dict) -> list[str]:
    """本镜的**人物名单**（权威口径）。

    优先取 subject_definitions（这是 H3 契约里的完整出场表），
    场景/道具/参考板按 subject_is_character 过滤。
    判不出时回落到 blocking 里出现的角色名。

    与 cast_names_from_row 的区别：
      · cast_names_from_row 优先 blocking —— 用于"契约里写了谁"
      · shot_roster 优先 subject_definitions —— 用于"这一镜实际有几个人"
    判断"多→单切换"必须用 shot_roster，否则会被"契约只写了一半"误导。
    """
    out: list[str] = []
    for tag, desc in subject_definitions_map(row).items():
        if subject_is_character(desc):
            t = f"<Subject {tag}>"
            if t not in out:
                out.append(t)
    if out:
        return out
    return cast_names_from_row(row)


def canonical_key(row: dict, name: str) -> str:
    """把契约里的角色名归一化成**跨镜可比的稳定键**。

    分镜.md 用中文名（白衣琴师）、CSV 用 <Subject N>、手写 blocking 又可能用
    英文名（LUCHEN）——同一角色在不同镜里写法可能不同，直接比对会漏判。

    v2 修正（2026-11-30 第三轮排查）：**键必须跨镜稳定，不能用 Subject 编号**。

      旧实现：`<Subject N>` → "S<N>"。但 Subject 编号是**本镜的槽位**，
      同一角色在不同镜可以是不同编号（切到某人单独特写时最常见）：

          S01: <Subject 1>=Jiang Chi  <Subject 2>=Lin Wan
          S03: <Subject 1>=Lin Wan    <Subject 2>=Jiang Chi

      用编号做键 → S03 的 Lin Wan 被当成 S01 的 Jiang Chi → 门禁拿两个
      不同角色互比 → **误报**"地标/朝向跳变"；而真正该继承的那对反而漏检。

      新实现：键取**角色的身份主语**（subject_definitions 描述的主语部分），
      跨镜同名即同键 → 编号变了也不影响比对。

      键的三种形态：
        "C:<主语>"  已定位到某个**人物** Subject（跨镜可比）
        "S<N>"      指向非人物 Subject（场景/道具/参考板）——按编号区分即可
        "N:<字面>"  契约里的字面名在 subject_definitions 里找不到对应人物
    """
    n = (name or "").strip()
    defs = subject_definitions_map(row)

    def _by_slot(idx: str) -> str:
        """<Subject N> → 键。"""
        head = _identity_head(defs.get(idx, ""))
        if head and subject_is_character(head):
            return "C:" + _norm_identity(head)
        return f"S{idx}"

    m = re.match(r"^<Subject\s*(\d+)>$", n, re.IGNORECASE)
    if m:
        return _by_slot(m.group(1))

    low = _norm_identity(n)
    if low and low not in _STOPWORD_NAMES:
        # 字面名 → 找回对应的**人物** Subject（名字能被描述里的主语覆盖）
        for idx, desc in defs.items():
            head = _identity_head(desc)
            if not head or not subject_is_character(head):
                continue
            if re.search(r"\b" + re.escape(low) + r"\b", _norm_identity(head)):
                return "C:" + _norm_identity(head)
    return "N:" + low


def _identity_head(desc: str) -> str:
    """描述 → 身份主语短语。

    "Jiang Chi in <Picture 2>：flat brow bones；…" → "Jiang Chi"
    "the qin player"                              → "the qin player"
    """
    head = re.sub(r"\s+in\s*<Picture\s*\d+>", "", (desc or "").strip())
    head = re.split(r"[：:；;]", head)[0].strip()
    return head


def _norm_identity(text: str) -> str:
    """身份键归一：小写 + 压空白。"""
    return re.sub(r"\s+", " ", (text or "").strip().lower())


#: 过于常见、不可能作为角色标识的词——避免 "A" 匹配到
#: "the night lake in a small boat" 里的冠词 "a"，把两个角色张冠李戴。
_STOPWORD_NAMES = frozenset({"a", "an", "the"})


def _subject_descriptions(row: dict) -> dict[str, str]:
    """<Subject N> → 描述原文。用于把 blocking 里的名字映射到 Subject 槽位。"""
    return {f"S{k}": v for k, v in subject_definitions_map(row).items()}


def _row_cast_map(row: dict) -> dict[str, Blocking]:
    """本镜「归一键 → 站位项」。同键多时取先出现的。"""
    out: dict[str, Blocking] = {}
    for b in parse_blocking(row.get("blocking")):
        k = canonical_key(row, b.name)
        out.setdefault(k, b)
    return out


def needs_blocking(row: dict) -> bool:
    """这一镜是否**应当**有站位契约。

    v2 修正（2026-11-30 第二轮）：**单人镜不再豁免**。

    v1 曾判定「一个人没有谁左谁右的问题」→ 单人镜豁免站位契约。
    这个判断是错的：「多人物场景切换单人物场景」正是站位崩坏的场景——
    双人镜写死了谁左谁右，单人镜契约却为空，于是：
        · 出图 prompt 里没有 [2 站位] 段 → 模型自由发挥
        · 人物相对场景的位置（还在不在舟首？还靠着矮几？）与朝向全变
        · 没有任何门禁能发现（v1 的跨镜检查只比对"同一角色的左右"，
          单人镜没有该项，天然跳过）

    所以 v2 起：**凡是有人物的镜头都必须写站位契约**。
    单人镜至少要写 facing（朝向）+ anchor（场景地标），
    这两项正是"切过去别把人物挪个位置、换个朝向"的继承依据。

    无人物镜（空镜/道具镜）不要求。
    """
    names = cast_names_from_row(row)
    if len(names) >= 2:
        return True
    # 退而求其次：正文里明确出现"两人/双人/二人"等表述 → 视为双人镜
    desc = (row.get("detailed_description") or "") + " " + (row.get("summary") or "")
    if re.search(r"两人|双人|二人|同框\s*两", desc):
        return True
    # v2：单人镜同样必须有契约（写朝向 + 地标）
    if len(names) == 1:
        return True
    # 角色数完全判不出时：只要这一镜明显有人物（英文人称/描述），仍要求写契约
    if _looks_like_has_person(desc):
        return True
    return False


def _looks_like_has_person(desc: str) -> bool:
    """正文里是否出现人物迹象（用于角色数判不出时的兜底）。"""
    if not desc:
        return False
    low = desc.lower()
    person_words = (
        "he ", "she ", "his ", "her ", "him", "man", "woman", "figure",
        "swordsman", "player", "person", "someone", "stands", "walks", "sits",
        "他", "她", "人", "客", "师", "僧", "侠", "客", "长老", "女子", "男子",
    )
    return any(w in low for w in person_words)


# ---------------------------------------------------------------- 自检

if __name__ == "__main__":  # pragma: no cover
    demo = "LUCHEN frame LEFT foreground; SUWAN frame RIGHT midground"
    items = parse_blocking(demo)
    print("parse:", items)
    print("english:", blocking_to_english(items))
    print("syntax_errors:", blocking_syntax_errors(demo, "S002"))
    print("syntax_errors(乱写):", blocking_syntax_errors("两人面对面站着", "S002"))

    v2 = ("LUCHEN frame LEFT foreground facing RIGHT anchor BOAT_BOW; "
          "SUWAN frame RIGHT midground facing LEFT anchor BOAT_STERN")
    it2 = parse_blocking(v2)
    print("\nv2 parse:", it2)
    print("v2 english:", blocking_to_english(it2))
    print("v2 syntax:", blocking_syntax_errors(v2, "S002"))

    rows = [
        {"shot_id": "S001", "continuity_group": "G01",
         "subject_definitions": "<Subject 1> is the qin player\n<Subject 2> is the xiao player",
         "blocking": "A frame LEFT foreground; B frame RIGHT midground"},
        {"shot_id": "S002", "continuity_group": "G01",
         "subject_definitions": "<Subject 1> is the qin player",
         "blocking": "A frame CENTER foreground"},
    ]
    print("\ncut_inheritance_errors:", cut_inheritance_errors(rows))
    print("solo_missing_anchor:", solo_missing_anchor(rows))
