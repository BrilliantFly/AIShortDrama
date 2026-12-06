#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""外部环境路径有效性门禁（H7 防线，不改 vendor 原件）。

来源：r2v `paths.py` 的 `_warn` + `lru_cache` + 三处环境变量告警；fl2v 侧静默回退到
历史默认值，跨机通常不存在且不告警。本脚本在 AutoSkills 自有层做同一件事：
环境变量已设置但不是有效目录 → stderr 告警；关键变量缺失 → WARN，--strict 时 FAIL。

用法：
  python SKILLS/check_env_paths.py --report env_report.json
  python SKILLS/check_env_paths.py --strict   # 关键变量缺失即 FAIL
"""
import argparse
import json
import os
import sys
from pathlib import Path

KEY_VARS = ("COMFYUI_ROOT", "COMFYUI_INPUT", "COMFYUI_OUTPUT")
OPTIONAL_VARS = ("WORKFLOW_CARDS", "PROJECT_ROOT")


def warn(msg):
    """写 stderr，避免污染脚本 stdout 的结构化输出（与 r2v paths.py 同口径）。"""
    print(f"[paths 警告] {msg}", file=sys.stderr, flush=True)


def inspect(var, required):
    raw = os.environ.get(var)
    entry = {"env": var, "value": raw, "required": required}
    if raw is None:
        entry["status"] = "WARN" if required else "SKIP"
        entry["reason"] = "未设置"
        if required:
            warn(f"{var} 未设置；跨机时可能回退到不存在的历史路径")
    else:
        p = Path(raw).expanduser()
        if p.is_dir():
            entry["status"] = "PASS"
            entry["reason"] = "有效目录"
        else:
            entry["status"] = "WARN"
            entry["reason"] = "已设置但不是有效目录"
            warn(f"{var} 已设置但不是有效目录：{raw}")
    return entry


def run(args):
    rows = [inspect(v, True) for v in KEY_VARS] + [inspect(v, False) for v in OPTIONAL_VARS]
    # COMFYUI_INPUT/OUTPUT 未设置时可由 COMFYUI_ROOT 推导，不算缺失
    root = os.environ.get("COMFYUI_ROOT")
    root_dir = Path(root).expanduser() if root else None
    for row in rows:
        if row["env"] in ("COMFYUI_INPUT", "COMFYUI_OUTPUT") and row["status"] == "WARN" \
                and row["reason"] == "未设置" and root_dir and root_dir.is_dir():
            derived = root_dir / row["env"].split("_")[1].lower()
            row["status"] = "PASS"
            row["reason"] = f"由 COMFYUI_ROOT 推导：{derived}"
    counts = {k: sum(1 for r in rows if r["status"] == k) for k in ("PASS", "WARN", "FAIL", "SKIP")}
    status = "FAIL" if args.strict and counts["WARN"] else ("WARN" if counts["WARN"] else "PASS")
    report = {"tool": "check_env_paths", "status": status, "rows": rows, "summary": counts}
    Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
    print(f"环境路径：{status}  PASS {counts['PASS']} / WARN {counts['WARN']} / SKIP {counts['SKIP']}")
    print(f"报告：{args.report}")
    return 1 if status == "FAIL" else 0


def main():
    ap = argparse.ArgumentParser(description="外部环境路径有效性门禁")
    ap.add_argument("--report", default="env_report.json")
    ap.add_argument("--strict", action="store_true", help="关键变量缺失/无效即 FAIL（开工前建议启用）")
    return run(ap.parse_args())


if __name__ == "__main__":
    sys.exit(main())
