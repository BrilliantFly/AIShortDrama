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
    parse_blocking,
)

# 出场设定里「角色，X 岁，……」的解析：取第一个逗号前的短语作为角色名
_ROLE_LINE_RE = re.compile(r"^\s*[-*]\s*出场设定[：:]\s*(.+)$")
_PAIR_LINE_RE = re.compile(r"^\s*[-*]\s*对位[：:]\s*(.+)$")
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
                cur = {"roles": [], "blocking_text": "", "shot_head": stripped}
                continue
            # 其它标题（如 # 项目名）不打断当前镜次
            continue
        if cur is None:
            continue
        m = _PAIR_LINE_RE.match(line)
        if m:
            cur["blocking_text"] = m.group(1).strip()
            continue
        m = _ROLE_LINE_RE.match(line)
        if m:
            # 出场设定实测格式：「无名客，30 岁，月白长衫、青布鞋；独立于竹林空地，右手执酒壶」
            # 「白衣琴师，28 岁，素白长袍、黑布鞋，坐于舟首抚琴；青衫客，31 岁，青灰长衫、布履，坐于舟尾按箫」
            # → 角色名 = 每段「，X 岁」之前的那个短语。
            # 注意：分号分段后再取，不能按逗号切，否则会切出「28」「30」这种数字。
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


def _subject_name_map(rows: list[dict]) -> dict[int, str]:
    """从 CSV 的 subject_definitions 抽 <Subject N> → 角色名。

    实测两种写法：
      `<Subject 1> is the night bamboo grove`  → Subject 1 是**场景**，不是人
      `<Subject 2> is LUCHEN, ...`              → Subject 2 是人
    这里只收「名字里像人名」的项（不含场景类词），避免把场景当角色写进站位。
    """
    out: dict[int, str] = {}
    scene_words = ("grove", "lake", "boat", "cliff", "terrace", "corridor",
                   "path", "room", "hall", "night", "scene", "forest", "stone")
    for r in rows:
        subj = r.get("subject_definitions") or ""
        for m in re.finditer(r"<Subject\s*(\d+)>\s*(?:is|are)\s*([^.,;\n]{2,40})", subj):
            idx = int(m.group(1))
            name = m.group(2).strip()
            low = name.lower()
            if any(w in low for w in scene_words):
                continue
            if re.search(r"[A-Za-z\u4e00-\u9fff]", name):
                out[idx] = name
    return out


def suggest_blocking(shot: dict, shot_id: str,
                     subj_map: dict[int, str] | None = None) -> tuple[str, str]:
    """给一镜建议站位契约。返回 (blocking 文本, 状态)。

    状态：OK / NEEDS_REVIEW / SOLO / UNRESOLVED
    """
    roles = shot.get("roles") or []
    text = shot.get("blocking_text") or ""
    subj_map = subj_map or {}

    if not roles or _is_solo(text):
        return "", "SOLO"

    # 角色名换成 CSV 侧认得的标识：分镜中文名 → <Subject N>（有映射时）
    def csv_name(i: int, cn: str) -> str:
        for idx, name in subj_map.items():
            if name and (name in cn or cn in name):
                return f"<Subject {idx}>"
        return cn

    if _is_together(text):
        # 并肩：不分左右。给两人同 depth 的写法，但标记待审。
        names = [csv_name(i + 1, n) for i, n in enumerate(roles[:2])]
        parts = [f"{n} frame CENTER midground" for n in names]
        return "; ".join(parts), "NEEDS_REVIEW"

    if _is_pair(text) and len(roles) >= 2:
        names = [csv_name(i + 1, n) for i, n in enumerate(roles[:2])]
        # 首次出场者左、后者右——这是**约定**，必须人工确认轴线
        parts = [
            f"{names[0]} frame LEFT foreground",
            f"{names[1]} frame RIGHT midground",
        ]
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
    # 先从 CSV 的 subject_definitions 里抓「<Subject N> 是/为 <名字>」建立映射，
    # 抓不到就退化为 <Subject 1>/<Subject 2>。
    subj_map = _subject_name_map(rows)

    for r in rows:
        sid = (r.get("shot_id") or "").strip()
        if only and sid not in only:
            continue
        if sid in overrides:
            b = overrides[sid]
            errs = blocking_syntax_errors(b, sid)
            if errs:
                print(f"[ERROR] {sid}: --override 内容格式非法：{errs[0]}", file=sys.stderr)
                return 2
            results.append((sid, b, "OVERRIDE", "人工裁决"))
            r["blocking"] = b
            continue
        shot = shots.get(normalize_shot_id(sid))
        if shot is None:
            results.append((sid, "", "NO_SHOT", f"分镜.md 里没有 {sid} 的镜次块"))
            unresolved.append(sid)
            continue
        b, status = suggest_blocking(shot, sid, subj_map)
        note = ""
        if status == "NEEDS_REVIEW":
            note = "左右为约定值，须人工确认 180° 轴线"
        elif status == "UNRESOLVED":
            note = "无法从分镜文本推出左右，须人工填写"
            unresolved.append(sid)
        elif status == "NO_SHOT":
            note = "分镜.md 无对应镜次"
        results.append((sid, b, status, note))
        if b:
            r["blocking"] = b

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
