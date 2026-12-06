#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对白声线计划硬校验（H8 防线，不改 vendor 原件）。

来源：r2v `prepare_project.py` 的 O-05 补丁——识别官方 `<d>[Lang]...</d>` 对白，
且「含对白但缺 PLAN-VOICE 映射」直接 ERROR。本脚本在 AutoSkills 自有层实现同一机械门。

用法：
  python SKILLS/check_dialogue_voice_plan.py --script 剧本.md --plan voice_map.json \
      --report voice_plan_gate.json
  python SKILLS/check_dialogue_voice_plan.py --prompts 视频提示词.md --plan voice_map.json --speaker 许棠

plan JSON 形如 {"许棠": {"voice": "...", "emotion": "..."}}；值为空的条目视为未定义。
"""
import argparse
import json
import re
import sys
from pathlib import Path

DIALOGUE_RE = re.compile(r"<d>(?:\[[^\]]+\])?(.+?)</d>", re.S)
SPEAKER_RE = re.compile(r"([^\n：:]{1,20})[：:]\s*<d>")


def extract(text, fallback_speaker):
    lines = text.splitlines()
    out = []
    for m in DIALOGUE_RE.finditer(text):
        line_start = text.rfind("\n", 0, m.start()) + 1
        line = lines[text[:line_start].count("\n")] if line_start < len(text) else ""
        sm = SPEAKER_RE.search(line[:m.start() - line_start + 4]) if line else None
        speaker = sm.group(1).strip() if sm else fallback_speaker
        out.append({"speaker": speaker, "text": m.group(1).strip()})
    return out


def run(args):
    text = Path(args.script or args.prompts).read_text(encoding="utf-8")
    dialogues = extract(text, args.speaker)
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8")) if args.plan else {}
    defined = {k for k, v in plan.items() if v}
    speakers = sorted({d["speaker"] for d in dialogues if d["speaker"]})
    missing = [s for s in speakers if s not in defined]
    if not dialogues:
        status = "SKIP"
        reason = "无 <d> 对白，声线计划门不适用"
    elif missing:
        status = "FAIL"
        reason = "含对白但缺 PLAN-VOICE 映射：" + "、".join(missing)
    else:
        status = "PASS"
        reason = f"{len(dialogues)} 句对白，{len(speakers)} 位说话人全部有 PLAN-VOICE"
    report = {"tool": "check_dialogue_voice_plan", "status": status, "reason": reason,
              "source": str(args.script or args.prompts), "plan": args.plan,
              "dialogue_count": len(dialogues), "speakers": speakers, "missing": missing}
    Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
    print(f"对白声线计划：{status}  对白 {len(dialogues)} 句 / 说话人 {len(speakers)} 位")
    if missing:
        print(f"  [错误] {reason}", file=sys.stderr)
    print(f"报告：{args.report}")
    return 1 if status == "FAIL" else 0


def main():
    ap = argparse.ArgumentParser(description="对白声线计划硬校验")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--script", help="剧本.md")
    g.add_argument("--prompts", help="视频提示词.md")
    ap.add_argument("--plan", help="voice_map.json：角色→PLAN-VOICE 映射")
    ap.add_argument("--speaker", help="无行内说话人时统一指定（如全文独白）")
    ap.add_argument("--report", default="voice_plan_gate.json")
    return run(ap.parse_args())


if __name__ == "__main__":
    sys.exit(main())
