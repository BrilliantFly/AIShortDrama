#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_outline_contract.py — 细纲契约门禁（无细纲拦写 / intent 三字段硬校验）。

方法论来源：vendor/参考SKILLS/oh-story-claudecode/story-import/scripts/check-outline-contract.js
的「无细纲拦写 + intent 字段必须实质内容」思想（只取思想，不搬 JS 脚本）。
本脚本为自有独立实现，2026-12-09 吸收，不 import、不复制任何 vendor 参考件。

与既有门禁分工（不重复、不越界）：
  03-剧本创作 · 写前：本脚本只校验细纲条目结构，拦住「没有细纲就写正文」。
  check_dialogue_voice_plan.py —— 台词层对白声线映射（<d> / PLAN-VOICE），
    本脚本不碰台词职责，不检查对白、声线、角色口吻。
  check_timing_budget.py / check_prompt_redline.py —— 分镜与提示词层，本脚本不碰。
  check_continuity_selfcheck.py —— 镜间连续性，本脚本不碰。

机检项：
  E0 FAIL-closed：文件不存在 / 解析不出任何幕、单元、场景条目 → ERROR（退出 1）
  E1 blocking(ERROR)：每个条目须含 intent 三字段——目标情绪 / 主角目标 / 关键选择；
    缺字段、值为 [待补充] / TBD / 空 → ERROR；关键选择须为具体动作句，
    抽象词（抉择、成长、坚持等）或「做出选择」式空话 → ERROR。
  W1 默认 WARN：字数目标（wordcount-target）缺失/非法；--strict 时升为 ERROR。
  A1 advisory(WARN)：五幕结构标记、plotpoint 表、setting 引用存在性。只提示，不阻断。
  E3 blocking(ERROR)：默认输入 001-大纲.md 时，文件头部（前 60 行）须有
    status: accepted（大小写不敏感）；未确认的大纲不得作为写剧本依据。
    显式 --outline 其他文件时不核此字段（保持既有细纲测试兼容）。

输入：--outline 大纲/细纲.md；**默认 `001-大纲.md`**（N02 产出、须 status: accepted），--outline 可覆盖；
可选 --episode N 只检某一集；--strict 把字数目标缺失升 ERROR。
支持 markdown 表格（表头列名）与 `- 字段: 值`（可带 **粗体**）两种写法。

与人工确认的分工：人工在前确认方向/意图（02「大纲产出与确认停靠」的 preview → explicit confirm
→ status: accepted），本门只做机械结构校验，不判断大纲好坏；默认读 001-大纲.md 时额外核对其头部
是否已有 status: accepted，显式 --outline 其他文件时不核（保持既有细纲测试兼容）。

用法：
  python SKILLS/check_outline_contract.py                      # 默认读 001-大纲.md
  python SKILLS/check_outline_contract.py --outline 细纲.md
  python SKILLS/check_outline_contract.py --outline 细纲.md --episode 3
  python SKILLS/check_outline_contract.py --outline 细纲.md --strict

退出码：0 = PASS（WARN 不阻断）；1 = 有 ERROR / FAIL-closed。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

INTENT_FIELDS = ("目标情绪", "主角目标", "关键选择")
FIELD_ALIASES = {
    "目标情绪": ("目标情绪", "情绪目标", "intent_emotion"),
    "主角目标": ("主角目标", "主角目标/关键选择", "主角目的", "protagonist_goal"),
    "关键选择": ("关键选择", "主角目标/关键选择", "关键抉择", "key_choice"),
    "字数目标": ("字数目标", "wordcount-target", "wordcount_target", "字数"),
}
LABEL_COLS = ("幕", "单元", "场景", "条目", "幕/单元", "#", "序号", "位置")

PLACEHOLDER_RE = re.compile(
    r"^\s*(?:[\[【{（(]?\s*(?:待补充|待补|待定|TBD|TODO|N/?A|暂无|略|占位)\s*"
    r"[\]】}）)]?|[-—–_~]+|\*+)\s*$", re.IGNORECASE)

# 抽象词/空话：不是可拍摄的具体动作句
ABSTRACT_CHOICES = {
    "成长", "抉择", "选择", "决定", "坚持", "放下", "反抗", "妥协", "挣扎",
    "改变", "突破", "释然", "复仇", "和解", "背叛", "希望", "绝望", "勇敢",
    "坚强", "信念", "觉悟", "转变", "取舍", "牺牲", "等待", "顿悟", "救赎",
    "堕落", "觉醒", "反击", "隐忍", "决断", "心软", "犹豫", "释怀", "决绝",
}
ABSTRACT_PHRASE_RE = re.compile(
    r"^(?:做出|面临|经历|完成|终于|被迫)?(?:选择|决定|抉择|取舍|挣扎|成长|"
    r"转变|妥协|反抗|改变)(?:了|吧|吗)?$")
CHOICE_STRIP_RE = re.compile(r"[\s，。、；：:,.!！?？「」『』“”*\[\]【】（）()]")

HEAD_RE = re.compile(r"^#{1,6}\s*(.+)$")
EPISODE_RE = re.compile(r"^第\s*(\d+)\s*集(?:[\s：:·\-—（(].*)?$")
_NUM = r"(?:\d+|[一二三四五六七八九十百]+)"
ENTRY_RE = re.compile(
    rf"^(?:第\s*)?{_NUM}\s*(?:幕|场|单元|场景)"
    rf"|^(?:幕|单元|场景|场)\s*{_NUM}"
    rf"|^SC\s*\d+$", re.IGNORECASE)
FIELD_LINE_RE = re.compile(r"^\s*[-*+]\s*(.*?)\s*[：:]\s*(.*)$")
SEP_CELL_RE = re.compile(r"^\s*:?-{2,}:?\s*$")
REF_RE = re.compile(r"(?:设定|大纲|追踪)/[^`\s，。；]+?\.md")
FIVE_ACT = ("起因", "发展", "转折", "高潮", "结尾")
FIVE_MOVES = ("第一幕", "第二幕", "第三幕", "第四幕", "第五幕")

DEFAULT_OUTLINE = "001-大纲.md"
HEADER_LINES = 60
ACCEPTED_RE = re.compile(
    # F196/fix-20261222: 允许 Markdown 引用块前缀（> / >>），因官方规范
    # 02-开发分集 SKILL.md L33 要求把 status: accepted 写在引用块里；
    # 原正则只认裸行/列表项，合规的引用块写法反被判 E3 FAIL。
    r"^\s*(?:>\s*)*(?:[-*+]\s*)?(?:\*\*)?status(?:\*\*)?\s*[：:]\s*accepted\b",
    re.IGNORECASE | re.MULTILINE,
)


def has_accepted_status(text: str) -> bool:
    """只在文件头部（前 60 行）找 status: accepted，大小写不敏感。"""
    header = "\n".join(text.splitlines()[:HEADER_LINES])
    return bool(ACCEPTED_RE.search(header))


def norm_key(key: str) -> str:
    return re.sub(r"[\s*`\"'（）()【】\[\]]", "", key or "")


def lookup_fields(key: str) -> list[str]:
    k = norm_key(key)
    return [logical for logical, aliases in FIELD_ALIASES.items()
            if any(k == norm_key(a) for a in aliases)]


def is_table_line(line: str) -> bool:
    return line.startswith("|") and line.endswith("|")


def parse_table_row(line: str) -> list[str] | None:
    if not is_table_line(line):
        return None
    return [c.replace("**", "").replace("`", "").strip() for c in line[1:-1].split("|")]


def is_placeholder(value: str) -> bool:
    return not value or bool(PLACEHOLDER_RE.match(value))


def is_concrete_choice(value: str) -> bool:
    """关键选择必须是具体动作句，不是抽象词或「做出选择」式空话。"""
    s = CHOICE_STRIP_RE.sub("", value)
    if not s or s in ABSTRACT_CHOICES or ABSTRACT_PHRASE_RE.match(s):
        return False
    return True


def slice_episode(lines: list[str], episode: int) -> tuple[list[str], str]:
    start = None
    for i, line in enumerate(lines):
        m = HEAD_RE.match(line.strip())
        if not m:
            continue
        em = EPISODE_RE.match(m.group(1).strip())
        if em and int(em.group(1)) == episode:
            start = i + 1
            break
    if start is None:
        return [], f"找不到第 {episode} 集小节（须有 `# 第{episode}集` 标题）"
    end = len(lines)
    for i in range(start, len(lines)):
        m = HEAD_RE.match(lines[i].strip())
        if m:
            em = EPISODE_RE.match(m.group(1).strip())
            if em and int(em.group(1)) != episode:
                end = i
                break
    return lines[start:end], ""


def parse_outline(text: str) -> tuple[list[dict], bool]:
    """返回 (条目列表, 是否发现 plotpoint 表)。"""
    entries: list[dict] = []
    synthetic = {"label": "全文", "fields": {}, "source": "全文"}
    cur: dict | None = synthetic
    has_plotpoint_table = False
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if is_table_line(line):
            block = []
            while i < len(lines) and is_table_line(lines[i].strip()):
                block.append(lines[i].strip())
                i += 1
            rows = [parse_table_row(b) for b in block]
            rows = [r for r in rows if r and not all(SEP_CELL_RE.match(c) for c in r)]
            if rows:
                cols = [lookup_fields(c) for c in rows[0]]
                if any(any(l in INTENT_FIELDS for l in ls) for ls in cols):
                    for r in rows[1:]:
                        entry = {"label": "", "fields": {}, "source": "table"}
                        for logicals, cell in zip(cols, r):
                            for logical in logicals:
                                entry["fields"][logical] = cell.strip()
                        for idx, c in enumerate(rows[0]):
                            if not cols[idx] and norm_key(c) in LABEL_COLS and idx < len(r):
                                entry["label"] = entry["label"] or r[idx].strip()
                        entries.append(entry)
                else:
                    names = [norm_key(c) for c in rows[0]]
                    if any(n in ("情节点", "作用", "功能标签") for n in names):
                        has_plotpoint_table = True
            continue
        m = HEAD_RE.match(line)
        if m:
            title = m.group(1).strip()
            if ENTRY_RE.match(title):
                cur = {"label": title, "fields": {}, "source": "heading"}
                entries.append(cur)
            elif EPISODE_RE.match(title):
                cur = synthetic  # 集标题下的顶层字段归到「全文」兜底条目
            else:
                cur = None  # 小节标题（如「这章怎么走」）不继承上一条目的字段
            i += 1
            continue
        fm = FIELD_LINE_RE.match(line)
        if fm and cur is not None:
            logicals = lookup_fields(fm.group(1))
            value = fm.group(2).strip()
            for logical in logicals:
                cur["fields"][logical] = value
            if not logicals and norm_key(fm.group(1)) in ("幕", "单元", "场景") and not cur["label"]:
                cur["label"] = value
        i += 1
    if not entries and synthetic["fields"]:
        entries = [synthetic]
    return entries, has_plotpoint_table


def advisory(text: str, has_plotpoint_table: bool, outline_path: Path) -> list[str]:
    warns: list[str] = []
    if not (all(a in text for a in FIVE_ACT) or all(a in text for a in FIVE_MOVES)):
        missing = [a for a in FIVE_ACT if a not in text]
        warns.append(f"A1 五幕结构标记不完整，缺：{'、'.join(missing) or '第一…第五幕'}"
                     "（须有 起因/发展/转折/高潮/结尾 或 第一…第五幕）")
    if not has_plotpoint_table:
        warns.append("A2 未发现 plotpoint 表（| # | 情节点 | 作用 |）——仅 advisory")
    missing_refs = []
    for ref in set(REF_RE.findall(text)):
        if "{" in ref or "}" in ref:
            continue
        if not (outline_path.parent / ref).exists():
            missing_refs.append(ref)
    if missing_refs:
        warns.append(f"A3 setting 引用不存在：{'、'.join(sorted(missing_refs))}")
    return warns


def check_entries(entries: list[dict], strict: bool) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warns: list[str] = []
    for idx, entry in enumerate(entries, 1):
        label = entry["label"] or f"条目{idx}"
        fields = entry["fields"]
        for logical in INTENT_FIELDS:
            value = fields.get(logical, "")
            if is_placeholder(value):
                errors.append(f"E1 {label} 缺 intent 字段「{logical}」或为占位符"
                              "（[待补充]/TBD/空），写前不得放行")
            elif logical == "关键选择" and not is_concrete_choice(value):
                errors.append(f"E1 {label} 关键选择是抽象词/空话而非具体动作句：「{value}」")
        wc = fields.get("字数目标", "")
        if is_placeholder(wc) or not re.search(r"\d", wc):
            msg = f"{label} 缺字数目标（wordcount-target）"
            if strict:
                errors.append(f"E2 [strict] {msg}")
            else:
                warns.append(f"W1 {msg}（默认 WARN，--strict 升 ERROR）")
    return errors, warns


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="细纲契约门禁（无细纲拦写 / intent 三字段）")
    ap.add_argument("--outline", required=False, default=DEFAULT_OUTLINE,
                    help="大纲/细纲.md 路径（默认 001-大纲.md，须 status: accepted）")
    ap.add_argument("--episode", type=int, help="只检某一集（匹配 `# 第N集` 小节）")
    ap.add_argument("--strict", action="store_true", help="字数目标缺失升为 ERROR")
    args = ap.parse_args(argv)

    path = Path(args.outline)
    if not path.exists() or not path.is_file():
        print(f"FAIL: 细纲文件不存在或不是普通文件：{path}")
        return 1
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    if not text.strip():
        print(f"FAIL: 细纲文件为空，无法解析出任何条目：{path}")
        return 1

    parse_error = ""
    if args.episode is not None:
        lines, parse_error = slice_episode(text.splitlines(), args.episode)
        active_text = "\n".join(lines)
    else:
        active_text = text

    entries, has_plotpoint_table = parse_outline(active_text)
    if parse_error:
        print(f"ERROR: {parse_error}")
        print("FAIL 1 项")
        return 1
    if not entries:
        print("ERROR: 无法从细纲解析出任何条目（幕/单元/场景，或 `- 字段:` / 表格写法）"
              "——无细纲拦写，FAIL-closed")
        print("FAIL 1 项")
        return 1

    errors, warns = check_entries(entries, args.strict)
    # 默认 001-大纲.md 须经人工确认（status: accepted）；显式 --outline 其他文件不做此检查。
    if str(Path(args.outline)) == DEFAULT_OUTLINE and not has_accepted_status(text):
        errors.insert(0, "E3 001-大纲.md 头部缺 status: accepted —— 未确认的大纲不得作为写剧本依据")
    warns.extend(advisory(active_text, has_plotpoint_table, path))

    scope = f"第{args.episode}集" if args.episode is not None else "全文"
    print(f"== 细纲契约门禁 ==  {scope} / 条目 {len(entries)} / strict={args.strict}")
    for w in warns:
        print(f"  [WARN ] {w}")
    for e in errors:
        print(f"  [ERROR] {e}")
    print(f"结果：ERROR {len(errors)} / WARN {len(warns)}")
    if errors:
        print(f"FAIL {len(errors)} 项")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
