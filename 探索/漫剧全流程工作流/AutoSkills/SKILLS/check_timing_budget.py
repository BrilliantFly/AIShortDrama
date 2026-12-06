#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_timing_budget.py — 台词估时/字数预算门禁（语速公式 + 三档字数 + 40 硬顶）。

方法论来源：tudou-shotlist-builder《MINIMAX_H3_TIMING_ENGINEERING》（估时公式/切分
优先级）与《MINIMAX_H3_LONG_SCRIPT_UNITS》（10/12/15 三档字数 + 40 硬顶 + 降额），
以及 super-director《声音系统》（中文语速 3.5–4 字/秒、单镜台词 12 字不切镜即崩）。
vendor/参考SKILLS 只作阅读参考，本脚本是自有独立实现，不 import 任何 vendor
参考件（2026-12-06 吸收）。

输入：分镜.md 或 shotlist.csv。逐镜解析：
  - 时长字段：`- 时长：Xs` / `时长(X)s` / csv `duration` 列
  - 台词字段：`- 台词：「...」` / `- 对白：「...」` / csv `dialogue` 列（引号内为可听文本）

检查：
  E1 语速估时超镜长：可听汉字数 ÷ 语速 > 镜长（+容差）→ ERROR
  E2 字数硬顶：可听汉字数 > --max-chars（默认 40）→ ERROR
  W1 三档字数偏移：10s=16–24 / 12s=20–30 / 15s=26–36，超出该档区间 → WARN
     （时长非 10/12/15 时按语速档内插，仍只 WARN）
  W2 降额提醒：台词行含 迟疑/哽咽/爆发/哭/喘 等标记时，有效上限再降 20% → WARN
  可选 --require-timecode：台词镜未写开口时码（如 `第X.Xs开口` / `开口@Xs`）→ WARN
  （镜内时码三窗：只给镜头时码不给开口时码，模型会把台词拖到镜尾）

用法：
  python SKILLS/check_timing_budget.py --plan 分镜.md
  python SKILLS/check_timing_budget.py --plan 分镜.md --rate 3.0 --tolerance 0.8
  python SKILLS/check_timing_budget.py --csv shotlist.csv

退出码：0 = PASS（WARN 不阻断）；1 = 有 ERROR。
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
import unicodedata
from pathlib import Path

DUR_RE = re.compile(r"时长\s*[：:（(]\s*([\d.]+)\s*(?:s|秒|S)?")
QUOTE_RE = re.compile(r"[「“\"']([^」”\"']+)[」”\"']")
SPOKEN_RE = re.compile(r"[-*]\s*(?:台词|对白|口播|旁白)\s*[：:](.*)")
OPEN_TIMECODE_RE = re.compile(r"(?:开口|说)[@\u79d2]?|开口\s*[:@]?\s*[\d.]+s?|第\s*[\d.]+\s*s\s*开口|开口@\d")

SLOW_MARKERS_RE = re.compile(r"迟疑|哽咽|爆发|哭|喘|嘶哑|颤抖|虚弱")
# 三档字数区间：(秒数下界, 秒数上界, 区间下, 区间上)
TIERS = ((9.5, 10.5, 16, 24), (11.5, 12.5, 20, 30), (14.5, 15.5, 26, 36))


def audible_chars(text: str) -> int:
    """可听汉字/假名/字母/数字数——标点与空白不计。"""
    n = 0
    for ch in text:
        cat = unicodedata.category(ch)
        if cat.startswith(("P", "Z", "C", "S")):
            continue
        if ch.isascii() and not (ch.isalpha() or ch.isdigit()):
            continue
        n += 1
    return n


def parse_shots(lines: list[str]) -> list[dict]:
    """极简分镜解析：以 `- 镜号` / `SHOT-` / `## ` 开头视作镜边界。"""
    shots: list[dict] = []
    cur: dict | None = None
    shot_head = re.compile(r"^(?:[-*]\s*)?(?:镜号|SHOT-|\d+\.\s*\*\*|##\s*SHOT)")
    for i, line in enumerate(lines, 1):
        s = line.strip()
        if shot_head.match(s):
            cur = {"lineno": i, "head": s, "duration": None, "dialogues": []}
            shots.append(cur)
            continue
        if cur is None:
            continue
        m = DUR_RE.search(s)
        if m and cur["duration"] is None:
            try:
                cur["duration"] = float(m.group(1))
            except ValueError:
                pass
        if SPOKEN_RE.match(s):
            for q in QUOTE_RE.findall(s):
                cur["dialogues"].append((i, q))
    return shots


def load_csv(path: Path) -> list[dict]:
    shots = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        for i, row in enumerate(csv.DictReader(f), 2):
            dur = None
            for key in ("duration", "时长", "duration_s", "秒数"):
                v = (row.get(key) or "").strip()
                if v:
                    try:
                        dur = float(re.sub(r"[^\d.]", "", v))
                        break
                    except ValueError:
                        pass
            dl = []
            for key in ("dialogue", "台词", "dialogue_line", "口播"):
                v = (row.get(key) or "").strip()
                if v:
                    for q in QUOTE_RE.findall(v) or [v]:
                        dl.append((i, q))
            if dur is not None or dl:
                shots.append({"lineno": i, "head": f"csv行{i}", "duration": dur,
                              "dialogues": dl})
    return shots


def check(shots: list[dict], rate: float, tol: float, max_chars: int,
          require_timecode: bool) -> tuple[list, list]:
    errors, warns = [], []
    for shot in shots:
        if not shot["dialogues"]:
            continue
        chars = sum(audible_chars(q) for _, q in shot["dialogues"])
        dur = shot["duration"]
        where = f"行{shot['lineno']} {shot['head'][:28]}"
        if chars > max_chars:
            errors.append((where, f"E2 字数硬顶：{chars} 字 > {max_chars}（硬顶）"))
        if dur is not None:
            need = chars / rate
            if need > dur + tol:
                errors.append((where,
                               f"E1 语速超长：{chars} 字 ÷ {rate} ≈ {need:.1f}s > 镜长 {dur:g}s（容差 {tol}s）——"
                               f"切镜或删词（切分优先级五级见 06 层）"))
            for lo, hi, c_lo, c_hi in TIERS:
                if lo <= dur <= hi and not (c_lo <= chars <= c_hi):
                    warns.append((where, f"W1 {dur:g}s 档建议 {c_lo}–{c_hi} 字，实际 {chars} 字"))
        slow = any(SLOW_MARKERS_RE.search(q) for _, q in shot["dialogues"])
        if slow and chars > max_chars * 0.8:
            warns.append((where, f"W2 迟疑/哽咽/爆发类台词 {chars} 字，建议上限再降 20%（≤{int(max_chars*0.8)}）"))
        if require_timecode:
            full = " ".join(q for _, q in shot["dialogues"])
            if not OPEN_TIMECODE_RE.search(full):
                warns.append((where, "W3 未写开口时码（镜内时码三窗：pre-line/开口秒数/余波）"))
    return errors, warns


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="台词估时/字数预算门禁")
    ap.add_argument("--plan", help="分镜.md 路径")
    ap.add_argument("--csv", help="shotlist.csv 路径")
    ap.add_argument("--rate", type=float, default=4.25,
                    help="语速 字/秒（普通对白 4.25；慢速旁白/压抑独白 3.0）")
    ap.add_argument("--tolerance", type=float, default=0.5, help="估时容差秒数")
    ap.add_argument("--max-chars", type=int, default=40, help="单镜台词硬顶")
    ap.add_argument("--require-timecode", action="store_true",
                    help="台词镜未写开口时码时 WARN")
    args = ap.parse_args(argv)

    if not args.plan and not args.csv:
        ap.error("需要 --plan 或 --csv 其一")

    if args.plan:
        shots = parse_shots(Path(args.plan).read_text(encoding="utf-8").splitlines())
    else:
        shots = load_csv(Path(args.csv))

    spoken = [s for s in shots if s["dialogues"]]
    errors, warns = check(shots, args.rate, args.tolerance, args.max_chars,
                          args.require_timecode)

    print(f"== 台词估时门禁 ==  镜 {len(shots)} / 含台词镜 {len(spoken)}  "
          f"(rate={args.rate} 字/s, tol={args.tolerance}s, hard={args.max_chars})")
    for where, msg in errors:
        print(f"  [ERROR] {where}｜{msg}")
    for where, msg in warns:
        print(f"  [WARN ] {where}｜{msg}")
    print(f"结果：ERROR {len(errors)} / WARN {len(warns)}")
    if errors:
        print("修复方向：按切分优先级五级找切点，或删词到档位内；字数预算与语速验证都须通过。")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
