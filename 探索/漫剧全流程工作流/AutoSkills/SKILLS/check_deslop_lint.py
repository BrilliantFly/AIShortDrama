#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_deslop_lint.py — 去 AI 味表达层门禁（机械套话强制清零 / 语义项只提示）。

方法论来源：vendor/参考SKILLS/oh-story-claudecode/story-deslop/scripts/check-ai-patterns.js
的「review_required(mechanical，强制清零或附理由) vs advisory(semantic，回语境判断)」
+ `.deslop-whitelist` 逐句字面片段豁免 + `<!-- 去味:跳过 -->` 显式豁免思想。
只取思想，不搬 JS 脚本；本脚本为自有独立实现，2026-12-09 吸收，
不 import、不复制任何 vendor 参考件。

与既有门禁分工（不重复、不越界）：
  check_prompt_redline.py —— 12-视频提示词层：工作台语言泄漏 / 特效光误读 /
    提示词自包含红线；本脚本不碰提示词红线。
  本脚本 —— 04-去 AI 味表达层：正文/台词文本的机械套话命中即 ERROR，
    语义类指标（连续三段同一句式开头、成语密度）只 WARN 不阻断。
  check_dialogue_voice_plan.py —— 声线映射，本脚本不碰。
  check_continuity_selfcheck.py —— 镜间连续性，本脚本不碰。

机检项：
  E1 review_required(ERROR)：内置 12 条典型 AI 套话词表，命中即 ERROR；
    豁免仅三途：同句 `<!-- 去味:ack 理由:非空 -->` / `--ack 非空理由` 全局理由 /
    `--whitelist` 文件中逐句字面片段命中（逐句豁免，不关整类检查）。
  W1 advisory(WARN)：连续三段同一句式开头；W2 成语密度偏高。只提示，不阻断。
  E0 FAIL-closed：文件不存在 / 空文件 → ERROR（退出 1）。
  `<!-- 去味:跳过 -->` 位于前 6 行时把 review_required 降为 advisory（不阻断，标豁免）。

用法：
  python SKILLS/check_deslop_lint.py --text 正文.md
  python SKILLS/check_deslop_lint.py --text 正文.md --whitelist .deslop-whitelist
  python SKILLS/check_deslop_lint.py --text 正文.md --ack "角色口头禅，保留"

退出码：0 = PASS（或仅 WARN）；1 = 有未豁免的 review_required / FAIL-closed。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# 本地内置小词表（12 条）：机械形态确定，命中即 review_required。
CLICHES = (
    "仿佛整个世界都静止了",
    "眼中闪过一丝复杂",
    "不由得倒吸一口凉气",
    "空气仿佛凝固了",
    "心猛地一沉",
    "嘴角勾起一抹不易察觉的笑",
    "眸色一暗",
    "指节泛白",
    "喉结轻轻滚动",
    "一切尽在不言中",
    "时间仿佛停住了",
    "这一切才刚刚开始",
)

# 语义类成语小表（只用于 advisory 密度提示）
IDIOMS = (
    "兴高采烈", "心花怒放", "目瞪口呆", "面如土色", "若无其事", "漫不经心",
    "小心翼翼", "意味深长", "不可思议", "怒发冲冠", "垂头丧气", "神采奕奕",
)

COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
ACK_MARKER_RE = re.compile(r"<!--\s*去味\s*[:：]\s*ack\s*理由\s*[:：]\s*(.*?)\s*-->", re.I)
SKIP_MARKER_RE = re.compile(r"<!--\s*去味\s*[:：]\s*跳过\s*-->", re.I)
SENT_END_RE = re.compile(r"[。！？!?；;]")
VISIBLE_RE = re.compile(r"[\s，。！？!?；;、：:「」『』“”‘’（）()《》\[\]【】—\-]+")


def load_whitelist(path: str | None) -> list[str]:
    if not path:
        return []
    p = Path(path)
    if not p.exists() or not p.is_file():
        return []
    out = []
    for line in p.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            out.append(s)
    return out


def sentences(text: str) -> list[tuple[int, str, str]]:
    """返回 [(行号, 正文片段, 含注释的原片段)]；注释等长遮蔽，不改变偏移。"""
    out: list[tuple[int, str, str]] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        masked = COMMENT_RE.sub(lambda m: " " * (m.end() - m.start()), line)
        start = 0
        for m in SENT_END_RE.finditer(masked):
            end = m.end()
            seg = masked[start:end]
            if seg.strip():
                out.append((lineno, seg, line[start:end]))
            start = end
        if masked[start:].strip():
            out.append((lineno, masked[start:], line[start:]))
    return out


def ack_reason(context: str) -> str:
    m = ACK_MARKER_RE.search(context)
    return m.group(1).strip() if m else ""


def paragraphs(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def check_advisory(text: str) -> list[str]:
    warns: list[str] = []
    paras = paragraphs(text)
    run = 1
    for i in range(1, len(paras)):
        a, b = VISIBLE_RE.sub("", paras[i - 1]), VISIBLE_RE.sub("", paras[i])
        if a[:3] and b[:3] and a[:3] == b[:3]:
            run += 1
        else:
            run = 1
        if run == 3:
            warns.append(f"W1 advisory：连续三段以同一句式开头「{b[:3]}」——"
                         "语义项，回语境判断，不阻断")
            break
    total = max(1, len(VISIBLE_RE.sub("", text)))
    idiom_hits = [w for w in IDIOMS if w in text]
    if len(idiom_hits) >= 3 and len(idiom_hits) / total * 1000 >= 8:
        warns.append(f"W2 advisory：成语密度偏高（{len(idiom_hits)} 处："
                     f"{'、'.join(idiom_hits)}）——回到具体画面，语义项不阻断")
    return warns


def check(text: str, whitelist: list[str], global_ack: str,
          skip_marker: bool) -> tuple[list[str], list[str], int]:
    errors: list[str] = []
    warns: list[str] = []
    hit_count = 0
    for lineno, seg, context in sentences(text):
        hits = [c for c in CLICHES if c in seg]
        if not hits:
            continue
        hit_count += len(hits)
        reason = ack_reason(context) or global_ack
        wl_hit = [w for w in whitelist if w and w in context]
        for c in hits:
            if reason:
                warns.append(f"W0 已豁免（ack 理由：{reason}）行{lineno}：「{c}」")
            elif wl_hit:
                warns.append(f"W0 已豁免（白名单字面片段：{wl_hit[0]}）行{lineno}：「{c}」")
            elif skip_marker:
                warns.append(f"W0 已豁免（去味:跳过）行{lineno}：「{c}」——降级为 advisory")
            else:
                errors.append(f"E1 review_required 行{lineno}：AI 套话「{c}」——"
                              "强制清零，或附理由 ack / 白名单逐句豁免")
    warns.extend(check_advisory(text))
    return errors, warns, hit_count


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="去 AI 味表达层门禁（机械套话 / 语义 advisory）")
    ap.add_argument("--text", required=True, help="待扫描文本 .md")
    ap.add_argument("--whitelist", help="字面片段白名单，一行一句，# 开头为注释")
    ap.add_argument("--ack", default="", help="全局 ack 理由（须非空才生效）")
    args = ap.parse_args(argv)

    path = Path(args.text)
    if not path.exists() or not path.is_file():
        print(f"FAIL: 文本文件不存在或不是普通文件：{path}")
        return 1
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    if not text.strip():
        print(f"FAIL: 文本文件为空，FAIL-closed：{path}")
        return 1

    head = "\n".join(text.splitlines()[:6])
    skip_marker = bool(SKIP_MARKER_RE.search(head))
    whitelist = load_whitelist(args.whitelist)
    errors, warns, hits = check(text, whitelist, (args.ack or "").strip(), skip_marker)

    print(f"== 去 AI 味表达层门禁 ==  套话命中 {hits} / "
          f"白名单 {len(whitelist)} / 跳过标记 {skip_marker}")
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
