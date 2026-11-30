#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""景别阶梯体检：检查全片景别节奏是否有层级变化（r2v 规则专用）。

背景（r2v 手册 5.9「运镜审查必查五项」第 ④ 项）：

    H3 r2v 横移/跟拍/环绕不可靠，节奏靠**景别阶梯**做，不靠运镜做。
    ④ 景别节奏：高潮升大特写、交接双人镜、建立镜管空间。

r2v 现有门禁里，`check_camera_landing.py` 查的是景别**冲突**
（半身表述 vs「全身入镜、露脚踩地」硬约束），查不了景别**阶梯**——
后者是全片维度的问题，需要把每镜景别串起来看。

本脚本只查景别阶梯，**不查运镜类型多样性**——r2v 的规则恰恰是
「不靠运镜做节奏」，加运镜类型反而会踩 H3 r2v 的能力边界
（横移/跟拍/环绕不可靠）。这一点与 fl2v 的 check_camera_craft.py 不同，
后者把「运镜类型单调」当问题、建议加「摇」或「移」打破单调——
那条建议在 r2v 规则下是错的，移植会引入误判。

判定维度：
  1. 景别单调：连续 N 镜同一景别（r2v 用「建场→推进→特写→回落」阶梯）
  2. 缺特写落点：全片无任何近景/特写，高潮无法落地
  3. 缺建立镜：首镜不是大全景/全景/远景，观众进不了空间
  4. 焦段阶梯：焦段跨度不足（长期一个焦段 = 视觉平）

景别来源优先级：
  1. 分镜.md 每镜的「- 景别/焦段：」行（r2v 规范字段，最权威）
  2. 【导演运镜诊断】段内的景别描述
  3. 焦段数字（24mm/35mm/50mm/85mm）

降级开关：
  `--allow-single-size` 把**创作决策类**维度降级为提醒不阻断：
    - 维度 1「景别单调」——景别怎么排是创作选择
    - 维度 2「缺特写落点」——纯空镜/道具段落本就不需要人物特写
  维度 3「缺建立镜」、维度 4「焦段跨度不足」本来就是提醒级，不受影响。
  **不能解析出任何景别**属解析失败（非创作决策），**始终阻断**——
  否则「一条景别都没读到」会被当成「景别没问题」而静默放行。

用法：
  python check_shot_size_ladder.py 分镜/分镜.md
  python check_shot_size_ladder.py 分镜/分镜.md --allow-single-size   # 创作决策类只提醒
  python check_shot_size_ladder.py 分镜/分镜.md --expect-shots 5

退出码：0 = 无问题（可有提醒）；1 = 有景别阶梯问题。
"""
import os
import re
import sys
import argparse

# ---------------------------------------------------------------- 景别词表

#: 分镜「景别/焦段：」行的中文景别 → 归一化景别
#:
#: **顺序即优先级，长词在前**——「中近景」必须先于「近景」命中，
#: 否则「中近景」会被判成近景。同理「大全景」先于「全景」。
#:
#: 「近景」(NC) 与「中近景」(MCU) 是**两个不同景别**，不可合并——
#: 合并会让「从近景升到中近景」这种层级变化被漏检（回归测试抓到过）。
#: 「中全景」与「中景」都归 MS：r2v 语境下二者是同一档，不构成层级差。
SHOT_SIZES: tuple[tuple[str, str], ...] = (
    ("大特写", "ECU"),
    ("大远景", "ELS"),
    ("中近景", "MCU"),
    ("中全景", "MS"),
    ("全身", "FS"),
    ("全景", "FS"),
    ("远景", "LS"),
    ("特写", "CU"),
    ("近景", "NC"),
    ("中景", "MS"),
)

#: 景别序数（由近到远），用于判断「升/降」
SIZE_ORDER = {"ECU": 0, "CU": 1, "NC": 2, "MCU": 3, "MS": 4, "FS": 5, "LS": 6, "ELS": 7}

#: 建场镜可接受的景别（宽景别才管得住空间）
ESTABLISH_SIZES = {"FS", "LS", "ELS", "MS"}

#: 落点镜可接受的近景
CLOSE_SIZES = {"ECU", "CU", "NC", "MCU"}

#: 焦段 → 归一化景别（r2v 手册常用焦段）
FOCAL_SIZE = (
    (85, "CU"), (50, "MCU"), (35, "MS"), (24, "FS"), (16, "ELS"),
)

#: 一镜内变焦写法：「全景 → 中景」
SIZE_TRANSITION = re.compile(r"(?:全景|远景|中景|中近景|近景|特写|中全景|大全景|大特写)\s*[→>»-]+\s*(?:全景|远景|中景|中近景|近景|特写|中全景|大全景|大特写)")

#: 焦段数字
FOCAL_RE = re.compile(r"(\d{2,3})\s*mm", re.I)

#: 分镜每镜的景别字段行
SIZE_LINE_RE = re.compile(r"^-\s*景别\s*[/／]?\s*焦段\s*[：:]\s*(.+)$", re.M)

#: 分镜块标题
SHOT_HEAD = re.compile(r"^##\s+(SHOT-[^\s]+)", re.M)

DIAG_START = "【导演运镜诊断"


def blocks_from(text: str) -> list[tuple[str, str]]:
    """按 SHOT- 切块，末镜截到下一个二级标题（末镜后还有情绪曲线章节）。"""
    matches = list(SHOT_HEAD.finditer(text))
    out = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        out.append((m.group(1), text[m.start():end]))
    return out


def normalize_size(text: str) -> str:
    """从一段文本里取景别。长词优先。

    「全景 → 中景」这类一镜内变焦取**起始景别**（镜头怎么开始比怎么结束更
    决定观众的注意力落点；结束景别由 SIZE_TRANSITION 单独记录）。
    """
    if not text:
        return ""
    # 先剥掉一镜内变焦的箭头后半段，只看起始景别
    m = SIZE_TRANSITION.match(text.strip())
    if m:
        text = text[:m.start()] + m.group(0).split("→")[0].split(">")[0].split("-")[0]
    for word, size in SHOT_SIZES:
        if word in text:
            return size
    return ""


def focal_of(text: str) -> int:
    """取焦段数字（mm），取不到返回 0。"""
    ms = FOCAL_RE.findall(text or "")
    return int(ms[0]) if ms else 0


def size_from_focal(focal: int) -> str:
    if not focal:
        return ""
    best = ""
    best_diff = 10 ** 6
    for ref, size in FOCAL_SIZE:
        d = abs(focal - ref)
        if d < best_diff:
            best_diff = d
            best = size
    # 偏差过大（>12mm）认为焦段不能代表景别
    return best if best_diff <= 12 else ""


def main() -> int:
    ap = argparse.ArgumentParser(description="景别阶梯体检（r2v 规则）")
    ap.add_argument("storyboard", help="分镜.md")
    ap.add_argument("--expect-shots", type=int, default=None, help="预期镜数")
    ap.add_argument("--allow-single-size", action="store_true",
                    help="创作决策类维度只提醒不阻断（景别单调 + 缺特写落点）")
    ap.add_argument("--strict", action="store_true", help="提醒也视为失败")
    args = ap.parse_args()

    if not os.path.isfile(args.storyboard):
        print("FAIL: 文件不存在:", args.storyboard)
        return 1

    with open(args.storyboard, encoding="utf-8") as f:
        text = f.read()
    shots = blocks_from(text)

    errors: list[str] = []
    warns: list[str] = []
    rows = []

    seq: list[str] = []
    focals: list[int] = []
    transitions: list[str] = []

    for sid, block in shots:
        # 景别来源优先级：景别字段行 > 诊断段 > 焦段
        m = SIZE_LINE_RE.search(block)
        raw = m.group(1).strip() if m else ""
        diag_idx = block.find(DIAG_START)
        diag = block[diag_idx:diag_idx + 600] if diag_idx >= 0 else ""

        size = normalize_size(raw)
        src = "景别行"
        if not size:
            size = normalize_size(diag)
            src = "诊断段"
        focal = focal_of(raw) or focal_of(diag)
        if not size:
            size = size_from_focal(focal)
            src = "焦段" if size else "未知"

        trans = ""
        mt = SIZE_TRANSITION.search(raw or diag)
        if mt:
            trans = mt.group(0)

        seq.append(size or "-")
        focals.append(focal)
        if trans:
            transitions.append(f"{sid}:{trans}")
        rows.append((sid, size or "-", src, focal, trans))

    n = len(shots)
    if args.expect_shots and n != args.expect_shots:
        errors.append("镜数 %d != 预期 %d" % (n, args.expect_shots))

    print("=" * 68)
    print("景别阶梯体检（r2v 规则：节奏靠景别阶梯，不靠运镜）")
    print("=" * 68)
    print("%-22s %-8s %-8s %-8s %s" % ("SHOT", "景别", "来源", "焦段", "镜内变焦"))
    print("-" * 68)
    for r in rows:
        print("%-22s %-8s %-8s %-8s %s" % (r[0], r[1], r[2], (str(r[3]) + "mm") if r[3] else "-", r[4] or "-"))
    print()

    known = [s for s in seq if s != "-"]
    if known:
        print("景别序列: " + " → ".join(seq))
    print("焦段序列: " + " → ".join((str(f) + "mm" if f else "-") for f in focals))
    if transitions:
        print("镜内变焦: " + " | ".join(transitions))
    print()

    # --- 前置：景别能否解析出来 ---
    #
    # 若一镜景别都读不出来，四个维度会全部跳过（`known` 为空），
    # 工具会「什么都没查到」却报 PASS——这是缺陷 37 那一类假安全感：
    # **解析失败 ≠ 没问题**。所以这里单独阻断。
    if shots and not known:
        errors.append("全片 %d 镜都没解析出景别（景别行/诊断段/焦段均无），"
                      "无法检查景别阶梯——请补「- 景别/焦段：」字段" % len(shots))

    # --- 维度 1：景别单调 ---
    if len(known) >= 3:
        run, run_start = 1, 0
        worst = (1, 0)
        for i in range(1, len(seq)):
            if seq[i] == seq[i - 1] and seq[i] != "-":
                run += 1
            else:
                run = 1
                run_start = i
            if run > worst[0]:
                worst = (run, run_start)
        if worst[0] >= 3:
            msg = ("连续 %d 镜同一景别（%s），景别无层级变化"
                   % (worst[0], seq[worst[1]]))
            (warns if args.allow_single_size else errors).append(msg)

    # --- 维度 2：缺特写落点 ---
    #
    # 创作决策类：纯空镜/道具特写为主的段落本来就不需要人物特写，
    # 用 --allow-single-size 降级为提醒（不删——提醒仍要让人看见）。
    if known and not (set(known) & CLOSE_SIZES):
        msg = "全片无任何近景/特写（%s），高潮没有落点" % "/".join(sorted(set(known)))
        (warns if args.allow_single_size else errors).append(msg)

    # --- 维度 3：缺建立镜 ---
    if known and seq[0] not in ESTABLISH_SIZES:
        warns.append("首镜景别 %s 不是宽景别，建立镜空间感可能不足" % seq[0])

    # --- 维度 4：焦段跨度 ---
    vals = [f for f in focals if f]
    if len(vals) >= 3:
        span = max(vals) - min(vals)
        if span < 20:
            warns.append("焦段跨度仅 %dmm（全片 %s），视觉上偏平"
                         % (span, "/".join(str(v) for v in sorted(set(vals)))))

    if errors:
        print("=== FAIL %d 项 ===" % len(errors))
        for e in errors:
            print("  - " + e)
    if warns:
        label = "提醒"
        if args.allow_single_size:
            label += "（创作决策类，已按 --allow-single-size 降级）"
        print("=== %s %d 项 ===" % (label, len(warns)))
        for w in warns:
            print("  - " + w)
    if not errors and not warns:
        print("=== PASS：景别有层级变化 ===")

    print()
    print("（本工具只查景别阶梯。运镜类型多样性在 r2v 下不查——"
          "r2v 规则是节奏靠景别阶梯、不靠运镜，H3 r2v 横移/跟拍/环绕不可靠。）")
    if args.allow_single_size:
        print("（--allow-single-size 已生效：景别单调、缺特写落点只提醒不阻断；"
              "解析不出景别仍阻断——解析失败不等于没问题。）")

    if errors:
        return 1
    if warns and args.strict:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
