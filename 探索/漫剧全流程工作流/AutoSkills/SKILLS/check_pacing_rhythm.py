#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_pacing_rhythm.py — 叙事节奏/呼吸门（镜均时长·镜数预算·短镜簇·硬切率）。

缘起：EP002 成片「每个分镜都很匆忙，感觉不到故事叙事感」复盘（经验库
`7_经验库/工作流优化经验库.md` §83 F84）。根因在下游执行层
（70 镜/176.8s=2.53s/镜 + 全硬切），不在剧本。本门把可机械判定的叙事密度项前置，
与 `check_beat_grid`（音乐卡点对齐）正交：本门管「叙事呼吸」，那门管「踩拍」。

纪律：
- 阈值是**参考值不是固定比例**——默认 WARN，创作者按段落情绪目标定档；--strict 才升 ERROR。
- 门只算时长/镜数/切点算术，**不判「叙事感」**；表演节拍词、beat 三镜结构、成片抽段叙事感留人工签核。
- FAIL-closed：文件缺失 / 无任何可解析时长 / 输入格式无法识别 → ERROR 退出 1。

输入（四选一）：
  --plan 剪辑单.md   `## CUT-NN` 段内 `- 时长：Xs` / `- 入点:` `- 出点:` / `- 转场：`
  --md   分镜.md     `- 时长：Xs`（镜边界：`- 镜号` / `SHOT-` / `## SHOT` / `N.`）
  --csv  shotlist.csv duration/duration_sec/duration_s/时长/秒数 列，或 length_frames 列（按 --fps 换算，兜底）（无转场字段 → 硬切率 SKIP）
  --json timeline.json segments[].duration / shots[].duration / duration_sec / 时长 字段

检查项：
  E0 FAIL-closed：文件缺失 / 无有效镜 / 格式无法识别 → ERROR
  W1 镜均时长 < --min-avg（默认 3.0s）→ WARN（叙事镜偏碎）
  W2 镜数 > --max-shots（默认 = 总时长 ÷ --min-avg 向下取整；可显式覆盖）→ WARN
  W3 短镜簇：连续 --cluster-n（默认 5）个镜时长 < --short（默认 2.0s）→ WARN
  W4 硬切率 > --max-hardcut（默认 0.9）→ WARN（仅当存在转场声明时计算；无声明 SKIP）
  --strict：W1–W4 升 ERROR。豁免词「蒙太奇段」跳过 W1/W3；E0 永不豁免。

用法：
  python SKILLS/check_pacing_rhythm.py --plan 剪辑单.md
  python SKILLS/check_pacing_rhythm.py --md 分镜.md --min-avg 4.0 --strict
  python SKILLS/check_pacing_rhythm.py --csv shotlist.csv --short 1.5
  python SKILLS/check_pacing_rhythm.py --json timeline_001.json --json timeline_002.json

退出码：0 = PASS/WARN/SKIP；1 = ERROR / FAIL-closed。
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path

# 镜边界
CUT_HEAD_RE = re.compile(r"^##\s+CUT(?:[-_ ][^\s]+)?(?:\s+.*)?$", re.IGNORECASE)
SHOT_HEAD_RE = re.compile(
    r"^(?:[-*]\s*)?(?:镜号\s*[:：]?\s*\S+|SHOT-\s*\d+|\d+[.、]\s*(?:\*\*)?\S+|##\s*SHOT)"
)
FIELD_RE = re.compile(r"^\s*[-*+]\s*(.*?)\s*[：:]\s*(.*)$")
DUR_RE = re.compile(r"([\d.]+)\s*(?:s|秒|S)?")
IN_RE = re.compile(r"入点\s*[:：]\s*([\d.]+)")
OUT_RE = re.compile(r"出点\s*[:：]\s*([\d.]+)")
TRANS_RE = re.compile(r"转场")
# 非硬切手法（出现即视为「有转场」，不计入硬切）。
# 2026-12-11 补：动作匹配/视线匹配/J-cut 声桥是剪辑连续性的合法非硬切手法，
# 只认 dissolve 会把本仓库分镜的 match cut/声桥误判成硬切（F84 复盘时实测硬切率虚高到 0.97）。
SOFT_CUT_RE = re.compile(
    r"dissolve|xfade|叠化|划像|wipe|匹配剪辑|match\s*cut|淡入|淡出|fade|遮罩|whip\s*pan"
    r"|动作匹配|视线匹配|视线揭示|声桥|J[- ]?cut|L[- ]?cut|声音宣告|声音蒙太奇"
    r"|cut[- ]?on[- ]?action|动作接动作",
    re.IGNORECASE)

EXEMPT_WORD = "蒙太奇段"


class ParseError(Exception):
    """输入解析失败：FAIL-closed，不降级 WARN。"""


def _duration_from(value: str) -> float | None:
    m = DUR_RE.search(value or "")
    if not m:
        return None
    try:
        v = float(m.group(1))
    except ValueError:
        return None
    return v if v > 0 else None


def parse_plan(lines: list[str]) -> list[dict]:
    """剪辑单：## CUT-NN 段的 时长/转场。"""
    shots, cur = [], None
    for i, line in enumerate(lines, 1):
        if CUT_HEAD_RE.match(line.strip()):
            cur = {"lineno": i, "head": line.strip()[:32], "duration": None,
                   "transition": None, "exempt": False, "_in": None, "_out": None}
            shots.append(cur)
            continue
        if cur is None:
            continue
        if EXEMPT_WORD in line:
            cur["exempt"] = True
        m = FIELD_RE.match(line)
        if not m:
            continue
        label, value = m.group(1).strip(), m.group(2).strip()
        if re.match(r"^时长$", label) and cur["duration"] is None:
            cur["duration"] = _duration_from(value)
        if TRANS_RE.search(label):
            cur["transition"] = value
        # 入点/出点跨行累积；两者齐备且无时长行时推导
        a, b = IN_RE.search(line), OUT_RE.search(line)
        if a:
            try:
                cur["_in"] = float(a.group(1))
            except ValueError:
                pass
        if b:
            try:
                cur["_out"] = float(b.group(1))
            except ValueError:
                pass
        if cur["duration"] is None and cur["_in"] is not None and cur["_out"] is not None:
            d = cur["_out"] - cur["_in"]
            if d > 0:
                cur["duration"] = round(d, 3)
    return shots


def parse_md(lines: list[str]) -> list[dict]:
    """分镜：- 镜号/SHOT- 边界 + - 时长："""
    shots, cur = [], None
    for i, line in enumerate(lines, 1):
        s = line.strip()
        if SHOT_HEAD_RE.match(s):
            cur = {"lineno": i, "head": s[:32], "duration": None,
                   "transition": None, "exempt": EXEMPT_WORD in s}
            shots.append(cur)
            continue
        if cur is None:
            continue
        if EXEMPT_WORD in line:
            cur["exempt"] = True
        m = FIELD_RE.match(line)
        if not m:
            continue
        label, value = m.group(1).strip(), m.group(2).strip()
        if re.match(r"^时长$", label) and cur["duration"] is None:
            cur["duration"] = _duration_from(value)
        elif TRANS_RE.search(label) and cur["transition"] is None:
            cur["transition"] = value
    return shots


def parse_csv(path: Path, fps: float = 24.0) -> list[dict]:
    """产线 shotlist 兼容：duration_sec（H3/本仓库实际字段）/length_frames（帧数兜底）。

    优先级：显式秒数字段 > length_frames÷fps。字段缺失不臆造时长，留给 E0 FAIL-closed。
    """
    shots = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        for i, row in enumerate(csv.DictReader(f), 2):
            dur = None
            for key in ("duration", "duration_sec", "duration_s", "时长", "秒数"):
                if (row.get(key) or "").strip():
                    dur = _duration_from(row[key])
                    if dur is not None:
                        break
            # 兜底：产线 shotlist 只有 length_frames 时按 fps 换算
            if dur is None and (row.get("length_frames") or "").strip():
                try:
                    frames = float(str(row["length_frames"]).strip())
                    if frames > 0 and fps > 0:
                        dur = round(frames / fps, 3)
                except ValueError:
                    pass
            blob = " ".join(str(v) for v in row.values())
            trans = next((str(v) for k, v in row.items()
                          if k and re.search(r"转场|transition", k, re.I) and str(v).strip()), None)
            if dur is not None:
                shots.append({"lineno": i, "head": f"csv行{i}", "duration": dur,
                              "transition": trans, "exempt": EXEMPT_WORD in blob})
    return shots


def parse_json(paths: list[str]) -> list[dict]:
    shots = []
    for p in paths:
        try:
            obj = json.loads(Path(p).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise ParseError(f"JSON 读取/解析失败 {p}: {e}")

        def walk(o):
            if isinstance(o, dict):
                dur = None
                for key in ("duration", "时长", "duration_s", "seconds"):
                    if key in o:
                        dur = _duration_from(str(o[key]))
                        if dur is not None:
                            break
                if dur is not None:
                    blob = json.dumps(o, ensure_ascii=False)
                    trans = next((str(v) for k, v in o.items()
                                  if re.search(r"转场|transition", str(k), re.I)), None)
                    shots.append({"lineno": len(shots) + 1,
                                  "head": str(o.get("id") or o.get("shot") or o.get("name") or "seg")[:24],
                                  "duration": dur, "transition": trans,
                                  "exempt": EXEMPT_WORD in blob})
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)

        walk(obj)
    return shots


def check(shots: list[dict], min_avg: float, max_shots: int | None, cluster_n: int,
          short: float, max_hardcut: float, strict: bool) -> tuple[list, list, list, dict]:
    errors, warns, skips = [], [], []
    valid = [s for s in shots if s["duration"] is not None]
    if not valid:
        raise ParseError("没有任何可解析的镜时长（检查输入格式或时长字段）")

    # 豁免镜从 W1/W3 统计中剔除（蒙太奇段快剪是合法句法），W2/W4 仍按全部有效镜算
    paced = [s for s in valid if not s["exempt"]]
    total = sum(s["duration"] for s in valid)
    avg = total / len(valid)
    hardcode = None
    if any(s["transition"] is not None for s in valid):
        soft = sum(1 for s in valid if s["transition"] and SOFT_CUT_RE.search(s["transition"]))
        hardrate = 1.0 - soft / len(valid)
        hardcode = hardrate

    def add(code: str, msg: str, where: str = "") -> None:
        line = f"{code} {where}｜{msg}" if where else f"{code} {msg}"
        (errors if strict else warns).append(line)

    if paced:
        paced_avg = sum(s["duration"] for s in paced) / len(paced)
        if paced_avg < min_avg:
            add("W1", f"镜均 {paced_avg:.2f}s < 下限 {min_avg:.2f}s（叙事镜偏碎，检查生成时长分档/剪辑取舍）")
    cap = max_shots if max_shots is not None else math.floor(total / min_avg)
    if len(valid) > cap:
        add("W2", f"镜数 {len(valid)} > 预算上限 {cap}（{total:.1f}s ÷ {min_avg:.1f}s）——按 beat 三镜结构合并冗余镜")
    # W3 短镜簇（剔除豁免镜后按序列游长）
    run, cluster_hit = 0, False
    for s in paced:
        if s["duration"] < short:
            run += 1
            if run >= cluster_n:
                cluster_hit = True
                break
        else:
            run = 0
    if cluster_hit:
        add("W3", f"连续 ≥{cluster_n} 个镜 < {short:.1f}s——给一个呼吸点（反应镜 hold/空镜落点/cut-on-action）")
    if hardcode is None:
        skips.append("W4 硬切率：无转场声明，SKIP（不凭空判硬切）")
    elif hardcode > max_hardcut:
        add("W4", f"硬切率 {hardcode:.0%} > 上限 {max_hardcut:.0%}——补转场/呼吸点（蒙太奇段可豁免）")

    stats = {
        "镜数": len(valid), "总时长": round(total, 2), "镜均": round(avg, 2),
        "镜数预算上限": cap, "硬切率": (f"{hardcode:.0%}" if hardcode is not None else "SKIP"),
        "豁免镜数": len(valid) - len(paced),
    }
    return errors, warns, skips, stats


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="叙事节奏/呼吸门（镜均·镜数·短镜簇·硬切率）")
    ap.add_argument("--plan", help="剪辑单.md")
    ap.add_argument("--md", help="分镜.md")
    ap.add_argument("--csv", help="shotlist.csv")
    ap.add_argument("--json", action="append", default=[], help="timeline JSON（可多个）")
    ap.add_argument("--min-avg", type=float, default=3.0, help="镜均下限秒数（默认 3.0）")
    ap.add_argument("--max-shots", type=int, default=None, help="镜数上限（默认总时长÷--min-avg）")
    ap.add_argument("--cluster-n", type=int, default=5, help="短镜簇连续个数（默认 5）")
    ap.add_argument("--short", type=float, default=2.0, help="短镜阈值秒数（默认 2.0）")
    ap.add_argument("--max-hardcut", type=float, default=0.9, help="硬切率上限（默认 0.9）")
    ap.add_argument("--fps", type=float, default=24.0, help="length_frames 兜底换算帧率（默认 24）")
    ap.add_argument("--strict", action="store_true", help="W1–W4 升 ERROR")
    args = ap.parse_args(argv)

    inputs = sum(bool(x) for x in (args.plan, args.md, args.csv, args.json))
    if inputs == 0:
        ap.error("需要 --plan / --md / --csv / --json 其一")
    if inputs > 1:
        ap.error("输入互斥：一次只给一种（--json 可多个）")

    try:
        if args.plan:
            shots = parse_plan(Path(args.plan).read_text(encoding="utf-8").splitlines())
        elif args.md:
            shots = parse_md(Path(args.md).read_text(encoding="utf-8").splitlines())
        elif args.csv:
            shots = parse_csv(Path(args.csv), args.fps)
        else:
            shots = parse_json(args.json)
    except (OSError, ParseError) as e:
        print(f"[ERROR] E0 FAIL-closed：{e}")
        return 1

    try:
        errors, warns, skips, stats = check(
            shots, args.min_avg, args.max_shots, args.cluster_n,
            args.short, args.max_hardcut, args.strict)
    except ParseError as e:
        print(f"[ERROR] E0 FAIL-closed：{e}")
        return 1

    print("== 叙事节奏/呼吸门 ==")
    print("  " + " · ".join(f"{k}={v}" for k, v in stats.items()))
    for line in errors:
        print(f"  [ERROR] {line}")
    for line in warns:
        print(f"  [WARN ] {line}")
    for line in skips:
        print(f"  [SKIP ] {line}")
    print(f"结果：ERROR {len(errors)} / WARN {len(warns)} / SKIP {len(skips)}")
    if errors:
        print("修复方向：镜均/短镜簇按 12 层生成时长分档（对白 4–6s/情绪 5–8s/动作 3–5s）与 14 层呼吸点重剪；"
              "阈值是参考值，按段落情绪目标定档。")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
