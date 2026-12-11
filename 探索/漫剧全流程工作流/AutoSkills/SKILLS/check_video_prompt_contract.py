#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""视频 prompt 契约自检门（fl2v/r2v 通用，视频提交导演台前）。

2026-12-10 明明知道相思苦 EP002 视频层试跑实战补：N12 六段式 prompt 直接喂导演台，
踩两坑——F73 六段式元描述（<Picture N> is the cast reference sheet / subject_definitions /
retention_analysis / fully_preserved）被当画面内容渲染，S006 第28帧把整张 CAST 四角色表画进画面；
F74 中文台词元指令（台词逐字为：「X」口型与台词逐字精准对齐）被当"要显示的文字"烧进画面。
修法在视频层适配（只取 detailed_description 段 + 台词转 Spoken dialogue + 禁烧字尾句），
不改 N12 已 PASS 源文档。本门把这两条适配契约前置成机器门，防下个项目直接把六段式源 prompt 喂导演台。

机器可查（读导出/构造后的视频 prompt——timeline JSON 或 api JSON 的 global_prompt/segment.prompt）：
  1. 六段式元描述标记残留 → FAIL：<Picture N>/<Subject N>/subject_definitions:/retention_analysis:/
     cast reference sheet/identity locked per panel/fully_preserved/summary:/overall_soundscape:/non_diegetic_music:
  2. 中文台词烧字指令残留 → FAIL：台词逐字为/口型与台词/字幕...烧
  3. 缺禁烧字尾句 → FAIL：无 no text/no watermark/subtitles burned into 任一表述（防 F74 烧字复发）
  4. detailed_description: 段名残留 → WARN（说明只取段但段名没剥干净，非画面内容）
  5. 有「」台词但缺 Spoken dialogue 英文表述 → WARN（可能烧字，留人工确认）

不可机检、留人工：模型自由生成的画面内文字（S101 手机韩文 UI 属 H3 文字弱点，剧情需要屏幕内容，
后期 UI 覆层解决，不锁黑屏）——脚本只拦「源 prompt 元描述/烧字指令」这类可机械判定的契约违反，
不冒充画面理解。

用法：
  python check_video_prompt_contract.py --timeline <timeline_*.json | api_*.json 路径,可多个/目录> \
      [--out <报告落点>]
  python check_video_prompt_contract.py --shot-file <单个 prompt 文本文件> [--out <落点>]
"""
import argparse
import json
import re
import sys
from pathlib import Path

# F73: N12 六段式元描述标记——导演台会当画面内容渲染，视频层必须剥干净
META_MARKERS = (
    re.compile(r"<Picture\s*\d+\s*>", re.I),
    re.compile(r"<Subject\s*\d+\s*>", re.I),
    re.compile(r"cast\s+reference\s+sheet", re.I),
    re.compile(r"identity\s+locked\s+per\s+panel", re.I),
    re.compile(r"fully_preserved", re.I),
    re.compile(r"(?m)^\s*subject_definitions\s*:", re.I),
    re.compile(r"(?m)^\s*retention_analysis\s*:", re.I),
    re.compile(r"(?m)^\s*summary\s*:", re.I),
    re.compile(r"(?m)^\s*overall_soundscape\s*:", re.I),
    re.compile(r"(?m)^\s*non_diegetic_music\s*:", re.I),
)
# F74: 中文台词元指令——会被当"要显示的文字"烧进画面
BURN_MARKERS = (
    re.compile(r"台词逐字为"),
    re.compile(r"口型与台词"),
    re.compile(r"字幕.{0,6}(烧|显示|呈现在画面)"),
)
# 禁烧字尾句（身后撑伞验证做法）：缺任一即视为防御缺失
NO_BURN_TOKENS = re.compile(
    r"no\s+text[,.]?\s*no\s+watermark|no\s+text|no\s+watermark|subtitles?\s+(?:are\s+)?(?:added\s+in\s+post|burned)",
    re.I)
# C12-b 强禁字尾句（2026-12-11）：verbatim 台词豁免条件——必须同时满足三锚，缺一不豁免
# ① spoken aloud（明确"说出来"而非"显示在画面"）② in Mandarin（语言锚）③ no on-screen text/captions（禁屏显）
# 注意：普通 NO_BURN_TOKENS（含 "no text"/"subtitles burned"）不足以豁免裸奔 verbatim，
# 否则旧的 F74 反例会被误放行——C12-b 要求的是更强的明示组合。
STRONG_NO_BURN = (
    re.compile(r"spoken\s+aloud", re.I),
    re.compile(r"in\s+mandarin", re.I),
    re.compile(r"no\s+on[- ]?screen\s+text|no\s+captions|no\s+burned[- ]in\s+words", re.I),
)
# Spoken dialogue 英文表述（F74 修复做法）
SPOKEN_TOKEN = re.compile(r"Spoken\s+dialogue", re.I)
# detailed_description 段名残留（只取段内容但段名没剥）
SEGNAME_TOKEN = re.compile(r"(?m)^\s*detailed_description\s*:", re.I)
# 中文台词引号「」
CN_QUOTE = re.compile(r"「[^」]+」")


def extract_prompts(obj, label="<root>"):
    """从 timeline JSON / api JSON / dict 递归抽出 (id, prompt_text) 列表。"""
    found = []

    def walk(o, path):
        if isinstance(o, dict):
            # api JSON：MiniMaxH3Director.inputs.global_prompt
            if isinstance(o.get("global_prompt"), str) and o["global_prompt"].strip():
                found.append((path + ".global_prompt", o["global_prompt"]))
            # timeline JSON：segments[].prompt / shots[].prompt
            for key in ("prompt", "globalPrompt"):
                if isinstance(o.get(key), str) and o[key].strip():
                    found.append((path + f".{key}", o[key]))
            for k, v in o.items():
                if k in ("global_prompt", "prompt", "globalPrompt"):
                    continue
                # timeline_data 有时是 JSON 字符串
                if k == "timeline_data" and isinstance(v, str):
                    try:
                        v = json.loads(v)
                    except (ValueError, TypeError):
                        pass
                walk(v, path + "." + str(k))
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{path}[{i}]")

    walk(obj, label)
    # 去重：同一段 prompt 可能在 global_prompt / segment.prompt / tl.global.prompt 多处重复
    seen, uniq = set(), []
    for pid, text in found:
        key = text.strip()
        if key not in seen:
            seen.add(key)
            uniq.append((pid, text))
    return uniq


def check_prompt(text):
    """单条视频 prompt -> 契约检查结果 dict。"""
    fails, warns = [], []
    for pat in META_MARKERS:
        m = pat.search(text)
        if m:
            fails.append(f"六段式元描述残留：{m.group(0)[:40]}")
    # C12-b：verbatim 台词（台词逐字为/口型与台词）+ 强禁字尾句三锚齐全 = 合法豁免。
    # 裸奔 verbatim（无强尾句）仍 FAIL——防 F74 烧字复发。
    strong_ok = all(p.search(text) for p in STRONG_NO_BURN)
    for pat in BURN_MARKERS:
        m = pat.search(text)
        if m and not strong_ok:
            fails.append(f"台词烧字元指令残留：{m.group(0)[:30]}（需 C12-b 强禁字尾句豁免）")
    if not NO_BURN_TOKENS.search(text):
        fails.append("缺禁烧字尾句（No text / no watermark / subtitles burned / added in post）")
    if strong_ok and any(p.search(text) for p in BURN_MARKERS):
        warns.append("C12-b 豁免生效：verbatim 台词 + 强禁字尾句，生成后必须 ASR 验普通话 + 逐帧复扫验无烧字")
    if SEGNAME_TOKEN.search(text):
        warns.append("detailed_description: 段名残留（应只取段内容）")
    if CN_QUOTE.search(text) and not SPOKEN_TOKEN.search(text):
        warns.append("含「」台词但缺 Spoken dialogue 表述（可能烧字，人工确认）")
    status = "FAIL" if fails else ("WARN" if warns else "PASS")
    return {"status": status, "reasons": fails + warns,
            "fails": fails, "warns": warns, "prompt_len": len(text)}


def main():
    ap = argparse.ArgumentParser(description="视频 prompt 契约自检门（F73/F74 前置，人工审核前提）")
    ap.add_argument("--timeline", nargs="*", help="timeline_*.json / api_*.json 路径，可传多个或目录")
    ap.add_argument("--shot-file", help="单个 prompt 文本文件（纯 prompt 内容）")
    ap.add_argument("--out", help="机器自检报告落点（目录）")
    a = ap.parse_args()

    items = []  # (id, text)
    if a.shot_file:
        p = Path(a.shot_file)
        if not p.exists():
            print(f"[错误] prompt 文件不存在：{p}", file=sys.stderr)
            return 2
        items.append((p.name, p.read_text(encoding="utf-8", errors="replace")))
    for raw in (a.timeline or []):
        p = Path(raw)
        files = sorted(p.glob("*.json")) if p.is_dir() else [p]
        for f in files:
            if not f.exists():
                print(f"[错误] 文件不存在：{f}", file=sys.stderr)
                return 2
            try:
                obj = json.loads(f.read_text(encoding="utf-8"))
            except Exception as e:
                print(f"[错误] JSON 解析失败 {f.name}：{e}", file=sys.stderr)
                return 2
            items.extend(extract_prompts(obj, f.name))

    if not items:
        print("[错误] 未提供可检查的 prompt（--timeline 或 --shot-file）——未检查不放行", file=sys.stderr)
        return 2

    rows = []
    for pid, text in items:
        r = check_prompt(text)
        r["id"] = pid
        rows.append(r)

    fails = [r for r in rows if r["status"] == "FAIL"]
    warns = [r for r in rows if r["status"] == "WARN"]
    status = "FAIL" if fails else ("WARN" if warns else "PASS")

    result = {
        "tool": "check_video_prompt_contract",
        "checked": len(rows),
        "pass": sum(1 for r in rows if r["status"] == "PASS"),
        "warn": len(warns), "fail": len(fails),
        "rules": {
            "meta_markers_FAIL": "N12 六段式元描述（<Picture>/<Subject>/subject_definitions/retention_analysis/cast reference sheet 等）",
            "burn_markers_FAIL": "中文台词烧字指令（台词逐字为/口型与台词）",
            "no_burn_tail_FAIL": "缺禁烧字尾句（No text/no watermark/subtitles burned/added in post）",
            "c12b_exemption": "verbatim 台词 + 强禁字尾句三锚（spoken aloud + in Mandarin + no on-screen text/captions）= 合法；生成后 ASR+逐帧复扫人工确认",
            "segname_WARN": "detailed_description: 段名残留",
            "spoken_WARN": "含「」台词但缺 Spoken dialogue 表述",
        },
        "rows": rows,
        "status": status,
    }
    if a.out:
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "_视频prompt契约机器自检.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for r in fails:
        for reason in r["fails"]:
            print(f"  FAIL {r['id']}: {reason}")
    for r in warns:
        for reason in r["warns"]:
            print(f"  WARN {r['id']}: {reason}")
    print(f"[汇总] {status} 检查{len(rows)}条 / PASS{result['pass']} / WARN{len(warns)} / FAIL{len(fails)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
