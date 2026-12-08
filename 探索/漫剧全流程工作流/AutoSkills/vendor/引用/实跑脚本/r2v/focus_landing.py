#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
焦点转移回填：把分镜【导演运镜诊断】里的「焦点：A → B」落进 CSV 的
detailed_description（以及视频提示词）。

为什么必须做：
  焦点转移（rack focus）是**最省成本的电影感**——不用切镜、不用加镜头，
  观众的注意力就被导演从一个物件牵到另一个物件上。
  分镜里 5 镜全都设计了焦点（执壶的手→将落的酒线 / 剑锋→夹剑的两指…），
  但提示词里一个 focus 都没有——**导演的设计完全没落地**，
  镜头语言只剩机位运动，观众注意力无处安放。

本工具：
  1. 读分镜的「焦点：A → B」行
  2. 查中文焦点词 → 英文短语的词典
  3. 往 detailed_description 末尾追加一句英文焦点句
     （追加而不是改写：detailed_description 是外部产出的正文，只做增量）

用法：
  python focus_landing.py --storyboard 分镜/分镜.md --csv shotlist.csv --write
  python focus_landing.py --storyboard 分镜/分镜.md --csv shotlist.csv          # 只报告
  python focus_landing.py --storyboard 分镜/分镜.md --csv shotlist.csv --write --dry-run
"""
import os
import re
import sys
import csv as csvmod
import argparse

# ---------------------------------------------------------------- 中文焦点 → 英文

#: 焦点描述里的中文物件 → 英文可读短语。
#: 只收**镜头里看得见的具体物件**，不收抽象词（"剑势""气氛"之类落不了地）。
FOCUS_WORDS: tuple[tuple[str, str], ...] = (
    # 复合词必须在单词之前（匹配时按词长降序，此处顺序只影响可读性）
    ("执壶的手", "the hand holding the flask"),
    ("夹住剑锋的两指", "the two fingers gripping the blade"),
    ("夹剑的两指", "the two fingers gripping the blade"),
    ("剑尖连挑的三式轨迹", "the arc traced by the rising sword tip"),
    ("悬停的剑尖", "the suspended sword tip"),
    ("酒线", "the thin wine line"),
    ("酒液", "the wine"),
    ("酒壶", "the wine flask"),
    ("琴弦", "the qin strings"),
    ("灯影", "the broken lamp reflection on the water"),
    ("水面", "the rippling water"),
    ("剑锋", "the sword blade"),
    ("剑尖", "the sword tip"),
    ("两指", "the two joined fingers"),
    ("肩线", "the line of their shoulders"),
    ("长影", "the two long shadows"),
    ("落叶", "the fallen leaf"),
    ("竹叶", "the bamboo leaf"),
    ("尘土", "the settled dust"),
    ("扬尘", "the dust"),
    ("琴", "the qin"),
    ("箫", "the xiao flute"),
)

#: 焦点转移的标准英文句式。三个版本供挑选，句式短、不加解释。
FOCUS_TEMPLATES = (
    "The focus shifts from {a} to {b}.",
    "A slow rack focus moves from {a} to {b}.",
    "Focus racks from {a} onto {b}.",
)


def _match_focus_word(seg: str) -> str:
    """在焦点描述里匹配一个英文短语。

    **长词优先**：词典按词长降序扫，否则「剑尖悬停」会先命中「剑锋」
    之外的短词「剑」，导致 "from the sword blade to the sword blade"
    这种两个焦点译成同一个东西的荒谬结果。
    """
    seg = seg.strip("。.，,；;：: ")
    for kw, en in sorted(FOCUS_WORDS, key=lambda kv: -len(kv[0])):
        if kw in seg:
            return en
    return ""


def translate_focus(text: str) -> tuple[str, str]:
    """中文焦点描述 → (焦点A英文, 焦点B英文)。翻不出返回 ("", "")。"""
    parts = [p.strip() for p in re.split(r"→|->|＞", text) if p.strip()]
    if len(parts) != 2:
        return "", ""
    out = []
    for seg in parts:
        # 去掉"从/到"等连接词与句末标点
        seg = re.sub(r"^(从|由|焦点在|焦点从)\s*", "", seg)
        seg = re.sub(r"\s*(→|->).*$", "", seg)
        seg = seg.strip("。.，,；;：: ")
        hit = _match_focus_word(seg)
        if not hit:
            return "", ""
        out.append(hit)
    # 两个焦点译成同一件东西 → 一定是词典匹配错了，不是真的同一焦点
    if out[0] == out[1]:
        return "", ""
    return out[0], out[1]


def parse_focus_lines(sb_text: str) -> dict[str, str]:
    """分镜.md → {shot_id: 焦点描述原文}"""
    out: dict[str, str] = {}
    blocks = re.split(r"^##\s+", sb_text, flags=re.M)
    for blk in blocks:
        head = blk.splitlines()[0] if blk.strip() else ""
        m = re.match(r"(SHOT-[^\s]+)", head.strip())
        if not m:
            continue
        sid = m.group(1)
        fm = re.search(r"[-*]\s*焦点\s*[：:]\s*(.+)", blk)
        if fm:
            out[sid] = fm.group(1).strip()
    return out


def shot_id_variants(sid: str) -> list[str]:
    """SHOT-S001 → ['SHOT-S001', 'S001', 'S1']，用于匹配 CSV 的 shot_id"""
    body = sid.split("SHOT-", 1)[-1].strip()
    out = [sid, body]
    m = re.match(r"^([A-Za-z]*)(\d+)$", body)
    if m:
        out.append(f"{m.group(1)}{int(m.group(2))}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="焦点转移落地（分镜 → CSV/提示词）")
    ap.add_argument("--storyboard", required=True, help="分镜.md 路径")
    ap.add_argument("--csv", required=True, help="shotlist.csv 路径")
    ap.add_argument("--write", action="store_true", help="写回 CSV")
    ap.add_argument("--dry-run", action="store_true", help="只打印将写入的内容")
    ap.add_argument("--template", type=int, default=0, choices=(0, 1, 2),
                    help="英文句式模板编号")
    args = ap.parse_args()

    if not os.path.isfile(args.storyboard):
        print("[ERROR] 分镜文件不存在：%s" % args.storyboard, file=sys.stderr)
        return 2
    if not os.path.isfile(args.csv):
        print("[ERROR] CSV 不存在：%s" % args.csv, file=sys.stderr)
        return 2

    sb = open(args.storyboard, encoding="utf-8").read()
    focus_map = parse_focus_lines(sb)
    if not focus_map:
        print("[NOTE] 分镜里没有「焦点：」行——无需回填")
        return 0

    with open(args.csv, encoding="utf-8-sig", newline="") as f:
        reader = csvmod.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = [dict(r) for r in reader]

    # CSV shot_id → 焦点原文
    by_csv_id: dict[str, str] = {}
    for sid, text in focus_map.items():
        for v in shot_id_variants(sid):
            by_csv_id[v] = text

    written = 0
    skipped = 0
    print("=" * 74)
    print("焦点转移落地")
    print("=" * 74)

    for r in rows:
        sid = (r.get("shot_id") or "").strip()
        ftext = by_csv_id.get(sid)
        if not ftext:
            continue
        a, b = translate_focus(ftext)
        if not a or not b:
            print("  [SKIP] %s: 焦点「%s」翻不出英文（词典未收录）" % (sid, ftext))
            skipped += 1
            continue
        sentence = FOCUS_TEMPLATES[args.template].format(a=a, b=b)
        desc = (r.get("detailed_description") or "").strip()
        if re.search(r"focus (?:shifts|racks)|rack focus", desc, re.I):
            print("  [SKIP] %s: 已有焦点句，不重复追加" % sid)
            skipped += 1
            continue
        new_desc = (desc.rstrip() + " " + sentence).strip()
        r["detailed_description"] = new_desc
        written += 1
        print("  [WRITE] %s: %s" % (sid, sentence))

    print("-" * 74)
    print("写入 %d 条，跳过 %d 条" % (written, skipped))

    if args.write and written and not args.dry_run:
        buf = []
        import io
        sio = io.StringIO()
        w = csvmod.DictWriter(sio, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        with open(args.csv, "w", encoding="utf-8-sig", newline="") as f:
            f.write(sio.getvalue())
        print("[OK] 已写回 %s" % args.csv)
    elif written:
        print("[提示] 加 --write 才会真正写回 CSV（当前为 --dry-run 预览）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
