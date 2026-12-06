#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N13 审美门禁：把「好不好看」落成可勾选的显式回答（节点化工作流 P2 缺口）。

为什么需要：
  现有 9+ 道门禁全查「对不对」（契约/字段/分辨率/站位），没有一道查「好不好看」。
  check_review_report.py 只证「报告落盘了」，不证「报告里做了审美判断」。
  结果可能是「全绿但像 PPT / 会动的剧照」——所有格式正确，观众无感。
  本门禁不替人做审美（那是知识型 Skill），而是逼审片报告**显式回答**
  四个电影分析高权重问题，且不能用 N/A 蒙混：

    1. 情绪开关是否被触发（预警 + 声音有没有让观众入戏）
    2. 电影感镜头是否存在（景别跳切 / 特写落点 / 运镜种类 ≥2）
    3. 对白是否模板感（有没有信息量、去 AI 腔）
    4. 构图是否单一（是否全是同一景别/同一机位）

设计边界：
  - 这是**审美门禁**，与 N14 合规门禁正交。两者都要跑。
  - 只查「回答存在 + 不是 N/A + 有实质内容（≥阈值字数）」，不判断回答得对不对。
  - 报告缺失 → 由 check_review_report.py 管；本门禁只对**已存在**的报告查内容。
  - 解析失败（找不到任何审片问题块）→ 硬错误，不可豁免。

输入：审片报告.md（含「## 审美验收」块，或直接含四个问题的小标题/行）

用法：
  python check_aesthetic.py 审片报告.md
  python check_aesthetic.py 审片报告.md --expect-shots 5
  python check_aesthetic.py 审片报告.md --require-evidence  # 质量门禁：回答须含镜号+具体手法
  python check_aesthetic.py 审片报告.md --legacy-ok   # 老项目只报不 FAIL

退出码：0 = PASS（四问都显式回答且非 N/A）；1 = FAIL。

--require-evidence（2026-12-04 加，opt-in）：从"填了就算"升级为"有证据才算"——
每题回答必须同时含至少一个镜号引用（S001/SC01/镜1 等）和一个具体手法词
（推轨/正反打/特写落点/J-cut/预警/侧光/负空间…），杜绝"很好看有电影感"这类空答骗门禁。
默认关闭以兼容老项目；新项目在 `--film-quality` 下开启。仍是合规检查，不判审美真假。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# 四个必答审美问题：键名 → 识别该问题的关键词
QUESTIONS: dict[str, tuple[str, ...]] = {
    "情绪开关": ("情绪开关", "入戏", "预警.*声音", "情绪.*触发", "共情", "情绪传递"),
    "电影感镜头": ("电影感", "景别.*跳切", "特写落点", "运镜.*种类", "镜头.*语言", "会动的剧照"),
    "对白模板感": ("对白", "台词", "模板感", "AI 腔", "信息量", "去模板"),
    "构图单一": ("构图", "景别.*单一", "机位.*单一", "画面重复", "视觉落点"),
}

# 视作"未回答"的占位值
PLACEHOLDER = re.compile(r"^\s*(N/?A|无|略|未|待补|TODO|无意见|没问题|OK|ok|同上)\s*[。.！!？?]?\s*$", re.I)

# --require-evidence：镜号引用 + 具体手法词（质量门禁的证据门槛，不判真假）
SHOT_REF = re.compile(r"(?:S|SC|镜|SHOT-?)\s*0?\d{1,3}|\b\d{1,3}\s*号镜", re.I)
CRAFT_TERMS = (
    "推轨", "推镜", "拉镜", "横移", "跟拍", "环绕", "手持", "固定", "正反打", "特写", "落点",
    "景别", "跳切", "J-cut", "L-cut", "剪切", "预警", "反应镜", "插入镜", "破水平", "轴线",
    "侧光", "顶光", "底光", "轮廓光", "逆光", "负空间", "前景遮挡", "色板", "shift", "色温",
    "拟音", "环境声", "留白", "呼吸", "慢半拍", "amping", "三分法", "浅景深", "长焦", "广角",
)


def find_block(text: str, keywords: tuple[str, ...]) -> str | None:
    """在报告里找命中某个问题的段落（从命中行到下一同级标题/空两行）。"""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not any(re.search(k, line, re.I) for k in keywords):
            continue
        # 收集该行到下一个 ## 标题之间的内容
        buf = [line]
        for nxt in lines[i + 1:]:
            if re.match(r"^#{1,3}\s", nxt):
                break
            buf.append(nxt)
        return "\n".join(buf).strip()
    return None


def answer_of(block: str) -> str:
    """取冒号后的回答正文；无冒号则取整块。"""
    m = re.search(r"[:：]\s*(.+)", block, re.S)
    body = m.group(1).strip() if m else block
    # 去掉纯标题行残留
    return body


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="N13 审美门禁：审片报告须显式回答四个审美问题")
    ap.add_argument("report", help="审片报告.md")
    ap.add_argument("--expect-shots", type=int, default=0, help="期望镜数（0=按实际）")
    ap.add_argument("--min-chars", type=int, default=8, help="每题回答最少实质字数（默认 8）")
    ap.add_argument("--require-evidence", action="store_true",
                    help="质量门禁：每题回答须含镜号引用 + 具体手法词（默认关闭，兼容老项目）")
    ap.add_argument("--legacy-ok", action="store_true", help="老项目只报 WARN 不 FAIL")
    args = ap.parse_args(argv)

    p = Path(args.report)
    if not p.exists():
        print(f"ERROR: 文件不存在: {p}")
        return 1
    text = p.read_text(encoding="utf-8")

    # 至少要命中一个问题块，否则视为解析失败（不是"空报告却 PASS"）
    found_any = any(find_block(text, kws) for kws in QUESTIONS.values())
    if not found_any:
        print("ERROR: 审片报告中未找到任何审美问题块（四个问题都没回答，解析失败不可豁免）")
        return 1

    print(f"审美门禁：{p.name}")
    errs: list[str] = []
    for q, kws in QUESTIONS.items():
        block = find_block(text, kws)
        if block is None:
            errs.append(f"{q}：未回答（报告找不到该问题）")
            print(f"  [缺失] {q}")
            continue
        ans = answer_of(block)
        if PLACEHOLDER.match(ans):
            errs.append(f"{q}：回答是占位符「{ans}」，未做审美判断")
            print(f"  [占位] {q} -> {ans}")
            continue
        # 实质字数（去掉标点/空白后）
        substantive = len(re.sub(r"[\s，。、；：,.;:！!？?（）()\[\]]", "", ans))
        if substantive < args.min_chars:
            errs.append(f"{q}：回答过短（{substantive} 字 < {args.min_chars}），未形成判断")
            print(f"  [过短] {q} -> {ans[:30]}")
            continue
        if args.require_evidence:
            ev_errs = []
            if not SHOT_REF.search(ans):
                ev_errs.append("缺镜号引用")
            if not any(t in ans for t in CRAFT_TERMS):
                ev_errs.append("缺具体手法词")
            if ev_errs:
                errs.append(f"{q}：证据不足（{'、'.join(ev_errs)}），空答不能过质量门禁")
                print(f"  [无证据] {q} -> {ans[:60]}")
                continue
        print(f"  [OK  ] {q} -> {ans[:60]}")

    print("=" * 60)
    print(f"四问：回答 {len(QUESTIONS) - len(errs)}/{len(QUESTIONS)}，问题 {len(errs)}")
    if args.legacy_ok and errs:
        print(f"WARN: 老项目豁免（--legacy-ok），{len(errs)} 项仅提示不阻断")
        return 0
    if errs:
        print("FAIL: 审美四问未显式回答（合规门禁≠审美门禁，见 工作流总手册 附录 D P2）")
        for e in errs:
            print("  - " + e)
        return 1
    print("PASS: 审美四问均已显式回答且非占位（情绪/电影感/对白/构图）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
