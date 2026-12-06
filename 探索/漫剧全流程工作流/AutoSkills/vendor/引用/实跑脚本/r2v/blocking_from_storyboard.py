#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
blocking_from_storyboard.py — 把分镜.md 的「对位」翻译成画面坐标站位契约

为什么需要这个工具（2026-11-30 排查）
------------------------------------
「分镜图片人物站位经常不对」的根因不是模型随机，而是**链路没有站位数据层**：

    分镜.md「对位」──✗ 无处安放 ──▶ CSV 19 字段（无站位列）──▶ 出图 prompt（无站位段）

分镜.md 的「对位」写的是**世界坐标 + 抽象关系**：

    「对位：两人隔三步正面对峙，机位守 180° 轴线同侧，固定正面双人中景。」

这句话对人够用，对模型不够——模型不知道"谁在画面左"。每次重绘都会重新解算相对关系，
于是跨镜左右跳变。本工具把它**翻译成绝对画面坐标**：

    blocking = "LUCHEN frame LEFT foreground; SUWAN frame RIGHT midground"

翻译结果落到 CSV 的 `blocking` 列，供出图端（唯一能把站位钉成像素的环节）消费。

用法
----
  # 1. 只看翻译结果，不写文件（干跑）
  python blocking_from_storyboard.py \
      --storyboard "分镜/分镜.md" --csv "shotlist.csv"

  # 2. 确认后写回 CSV（只改 blocking 一列，其余列逐字保留）
  python blocking_from_storyboard.py \
      --storyboard "分镜/分镜.md" --csv "shotlist.csv" --write

  # 3. 指定某镜的左右（人工裁决轴线时用）
  python blocking_from_storyboard.py --storyboard ... --csv ... \
      --override S003:"LUCHEN frame RIGHT foreground; SUWAN frame LEFT midground"

翻译规则（保守优先，宁可标 UNRESOLVED 也不瞎猜）
----------------------------------------------
  · 「并肩/并排/同行」→ 两人都写 CENTER 深度，或一人 CENTER 一人 CENTER
    （并肩本来就不分左右，硬分反而制造假约束）→ 标记 NEEDS_REVIEW
  · 「相对/对峙/面对面」→ 按出场顺序分配 LEFT / RIGHT（首次出现者左）
    这是**约定**而非事实，因此一律标记 NEEDS_REVIEW，交人工裁决
  · 「背对镜头」→ 不影响左右，只影响朝向（写入 depth 不变）
  · 「无第二人 / 独自」→ 单人镜，留空即可（一个人没有"谁左谁右"的问题）
  · 任何无法从文本推出的左右 → UNRESOLVED，**不写进 CSV**，留空由人工填

v2 扩展（2026-11-30 第二轮，治「多→单切换时位置与方向也变」）
------------------------------------------------------------
新增两个维度的抽取，且**单人镜不再留空**：

  1. **朝向 facing**（从「对位」抽）：
       「背对镜头」/「走向远山」 → facing AWAY
       「正面」/「正面对峙」/「面对面」 → facing CAMERA
       「侧」/「侧面」 → 由左右分配推 facing（面朝对方）
       「并排同向」 → 两人同向，按镜次描述给 LEFT/RIGHT/CAMERA/AWAY
  2. **场景地标 anchor**（从「出场设定」抽）：
       「坐于舟首」→ BOAT_BOW、「坐于舟尾」→ BOAT_STERN
       「隔一张矮几」→ LOW_TABLE
       「独立于竹林空地」→ BAMBOO_CLEARING
       「崖顶石台」→ STONE_TERRACE
     地标是**人物相对场景的位置**的唯一载体；缺了它，切到单人物镜时
     人物会被挪到场景别处。

  3. **单人镜继承**：单人物镜不再是"留空即可"——
     它必须承接同组前一镜的 facing 与 anchor。
     本工具按 continuity_group 逐镜处理：若本镜只有一人且该人在组内
     前一镜出现过 → 直接继承前一镜该角色的 facing/anchor，
     画面坐标按单人物镜常规置 CENTER（单人居中是对的），
     状态标 INHERITED（自动继承，仍建议人工确认）。
     若前镜里找不到该角色 → 标 UNRESOLVED，留空由人工填。

设计原则：**工具不做艺术判断**。左右分配是创作决策（受 180° 轴线约束），
工具只负责把抽象描述**结构化**并把待裁决项显式暴露出来，绝不静默猜测。
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blocking import (  # noqa: E402
    BLOCKING_ITEM_RE,
    blocking_syntax_errors,
    canonical_key,
    parse_blocking,
    subject_definitions_map,
    subject_is_character,
)

# 出场设定里「角色，X 岁，……」的解析：取第一个逗号前的短语作为角色名
_ROLE_LINE_RE = re.compile(r"^\s*[-*]\s*出场设定[：:]\s*(.+)$")
_PAIR_LINE_RE = re.compile(r"^\s*[-*]\s*对位[：:]\s*(.+)$")
# v2：「场景」行 —— 地标信息常在这里（"崖顶石台延伸的青石地面，两块断石位置固定"）
_SCENE_LINE_RE = re.compile(r"^\s*[-*]\s*场景[：:]\s*(.+)$")
# v2：「镜型」行 —— 显式的 SOLO / DUO，比文本推断可靠得多
_SHOTTYPE_LINE_RE = re.compile(r"^\s*[-*]\s*镜型[：:]\s*(\w+)")
# 镜次标题实测格式：`## SHOT-S001 竹林独行` / `## 镜 3 ...` / `### S004 ...`
# 镜号可能带 SHOT- 前缀，也可能就是 S001 / 004 / 001
_SHOT_HEAD_RE = re.compile(
    r"^#{1,6}\s*(?:SHOT[-\s]*)?(?:镜\s*)?(?P<id>[A-Za-z]*\d+[A-Za-z0-9\-]*)",
    re.IGNORECASE,
)
_NAME_SPLIT_RE = re.compile(r"[，,、；;\s]+")

# 双人关键词 → 需要分配左右
_PAIR_KEYWORDS = ("相对", "对峙", "面对面", "隔", "二人", "两人", "同框")
# 并肩关键词 → 不该硬分左右
_TOGETHER_KEYWORDS = ("并肩", "并排", "同行", "并肩同向")
# 独自关键词 → 单人镜
_SOLO_KEYWORDS = ("无第二人", "独自", "单人", "无人")

# 角色名 → 需要忽略的通用词
_ROLE_STOPWORDS = ("人", "客", "师", "双方", "各", "两人", "二人")

# ---------------------------------------------------------------- v2：朝向

# 「对位」里的朝向线索 → facing 值
# 判定顺序即优先级：越具体的越靠前。
_FACING_HINTS: tuple[tuple[str, str], ...] = (
    ("背对镜头", "AWAY"),
    ("背对", "AWAY"),
    ("走向远山", "AWAY"),
    ("走向", "AWAY"),          # 走向纵深 = 背对镜头
    ("背身", "AWAY"),
    ("正面", "CAMERA"),
    ("正对", "CAMERA"),
    ("面向镜头", "CAMERA"),
    ("对镜头", "CAMERA"),
    ("侧面", "SIDE"),
    ("侧对", "SIDE"),
    ("侧身", "SIDE"),
)

# 「对位」里的同向线索（并肩同向等）
_TOGETHER_FACING_HINTS = ("同向", "并行", "一道")


def detect_facing(text: str, is_together: bool = False) -> str:
    """从「对位」文本抽朝向。返回 CAMERA / AWAY / LEFT / RIGHT / SIDE / ""。

    LEFT/RIGHT 表示"面朝画面左/右"，只有当文本明确给出方向时才返回；
    SIDE 表示"侧对"（朝向由左右分配推出）。
    抽不出时返回空串——**不猜**。

    v2：把「场景」行也纳入判定——「场景：夜竹林…」本身不含朝向，
    但「走向远山」这类常出现在场景/终点描述里。
    """
    if not text:
        return ""
    # 明确的方向词优先（"面朝左" "看向右侧"）
    for kw, val in (("面朝左", "LEFT"), ("朝左", "LEFT"), ("面向左", "LEFT"),
                    ("面朝右", "RIGHT"), ("朝右", "RIGHT"), ("面向右", "RIGHT")):
        if kw in text:
            return val
    for kw, val in _FACING_HINTS:
        if kw in text:
            return val
    return ""


# ---------------------------------------------------------------- v2：场景地标

# 中文地标 → 英文 anchor token
# anchor 只用字母/数字/下划线（blocking 的校验规则），中文地标在此映射。
_ANCHOR_WORDS: tuple[tuple[str, str], ...] = (
    ("舟首", "BOAT_BOW"),
    ("船头", "BOAT_BOW"),
    ("舟尾", "BOAT_STERN"),
    ("船尾", "BOAT_STERN"),
    ("矮几", "LOW_TABLE"),
    ("小几", "LOW_TABLE"),
    ("茶几", "LOW_TABLE"),
    ("石台", "STONE_TERRACE"),
    ("石阶", "STONE_STEPS"),
    ("断石", "BROKEN_ROCK"),
    ("竹林空地", "BAMBOO_CLEARING"),
    ("竹林", "BAMBOO_GROVE"),
    ("崖顶", "CLIFF_TOP"),
    ("崖边", "CLIFF_EDGE"),
    ("空地", "CLEARING"),
    ("青石地面", "BLUE_STONE_FLOOR"),
    ("地面", "GROUND"),
    ("走廊", "CORRIDOR"),
    ("走廊", "CORRIDOR"),
    ("亭", "PAVILION"),
    ("门", "DOOR"),
    ("窗", "WINDOW"),
    ("桥", "BRIDGE"),
    ("船", "BOAT"),
    ("舟", "BOAT"),
    # 注意：上表按**长词优先**排列，detect_anchor 顺序扫描，
    # 保证「竹林空地」先于「竹林」命中，「舟首」先于「舟」。
)


def detect_anchor(text: str) -> str:
    """从「出场设定」或「对位」抽场景地标 → 英文 anchor token。抽不出返回 ""。

    v3 修正：token **只表示场景里真实存在的固定物**，绝不掺入画面方位。
    旧实现为了区分同处一地的两人，会给第二人加 `_RIGHT` 后缀
    （STONE_TERRACE_RIGHT）——那等于把「画面坐标」写进「场景坐标」字段：
      · 出图 prompt 会变成 "positioned beside the stone terrace right"，
        场景里根本没有这个东西，模型只能瞎猜 → 人物相对场景的位置漂移；
      · 换个机位（正面↔侧面）画面左右本就该互换，于是 anchor 跟着假跳变，
        门禁误报、切镜时人物也会真的挪位置。
    画面左右由 blocking 的 frame 维度单独表达，anchor 只管「贴在场景哪个固定物旁」。
    """
    if not text:
        return ""
    for kw, token in _ANCHOR_WORDS:
        if kw in text:
            return token
    return ""


# ---------------------------------------------------------------- v3：机位角度

#: 分镜「对位」行里的机位角度 → 标准角度 token。
#: 电影上「正面/侧面/背面」决定了人物的**画面左右**与**朝向**该如何表达：
#: 同一场景里从正面机位换到侧面机位，人物相对场景没动，
#: 但画面左右必然互换、朝向表达也必然改写——这是**合法**的机位变化，
#: 不是人物跳位。契约里带上这一维，门禁才能区分「越轴」与「换机位」。
# 注意：**不能用单字「侧」**——分镜里「机位守 180° 轴线同侧」这句
# 几乎每镜都有，单字规则会把「正面双人中景」误判成 PROFILE。
# 只认「侧面」「侧拍」这类成词。
_CAMERA_ANGLES: tuple[tuple[str, str], ...] = (
    ("背面", "BACK"),
    ("背影", "BACK"),
    ("背对", "BACK"),
    ("侧面", "PROFILE"),
    ("侧拍", "PROFILE"),
    ("正侧", "PROFILE"),
    ("正面", "FRONT"),
    ("正对", "FRONT"),
    ("过肩", "OTS"),
    ("俯拍", "HIGH"),
    ("仰拍", "LOW"),
)


def detect_camera_angle(text: str) -> str:
    """从「对位」行抽机位角度 → FRONT / PROFILE / BACK / OTS / HIGH / LOW。

    分镜实测写法：
        「两人隔三步正面对峙，机位守 180° 轴线同侧，固定正面双人中景」→ FRONT
        「攻守两相位在一镜内交替，机位守 180° 轴线同侧，固定侧面双人中景」→ PROFILE
        「两人并肩同向，机位守 180° 轴线同侧，固定背面双人中景」→ BACK
    抽不到返回 ""。
    """
    if not text:
        return ""
    for kw, token in _CAMERA_ANGLES:
        if kw in text:
            return token
    return ""


def _is_pair(text: str) -> bool:
    return any(k in text for k in _PAIR_KEYWORDS)


def _is_together(text: str) -> bool:
    return any(k in text for k in _TOGETHER_KEYWORDS)


def _is_solo(text: str) -> bool:
    return any(k in text for k in _SOLO_KEYWORDS)


def normalize_shot_id(raw: str) -> str:
    """镜号归一化：SHOT-S001 / S001 / shot_s001 / 001 → S001。

    分镜.md 常用 `## SHOT-S001`，CSV 用 `S001`，两侧必须能对上。
    """
    s = (raw or "").strip().upper()
    s = re.sub(r"^SHOT[\s\-_]*", "", s)
    s = re.sub(r"^镜[\s\-_]*", "", s)
    s = s.replace("_", "-").strip("- ")
    if not s:
        return ""
    # 纯数字 → 补 S 前缀并补零到 3 位
    if s.isdigit():
        return f"S{int(s):03d}"
    # 字母+数字混合：数字部分补零
    m = re.match(r"^([A-Za-z]+)[\-]?(\d+)(.*)$", s)
    if m:
        return f"{m.group(1)}{int(m.group(2)):03d}{m.group(3)}"
    return s


def parse_storyboard(path: Path) -> dict[str, dict]:
    """解析分镜.md，抽取每镜的「出场设定」与「对位」。

    返回 {shot_id: {"roles": [...], "blocking_text": "...", "shot_head": "..."}}
    镜号已归一化，可直接与 CSV 的 shot_id 对齐。
    """
    if not path.is_file():
        print(f"[ERROR] 分镜文件不存在：{path}", file=sys.stderr)
        raise SystemExit(2)

    shots: dict[str, dict] = {}
    cur_id: str | None = None
    cur: dict | None = None

    def flush() -> None:
        if cur_id and cur is not None:
            shots[cur_id] = cur

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if stripped.startswith("#"):
            m = _SHOT_HEAD_RE.match(stripped)
            if m:
                flush()
                cur_id = normalize_shot_id(m.group("id"))
                cur = {"roles": [], "blocking_text": "", "shot_head": stripped,
                       "role_text": "", "scene_text": "", "shot_type": "",
                       "camera_angle": ""}
                continue
            # 其它标题（如 # 项目名）不打断当前镜次
            continue
        if cur is None:
            continue
        m = _PAIR_LINE_RE.match(line)
        if m:
            cur["blocking_text"] = m.group(1).strip()
            if not cur.get("camera_angle"):
                cur["camera_angle"] = detect_camera_angle(cur["blocking_text"])
            continue
        m = _SCENE_LINE_RE.match(line)
        if m:
            cur["scene_text"] = m.group(1).strip()
            continue
        m = _SHOTTYPE_LINE_RE.match(line)
        if m:
            cur["shot_type"] = m.group(1).strip().upper()
            continue
        m = _ROLE_LINE_RE.match(line)
        if m:
            # 出场设定实测格式：「无名客，30 岁，月白长衫、青布鞋；独立于竹林空地，右手执酒壶」
            # 「白衣琴师，28 岁，素白长袍、黑布鞋，坐于舟首抚琴；青衫客，31 岁，青灰长衫、布履，坐于舟尾按箫」
            # → 角色名 = 每段「，X 岁」之前的那个短语。
            # 注意：分号分段后再取，不能按逗号切，否则会切出「28」「30」这种数字。
            # v2：整行原文另存一份，供地标抽取（"坐于舟首"要靠它）
            cur["role_text"] = m.group(1).strip()
            for seg in re.split(r"[；;]", m.group(1)):
                seg = seg.strip()
                if not seg:
                    continue
                head = re.split(r"[，,]\s*\d+\s*岁", seg)[0].strip()
                head = head.strip("，,。.、 ")
                # 去掉尾部的动词性描述（如「坐于舟首抚琴」）
                if not head or re.fullmatch(r"[\d\s]+", head):
                    continue
                if len(head) > 12:
                    continue
                if head in _ROLE_STOPWORDS:
                    continue
                if not re.search(r"[A-Za-z\u4e00-\u9fff]", head):
                    continue
                if head not in cur["roles"]:
                    cur["roles"].append(head)

    flush()
    return shots


def _subject_name_map_row(row: dict) -> dict[int, str]:
    """**按当前这一行**建 <Subject N> → 角色名 映射（只含**人物** Subject）。

    为什么不用全表聚合：同一角色在不同镜里可能是不同的 Subject 编号
    （S002 的 <Subject 1> 是琴师，S003 的 <Subject 1> 却是红衣客）。
    全表聚合会把两个编号混成一张表，映射直接错位。

    场景类 Subject（grove / lake / boat / cliff…）不是人物，排除。
    """
    out: dict[int, str] = {}
    scene_words = ("grove", "lake", "boat", "cliff", "terrace", "corridor",
                   "path", "room", "hall", "night", "scene", "forest", "stone")
    for idx_s, name in subject_definitions_map(row).items():
        idx = int(idx_s)
        name = name.strip()
        low = name.lower()
        if any(w in low for w in scene_words):
            continue
        if re.search(r"[A-Za-z\u4e00-\u9fff]", name):
            out[idx] = name
    return out


def _person_subject_order(row: dict) -> list[int]:
    """本镜**人物** Subject 的编号顺序（场景/道具板剔除）。

    这是最可靠的桥：分镜「出场设定」按出场顺序列角色，
    CSV 的 <Subject 1/2/...> 也按同一顺序列人物，
    两者**按序对齐**即可，无需名字字面匹配
    （分镜是中文「青衫客」，CSV 是英文 "the swordsman in grey-blue"，字面对不上）。
    """
    order: list[int] = []
    for idx_s, desc in subject_definitions_map(row).items():
        if subject_is_character(desc):
            order.append(int(idx_s))
    return order


#: 分镜中文角色名 ↔ CSV 英文描述 的语义对应（人工确认过的常用角色）
#:
#: 为什么需要它：分镜.md 用中文名（白衣琴师/青衫客），
#: CSV 的 subject_definitions 用英文（the qin player / the xiao player），
#: **字面完全不同** → 靠字符串匹配永远对不上。
#: 这张表是**人工确认**的角色对应关系（不是模型猜的），是两条数据源之间
#: 唯一的桥。遇到新角色时，往里加一条即可。
_CN_EN_ALIASES: tuple[tuple[str, str], ...] = (
    ("白衣琴师", "qin player"),
    ("琴师", "qin player"),
    ("青衫客", "xiao player"),
    ("红衣客", "crimson"),
    ("无名客", "swordsman"),
    ("独孤", "swordsman"),
    ("碧血", "swordsman"),
    ("林晚", "Lin Wan"),
    ("沈屿", "Shen Yu"),
)


def _match_subject_by_alias(cn_name: str, subj_map: dict[int, str]) -> int | None:
    """按别名表把分镜中文角色名映射到 CSV 的 <Subject N>。

    匹配时只看 Subject 描述的**开头名词短语**（"the swordsman in crimson" 的
    主体是 "swordsman"，"crimson" 只是修饰）——否则会张冠李戴：
    红衣客其实是「青衫客/红衣客」之外的第三种角色，CSV 里描述为
    "the swordsman in crimson"，若只按 "swordsman" 匹配会撞上无名客。
    """
    for cn, en in _CN_EN_ALIASES:
        if cn not in cn_name and cn_name not in cn:
            continue
        # 精确词匹配优先
        for idx, name in subj_map.items():
            if re.search(rf"\b{re.escape(en.lower())}\b", name.lower()):
                return idx
        # 退一步：包含即算（处理 "the swordsman in crimson" 这类）
        for idx, name in subj_map.items():
            if en.lower() in name.lower():
                return idx
    return None


def _role_anchors(shot: dict, inherit_from: dict | None = None,
                  row: dict | None = None) -> dict[str, str]:
    """逐个角色抽场景地标。

    「出场设定」实测格式：
        「白衣琴师，28 岁，素白长袍、黑布鞋，坐于舟首抚琴；青衫客，31 岁，青灰长衫、布履，坐于舟尾按箫。」
    按分号分段后，每段里找地标词 → 该角色的 anchor。
    找不到则回落到「对位」/「场景」行的公共地标（如「隔一张矮几相对」两人都靠矮几）。
    """
    out: dict[str, str] = {}
    roles = shot.get("roles") or []
    raw = shot.get("role_text") or ""
    scene = shot.get("scene_text") or ""
    pair = shot.get("blocking_text") or ""
    segs = [s for s in re.split(r"[；;]", raw) if s.strip()]
    for i, role in enumerate(roles):
        seg = segs[i] if i < len(segs) else ""
        token = (detect_anchor(seg)
                 or detect_anchor(pair)
                 or detect_anchor(scene))
        if token:
            out[role] = token
    # v3：两人落到同一个固定物 → 场景里有成对的同类固定物时，各分一个。
    # 不能编画面左右后缀（那会把画面坐标写进场景坐标字段）。
    #
    # **但必须按角色身份稳定分配**：谁靠 A 块、谁靠 B 块，要跨镜保持一致。
    # 若按本镜出场顺序分，分镜换个出场书写顺序就串位：
    #     S003 出场 红衣客→青衫客  → 红衣客=A块
    #     S004 出场 青衫客→红衣客  → 红衣客=B块
    # → 人物相对场景的位置在切镜时真的挪了 → 门禁报「地标跳变」，属实。
    # 修法：优先沿用 inherit_from 里该角色**上一镜已定的 anchor**；
    # 没有历史（本场景首镜）才按出场顺序分，且一经确定即固定。
    if len(roles) >= 2:
        vals = [out.get(r, "") for r in roles]
        if vals[0] and vals[0] == vals[1]:
            pair_tokens = _paired_scene_tokens(scene) or _paired_scene_tokens(pair)
            if len(pair_tokens) >= 2:
                taken = {out.get(r, "") for r in roles}
                assigned: dict[str, str] = {}
                used: set[str] = set()
                # 第一轮：沿用上一镜已定的（身份键索引）
                for r in roles:
                    prev = _prev_anchor_for(r, inherit_from, row, roles)
                    if prev in pair_tokens and prev not in used:
                        assigned[r] = prev
                        used.add(prev)
                # 第二轮：没历史（或历史冲突）的，按出场顺序取剩余的
                for i, r in enumerate(roles):
                    if r in assigned:
                        continue
                    for t in pair_tokens:
                        if t not in used:
                            assigned[r] = t
                            used.add(t)
                            break
                if len(assigned) == len(roles):
                    out.update(assigned)
    return out


def _csv_subject_name(row: dict, pos: int) -> str:
    """本镜第 pos 个出场序号对应的 CSV Subject 标签。

    分镜按出场顺序列角色，CSV 的 <Subject N> 也按同一顺序列人物，
    故按**顺序对齐**取编号（名字字面永远对不上）。
    """
    order = _person_subject_order(row)
    if 0 <= pos < len(order):
        return f"<Subject {order[pos]}>"
    return ""


def _prev_anchor_for(role: str, inherit_from: dict | None, row: dict | None,
                      roles: list[str]) -> str:
    """查某角色在**上一镜**已定的 anchor（按身份键，不按出场序号）。

    分镜用中文角色名，CSV 用 <Subject N>，两边靠**出场顺序**对齐，
    故先按顺序找到该角色在本镜的 Subject，再按身份键查继承态。
    """
    if not inherit_from or row is None:
        return ""
    try:
        pos = roles.index(role)
    except ValueError:
        return ""
    name = _csv_subject_name(row, pos)
    if not name:
        return ""
    prev = inherit_from.get(canonical_key(row, name)) or inherit_from.get(name)
    return prev.anchor if prev is not None else ""


#: 分镜里「成对固定物」的写法 → 英文 token 对。
#: 「两块断石位置固定」→ BROKEN_ROCK_A / BROKEN_ROCK_B
_PAIRED_SCENE_OBJECTS: tuple[tuple[str, str], ...] = (
    ("断石", "BROKEN_ROCK"),
    ("歪脖松", "CROOKED_PINE"),
    ("粗竹", "THICK_BAMBOO"),
    ("芦苇", "REEDS"),
    ("松", "PINE"),
    ("石", "ROCK"),
)


def _paired_scene_tokens(text: str) -> list[str]:
    """从场景行抽「成对固定物」→ 两个 token 列表。

    只在场景行明确出现「两/一对 + 固定物」时才给，抽不到返回 []。
    这样 anchor 始终落在场景里**真实存在**的两件东西上，而不是编出来的方位。
    """
    if not text:
        return []
    for kw, base in _PAIRED_SCENE_OBJECTS:
        if kw in text and re.search(r"(两|一对|双)\s*(?:株|块|棵|丛|片)?\s*" + re.escape(kw), text):
            return [f"{base}_A", f"{base}_B"]
    return []


def _update_inherit(inherit_state: dict[str, dict], group: str,
                    row: dict, blocking_text: str) -> None:
    """把本镜的站位契约记进"组内上一镜状态"，供后续单人物镜继承。

    v2 修正（2026-11-30 第三轮排查）：**继承键必须是跨镜稳定的身份键**。

      旧实现直接用契约里的角色名原文当键（多为 `<Subject N>`）。
      但 Subject 编号是**本镜的槽位**，切到某人单独特写时编号会重排：

          S003: <Subject 1>=红衣客(crimson)  <Subject 2>=青衫客(grey-blue)
          S004: <Subject 1>=青衫客(grey-blue)   ← 单人镜，槽位被青衫客占了

      旧键查 `<Subject 1>` → 拿到的是**红衣客**的 facing/anchor，
      青衫客继承到别人的朝向与地标 → 切过去人物就"转向了/挪位置了"。
      这正是「多→单切换时人物相对场景的位置、方向也会变」的直接来源。

      新实现：键用 blocking.canonical_key 算出的**身份键**
      （"C:<角色主语>"），跨镜同名即同键 → 编号重排也不影响继承。
      同时保留原名作为副键，兼容手写契约（名字在两镜里写法一致）。
    """
    if not group:
        return
    items = parse_blocking(blocking_text or "")
    if not items:
        return
    # v3：继承态按「组 + 场景」分桶（bucket 由调用方拼好）。
    # 换了场景（场景板不同），人物的朝向与地标本就该重设——
    # 否则 S001（竹林）的朝向会"继承"到 S002（湖心），
    # 人物跨场景却还朝着上镜的方向。
    state = inherit_state.setdefault(group, {})
    for b in items:
        state[canonical_key(row, b.name)] = b
        # 副键：原名（手写契约时两镜写法一致，直接命中）
        state.setdefault(b.name, b)


def _scene_bucket(row: dict | None) -> str:
    """场景板标识——用于给继承态分桶。取不到时退回空串（= 不分桶）。"""
    if not row:
        return ""
    return (row.get("ref_scene_plate") or "").strip()


def _prev_angle(inherit_from: dict | None, row: dict | None,
                names: list[str]) -> str:
    """查上一镜的机位角度（取本镜首个能查到的角色的 angle）。"""
    if not inherit_from or row is None:
        return ""
    for name in names:
        prev = inherit_from.get(canonical_key(row, name)) or inherit_from.get(name)
        if prev is not None and prev.angle:
            return prev.angle
    return ""


def _prev_depth_map(inherit_from: dict | None, row: dict | None,
                    names: list[str]) -> dict[int, str]:
    """查「本镜这两个角色上一镜各在哪个景深」（按身份键）。"""
    out: dict[int, str] = {}
    if not inherit_from or row is None:
        return out
    for i, name in enumerate(names):
        prev = inherit_from.get(canonical_key(row, name)) or inherit_from.get(name)
        if prev is not None and prev.depth in ("foreground", "midground", "background"):
            out[i] = prev.depth
    return out


def _prev_horiz_map(inherit_from: dict | None, row: dict | None,
                     names: list[str]) -> dict[int, str]:
    """从继承态里查「本镜这两个角色**上一镜各在画面哪边**」。

    返回 {出场序号: "LEFT"/"RIGHT"}。查不到就不给（调用方回落到约定值）。

    继承态的键是跨镜稳定的身份键（canonical_key），所以即使
    `<Subject N>` 编号在两镜之间重排，也能对上同一个人。
    """
    out: dict[int, str] = {}
    if not inherit_from or row is None:
        return out
    for i, name in enumerate(names):
        prev = inherit_from.get(canonical_key(row, name))
        if prev is None:
            prev = inherit_from.get(name)
        if prev is not None and prev.horiz in ("LEFT", "RIGHT"):
            out[i] = prev.horiz
    return out


def _compose_item(name: str, horiz: str, depth: str,
                  facing: str = "", anchor: str = "",
                  angle: str = "") -> str:
    """拼一条契约项（v3 格式，含机位角度）。"""
    seg = f"{name} frame {horiz} {depth}"
    if facing:
        seg += f" facing {facing}"
    if anchor:
        seg += f" anchor {anchor}"
    if angle:
        seg += f" angle {angle}"
    return seg


def suggest_blocking(shot: dict, shot_id: str,
                     subj_map: dict[int, str] | None = None,
                     inherit_from: dict | None = None,
                     person_order: list[int] | None = None,
                     row: dict | None = None) -> tuple[str, str]:
    """给一镜建议站位契约。返回 (blocking 文本, 状态)。

    状态：OK / NEEDS_REVIEW / SOLO / UNRESOLVED / INHERITED

    v2 变化：
      · 单人镜不再是"留空即可"——必须给 facing + anchor
      · inherit_from：同组前一镜的契约（dict: 身份键 → Blocking），
        用于单人物镜继承朝向与地标
      · subj_map 传入的是**当前镜**的 <Subject N> 映射（不是全表聚合）
      · person_order：本镜人物 Subject 的编号顺序，用于**顺序对齐**角色
      · row：当前镜的 CSV 行——用于按**身份键**（而非 Subject 槽位）
        查继承，避免编号重排时继承到别人的朝向/地标
    """
    roles = shot.get("roles") or []
    text = shot.get("blocking_text") or ""
    subj_map = subj_map or {}
    person_order = person_order or []

    # 角色名换成 CSV 侧认得的标识。优先级：
    #   1. **顺序对齐**（最可靠）：分镜出场顺序 == CSV Subject 顺序
    #   2. 字面包含（同一写法时直接命中）
    #   3. 别名表（人工确认的中英对应）
    #   4. 兜底：中文名原样（门禁会提示人工核对）
    #
    # pos 是 **0-based** 的出场序号，与 person_order 对齐。
    def csv_name(pos: int, cn: str) -> str:
        if pos < len(person_order):
            return f"<Subject {person_order[pos]}>"
        for idx, name in subj_map.items():
            if name and (name in cn or cn in name):
                return f"<Subject {idx}>"
        hit = _match_subject_by_alias(cn, subj_map)
        if hit:
            return f"<Subject {hit}>"
        return cn

    anchors = _role_anchors(shot, inherit_from, row)
    # v3：机位角度（正面/侧面/背面…）——决定画面左右与朝向该怎么表达，
    # 也是门禁区分「换机位」与「人物乱动」的依据。
    cam_angle = shot.get("camera_angle") or ""
    # v2：朝向线索可能出现在「对位」「出场设定」「场景」任一行——
    # 实测 S005 的「背对镜头」写在「出场设定」里，而不是「对位」。
    facing = detect_facing(text, _is_together(text))
    if not facing:
        facing = detect_facing(shot.get("role_text") or "")
    if not facing:
        facing = detect_facing(shot.get("scene_text") or "")
    # v2：镜型字段是显式声明，比文本推断可靠
    shot_type = (shot.get("shot_type") or "").upper()
    is_solo = shot_type == "SOLO" or (not shot_type and _is_solo(text))
    is_duo = shot_type == "DUO" or (not shot_type and _is_pair(text))

    # v2：分镜角色数与 CSV 人物 Subject 数不符 → 数据不一致，
    # 不能靠猜补齐。显式标 UNRESOLVED，让人工裁决。
    if person_order and len(roles) > len(person_order):
        return "", "UNRESOLVED"

    # ---- 单人物镜（v2：不再留空）----
    if len(roles) == 1 and (is_solo or not is_duo):
        name = csv_name(0, roles[0])
        # 继承同组前一镜该角色的 facing / anchor
        inh_facing = ""
        inh_anchor = anchors.get(roles[0], "")
        if inherit_from:
            # v2 修正：按**身份键**查，而不是按 `<Subject N>` 槽位查。
            # 槽位会随镜重排（切到某人单独特写时最常见），按槽位查会
            # 把**别人**的朝向/地标继承给当前角色 → 人物方向与位置突变。
            prev = None
            if row is not None:
                prev = inherit_from.get(canonical_key(row, name))
            if prev is None:
                prev = inherit_from.get(name) or inherit_from.get(roles[0])
            if prev is not None:
                inh_facing = prev.facing or inh_facing
                inh_anchor = prev.anchor or inh_anchor
        if not inh_facing:
            inh_facing = facing
        if not inh_facing:
            # 连朝向都抽不到 → 无法自动补，留空由人工填（标 UNRESOLVED）。
            # 但**地标**有的话仍写出来：位置比方向更容易从文本推出，
            # 写全比写空好，人工只需补 facing 一个字段。
            if inh_anchor:
                return _compose_item(name, "CENTER", "foreground", "", inh_anchor), "NEEDS_REVIEW"
            return "", "UNRESOLVED"
        if not inh_anchor:
            # 既没继承到也没抽到 → 无法自动补，留空由人工填（标 UNRESOLVED）
            return "", "UNRESOLVED"
        # 单人物镜画面坐标置 CENTER（单人居中是常规且正确的）
        item = _compose_item(name, "CENTER", "foreground", inh_facing, inh_anchor,
                             cam_angle)
        return item, "INHERITED"

    if not roles:
        return "", "SOLO"

    if _is_together(text) or not is_duo:
        # 并肩：不分左右。给两人同 depth 的写法，但标记待审。
        names = [csv_name(i, n) for i, n in enumerate(roles[:2])]
        # 并肩同向 → 两人都朝同一方向
        tf = facing if facing in ("CAMERA", "AWAY", "LEFT", "RIGHT") else ""
        parts = []
        for i, n in enumerate(names):
            a = anchors.get(roles[i], "") or detect_anchor(text)
            parts.append(_compose_item(n, "CENTER", "midground", tf, a, cam_angle))
        return "; ".join(parts), "NEEDS_REVIEW"

    if is_duo and len(roles) >= 2:
        names = [csv_name(i, n) for i, n in enumerate(roles[:2])]
        # 面朝对方：左侧的人面朝 RIGHT，右侧的人面朝 LEFT
        pair_facing = facing
        if not pair_facing:
            pair_facing = "SIDE"
        f_left = {"SIDE": "RIGHT"}.get(pair_facing, pair_facing)
        f_right = {"SIDE": "LEFT"}.get(pair_facing, pair_facing)

        # v3 修正：**画面左右是「机位」的函数，不是「出场顺序」的函数**。
        #
        # 旧实现恒按「首次出场者左、后者右」分配。分镜作者换个出场书写
        # 顺序（很常见：S004 把进攻方写在前面），同一个人跨镜就换了边：
        #     S003 出场顺序 红衣客→青衫客  → 红衣客 LEFT
        #     S004 出场顺序 青衫客→红衣客  → 红衣客 RIGHT
        # → 切过去人物左右互换，正是「人物相对场景的位置会变」。
        #
        # v3 按**电影几何**处理，分两种情况：
        #
        #  1. **机位角度不变**（同角度换镜）→ 人物在场景里没动，
        #     画面左右与景深**必须延续**。左右由上一镜沿用，
        #     景深也由上一镜沿用。
        #
        #  2. **机位角度变了**（正面 ↔ 侧面 ↔ 背面）→ 观众视角转了 90°，
        #     画面左右是**几何必然互换**，不是延续也不是跳位：
        #     正面机位时在左的人，转到侧面机位后必然出现在右。
        #     此时景深是**新机位下重建的前后关系**（攻方在前），
        #     按本镜出场顺序重排即可（分镜把攻方写在前面）。
        #
        # 两种情况下，**场景地标（anchor）都不变**——换机位不改变人物
        # 在场景里的位置，那是人物自己走了。
        prev_h = _prev_horiz_map(inherit_from, row, names)
        prev_angle = _prev_angle(inherit_from, row, names)
        if cam_angle and prev_angle and cam_angle != prev_angle:
            # 换机位 → 左右几何必然互换（两人都换，不能一人换一人不换）
            sides = ["RIGHT" if s == "LEFT" else "LEFT" for s in
                     (prev_h.get(i) or ("LEFT" if i == 0 else "RIGHT")
                      for i in range(len(names)))]
        else:
            sides = [prev_h.get(i) or ("LEFT" if i == 0 else "RIGHT")
                     for i in range(len(names))]
        # 两人不能同边（前镜已确立的一左一右若被改坏，以首次出场顺序为准）
        if sides[0] == sides[1]:
            sides = ["LEFT", "RIGHT"]
        # 公共地标兜底：两人都在同一场景物件附近（如都在石台上对峙）时，
        # 用场景级地标。
        #
        # v3：**绝不**给第二人编画面左右后缀（STONE_TERRACE_RIGHT）——
        # 那是把画面坐标写进场景坐标字段：出图会变成 "beside the stone
        # terrace right"（场景里没这东西），且换机位时 anchor 跟着假跳变。
        # 两人若必须区分，_role_anchors 已按场景里成对的真实固定物分好
        # （如两块断石 → BROKEN_ROCK_A / BROKEN_ROCK_B）；
        # 这里若两人 anchor 仍相同，就让它们相同——**画面左右由 frame
        # 维度单独表达**，这才是两个正交坐标。
        scene_anchor = detect_anchor(shot.get("scene_text") or "")
        parts = []
        for i, n in enumerate(names):
            a = anchors.get(roles[i], "") or detect_anchor(text) or scene_anchor
            # 景深：同机位时延续（人物没动，前后关系没变）；
            # 换机位时按本镜出场顺序重排（新机位下前后关系重建，
            # 分镜通常把攻方写在前面 → 攻方在前景）。
            if cam_angle and prev_angle and cam_angle != prev_angle:
                depths = ["foreground" if i == 0 else "midground"
                          for i in range(len(names))]
            else:
                prev_depth = _prev_depth_map(inherit_from, row, names)
                depths = [prev_depth.get(i)
                          or ("foreground" if i == 0 else "midground")
                          for i in range(len(names))]
            parts.append(_compose_item(names[0] if i == 0 else names[1],
                                       sides[i],
                                       depths[i],
                                       f_left if i == 0 else f_right, a,
                                       cam_angle))
        return "; ".join(parts), "NEEDS_REVIEW"

    return "", "UNRESOLVED"


def main() -> int:
    ap = argparse.ArgumentParser(
        description="把分镜.md 的「对位」翻译成画面坐标站位契约（写回 CSV 的 blocking 列）"
    )
    ap.add_argument("--storyboard", required=True, help="分镜.md 路径")
    ap.add_argument("--csv", required=True, help="shotlist.csv 路径")
    ap.add_argument("--write", action="store_true", help="写回 CSV（默认只打印建议）")
    ap.add_argument("--override", action="append", default=[],
                    help='人工裁决：\'S003:"LUCHEN frame RIGHT foreground; SUWAN frame LEFT midground"\'')
    ap.add_argument("--only", default="", help="只处理指定镜号（逗号分隔）")
    args = ap.parse_args()

    csv_path = Path(args.csv)
    sb_path = Path(args.storyboard)

    overrides: dict[str, str] = {}
    for item in args.override:
        if ":" not in item:
            print(f"[ERROR] --override 格式应为 S003:\"...\"，实为 {item!r}", file=sys.stderr)
            return 2
        sid, _, val = item.partition(":")
        overrides[sid.strip()] = val.strip().strip('"').strip("'")

    shots = parse_storyboard(sb_path)

    if not csv_path.is_file():
        print(f"[ERROR] 分镜表不存在：{csv_path}", file=sys.stderr)
        return 2
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = [dict(r) for r in reader]

    if "blocking" not in fieldnames:
        # 在 detailed_description 之后插入，保持可读性
        pos = (fieldnames.index("detailed_description") + 1
               if "detailed_description" in fieldnames else len(fieldnames))
        fieldnames.insert(pos, "blocking")
        print(f"[NOTE] CSV 无 blocking 列，已在表头插入（第 {pos + 1} 列）")

    only = {s.strip() for s in args.only.split(",") if s.strip()}
    results: list[tuple[str, str, str, str]] = []   # sid, blocking, status, note
    unresolved: list[str] = []

    # 角色名桥接：分镜.md 用中文名（白衣琴师/青衫客），CSV 用 <Subject N>。
    # v2：**按当前镜逐行建映射**——同一角色在不同镜可能是不同的 Subject 编号
    # （S002 的 <Subject 1> 是琴师，S003 的 <Subject 1> 却是红衣客），
    # 全表聚合会把编号混成一张表导致映射错位。
    # 抓不到时退化为 <Subject 1>/<Subject 2>。
    def subj_map_for(row: dict) -> dict[int, str]:
        return _subject_name_map_row(row)

    # v2：跨镜继承链——按 continuity_group 记录"上一镜各角色的 facing/anchor"，
    # 供单人物镜继承。多→单切换时，人物必须留在原地、朝着原方向。
    # 逐镜推进（CSV 行序即镜序），每组独立维护。
    inherit_state: dict[str, dict] = {}

    for r in rows:
        sid = (r.get("shot_id") or "").strip()
        if only and sid not in only:
            continue
        group = (r.get("continuity_group") or "").strip()
        # v3：继承态按「组 + 场景板」分桶——换场景时朝向/地标不继承
        bucket = f"{group}@{_scene_bucket(r)}" if group else ""
        prev_map = inherit_state.get(bucket, {}) if bucket else {}
        if sid in overrides:
            b = overrides[sid]
            errs = blocking_syntax_errors(b, sid)
            if errs:
                print(f"[ERROR] {sid}: --override 内容格式非法：{errs[0]}", file=sys.stderr)
                return 2
            results.append((sid, b, "OVERRIDE", "人工裁决"))
            r["blocking"] = b
            _update_inherit(inherit_state, bucket, r, b)
            continue
        shot = shots.get(normalize_shot_id(sid))
        if shot is None:
            results.append((sid, "", "NO_SHOT", f"分镜.md 里没有 {sid} 的镜次块"))
            unresolved.append(sid)
            continue
        b, status = suggest_blocking(shot, sid, subj_map_for(r), prev_map,
                                    _person_subject_order(r), row=r)
        note = ""
        if status == "NEEDS_REVIEW":
            note = "左右为约定值，须人工确认 180° 轴线"
            if b and " facing " not in b:
                note += "；且缺 facing（朝向），请补 LEFT/RIGHT/CAMERA/AWAY"
        elif status == "INHERITED":
            note = "已继承同组前一镜的朝向与地标（单人物镜常规居中），请确认"
        elif status == "UNRESOLVED":
            note = "无法自动推出（缺朝向或地标，或分镜人数与 CSV 不符），须人工填写"
            unresolved.append(sid)
        elif status == "NO_SHOT":
            note = "分镜.md 无对应镜次"
        results.append((sid, b, status, note))
        if b:
            r["blocking"] = b
        _update_inherit(inherit_state, bucket, r, b)

    print("\n===== 站位契约翻译结果 =====")
    print("%-10s %-14s %s" % ("SHOT", "状态", "blocking"))
    print("-" * 96)
    for sid, b, status, note in results:
        print("%-10s %-14s %s" % (sid, status, b or "(留空)"))
        if note:
            print("%-10s %-14s ↳ %s" % ("", "", note))

    print()
    print(f"双人镜 {sum(1 for _, b, s, _ in results if b)} 条已给出坐标；"
          f"需人工裁决/填写 {len(unresolved)} 条")

    if args.write:
        tmp = csv_path.with_suffix(csv_path.suffix + ".tmp")
        with tmp.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(rows)
        tmp.replace(csv_path)
        print(f"[OK] 已写回 {csv_path}（仅 blocking 列）")
    else:
        print("[提示] 加 --write 才会真正写回 CSV")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
