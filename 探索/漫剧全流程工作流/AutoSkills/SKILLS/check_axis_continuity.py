#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_axis_continuity.py — 轴线连续性门禁（视线/运动方向跨镜反转检查）。

方法论来源：seedance-director《分镜构图与轴线设计》（vendor/参考SKILLS 只作阅读参考，
本脚本是自有独立实现，不 import 任何 vendor 参考件；2026-12-06 吸收）。

与 vendor `check_blocking.py` 的分工（不重复）：
  check_blocking 逐镜查站位契约格式/缺项/占用冲突/位置左右互换/切镜继承；
  本脚本查**跨镜序列的方向连续性**——同一角色相邻两镜的视线方向（facing）
  反转、运动方向反转，且无合法越轴通道。二者互补，都过才算轴线干净。

轴线三类（识别对象）：
  对话轴线（谁↔谁）、动作轴线（运动方向）、视线轴线（facing 方向）。

越轴四违（本脚本机械拦截前两类）：
  1. 视线方向冲突：同组同场景同机位角度下，同角色 facing LEFT↔RIGHT 反转
  2. 运动方向反转：相邻两镜描述里同角色「from the left/right」进入/移动方向相反
  （位置左右互换与切镜继承由 check_blocking 负责；无过渡直接反打在两脚本下都拦）

合法越轴四通道（豁免词，出现在本镜或上镜的 summary/detailed_description 即放行）：
  中性镜过渡（空镜/道具特写/背影/insert）、动作过渡（转身 turns）、
  视线过渡（转头）、摄影机运动过渡（环绕 orbit/arc/骑轴 cross-axis）。

可选 --ladder：连续 ≥3 镜同景别 → WARN（景别从 detailed_description 开头归一）。

用法：
  python SKILLS/check_axis_continuity.py --csv shotlist.csv
  python SKILLS/check_axis_continuity.py --csv shotlist.csv --ladder

退出码：0 = PASS；1 = 有 ERROR（WARN 不阻断）。
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

BLOCKING_ITEM_RE = re.compile(
    r"(?P<name>[^;]+?)\s+frame\s+(?P<horiz>LEFT|RIGHT|CENTER)\s+"
    r"(?P<depth>foreground|midground|background)"
    r"(?:\s+facing\s+(?P<facing>LEFT|RIGHT|CAMERA|AWAY))?"
    r"(?:\s+anchor\s+(?P<anchor>[A-Za-z0-9_\u4e00-\u9fff]+))?"
    r"(?:\s+angle\s+(?P<angle>FRONT|PROFILE|BACK|OTS|HIGH|LOW))?",
    re.IGNORECASE,
)

EXEMPT_RE = re.compile(
    r"骑轴|中性镜|切出|空镜|转身|转头|环绕|绕行|弧线|insert|cutaway|neutral|"
    r"turns?\s+(?:a?round|around|to face)|orbits?|arcs?|cross[- ]axis|walks?\s+around",
    re.IGNORECASE,
)

MOTION_DIR_RE = re.compile(
    r"(?:enters?|walks?|steps?|moves?|crosses?)\s+(?:in\s+)?from\s+the\s+"
    r"(?P<dir>left|right)", re.IGNORECASE)

SIZE_BUCKETS = (
    (re.compile(r"extreme\s+(?:wide|long)\s+shot|\bews\b", re.I), "EWS"),
    (re.compile(r"(?:wide|long)\s+shot|full\s+shot|\bws\b|\bls\b", re.I), "WS/LS"),
    (re.compile(r"medium[- ]wide|medium\s+full|medium\s+shot|\bmls\b|\bms\b(?!\S*close)", re.I), "MW/MS"),
    (re.compile(r"medium\s+close(?:-?up)?|\bmcu\b", re.I), "MCU"),
    (re.compile(r"(?:medium\s+)?close[- ]?up|\bcu\b", re.I), "CU"),
    (re.compile(r"extreme\s+close[- ]?up|\becu\b", re.I), "ECU"),
)


def parse_blocking(text: str | None) -> list[dict]:
    if not text:
        return []
    out = []
    for chunk in re.split(r"[;\n；]+", text):
        m = BLOCKING_ITEM_RE.search(chunk)
        if m:
            out.append({
                "name": m.group("name").strip(),
                "horiz": m.group("horiz").upper(),
                "facing": (m.group("facing") or "").upper(),
                "angle": (m.group("angle") or "").upper(),
            })
    return out


def size_of(desc: str) -> str:
    for pat, tag in SIZE_BUCKETS:
        if pat.search(desc[:220]):
            return tag
    return ""


def check_axis(rows: list[dict]) -> tuple[list[str], list[str]]:
    """同组 + 同场景板内相邻镜：视线反转 / 运动方向反转。"""
    errs: list[str] = []
    warns: list[str] = []
    groups: dict[tuple[str, str], list[dict]] = {}
    for r in rows:
        plate = (r.get("ref_scene_plate") or "").replace("\\", "/").strip() or \
                (r.get("continuity_group") or "").strip()
        groups.setdefault((r.get("continuity_group") or "", plate), []).append(r)

    for (group, plate), items in groups.items():
        prev: dict[str, dict] = {}   # name -> {"facing","angle","motion","sid","desc"}
        for r in items:
            sid = (r.get("shot_id") or "").strip()
            desc = f"{r.get('summary') or ''} {r.get('detailed_description') or ''}"
            exempt = bool(EXEMPT_RE.search(desc))
            cur: dict[str, dict] = {}
            for b in parse_blocking(r.get("blocking")):
                cur[b["name"]] = b
            for name, b in cur.items():
                p = prev.get(name)
                if p:
                    same_angle = (not p["angle"] or not b["angle"]) or p["angle"] == b["angle"]
                    # 视线轴线：facing 反转
                    if (same_angle and p["facing"] and b["facing"]
                            and {p["facing"], b["facing"]} == {"LEFT", "RIGHT"}):
                        if exempt or p.get("exempt"):
                            warns.append(
                                f"{sid}: {name} 视线方向 {p['facing']}→{b['facing']}（已声明越轴通道）")
                        else:
                            errs.append(
                                f"{sid}: {name} 视线方向从 {p['facing']} 反转为 {b['facing']}"
                                f"（组 {group}）——视线轴线冲突，无合法越轴通道")
                    # 动作轴线：运动方向反转
                    pm, cm = p["motion"], re.search(MOTION_DIR_RE, desc)
                    if same_angle and pm and cm and pm != cm.group("dir").lower():
                        if exempt or p.get("exempt"):
                            warns.append(
                                f"{sid}: {name} 运动方向 {pm}→{cm.group('dir').lower()}（已声明越轴通道）")
                        else:
                            errs.append(
                                f"{sid}: {name} 运动方向从 {pm} 反转为 {cm.group('dir').lower()}"
                                f"（组 {group}）——动作轴线冲突，无合法越轴通道")
                m = re.search(MOTION_DIR_RE, desc)
                prev[name] = {
                    "facing": b["facing"], "angle": b["angle"],
                    "motion": m.group("dir").lower() if m else "",
                    "exempt": exempt, "sid": sid,
                }
    return errs, warns


def check_ladder(rows: list[dict]) -> list[str]:
    """连续 ≥3 镜同景别 → WARN。"""
    warns: list[str] = []
    run_tag, run_start, run_len = "", "", 0
    for r in rows:
        sid = (r.get("shot_id") or "").strip()
        tag = size_of(r.get("detailed_description") or "")
        if not tag:
            run_tag, run_len = "", 0
            continue
        if tag == run_tag:
            run_len += 1
        else:
            if run_tag and run_len >= 3:
                warns.append(f"{run_start} 起 {run_len} 镜连续同景别 {run_tag}——缺景别推进")
            run_tag, run_start, run_len = tag, sid, 1
    if run_tag and run_len >= 3:
        warns.append(f"{run_start} 起 {run_len} 镜连续同景别 {run_tag}——缺景别推进")
    return warns


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="轴线连续性门禁（视线/运动方向反转）")
    ap.add_argument("--csv", required=True, help="shotlist.csv（需 blocking 列）")
    ap.add_argument("--ladder", action="store_true", help="附加连续同景别检查（WARN）")
    a = ap.parse_args(argv)

    p = Path(a.csv)
    if not p.exists():
        print("FAIL: 文件不存在:", p)
        return 1
    with p.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    errs, warns = check_axis(rows)
    if a.ladder:
        warns += check_ladder(rows)

    print(f"=== 轴线连续性检查：{len(rows)} 镜 ===")
    for w in warns:
        print("WARN:", w)
    if errs:
        for e in errs:
            print("ERROR:", e)
        print(f"FAIL {len(errs)} 项")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
