# -*- coding: utf-8 -*-
"""N2⑤ 电影感字段齐全门禁（公共经验库 §45 · 新项目可选）。

校验《分镜.md》逐镜是否含三项新增字段（正文行，不进诊断段）：
  1) `- 表演：`   情绪表演细节（草案层正式化，§45.3）
  2) `- 转场：`   转场类型（§45.4）
  3) `- 声音：`   已存在（原分镜即有）→ 本门禁校验其仍在
  4) `- 镜头功能：` 建立/推进/反应/强调/过渡/收束（§45.4）

设计要点：
- **老项目豁免**：本脚本由 run_quality_chain.py 的 `--film-fields` 开关控制；
  不给开关则整道门禁 SKIP（不改老项目行为）。给了开关才执行。
- 只查存在性与枚举合法性，不改文件、不动诊断段。
- 与 check_n2_skills.py 正交：后者查诊断段，本脚本查正文新增字段。

用法：
  python check_n2_film_fields.py 分镜.md [--expect-shots N]
  python check_n2_film_fields.py 分镜.md --legacy-ok   # 老项目只报告不 FAIL
"""
from __future__ import annotations
import argparse
import re
import sys
from pathlib import Path

REQUIRED = ["表演", "转场", "声音", "镜头功能"]
FUNC_OK = {"建立", "推进", "反应", "强调", "过渡", "收束"}
TRANS_OK = {"硬切", "叠化", "动作剪辑点", "合法省略"}


def main() -> int:
    ap = argparse.ArgumentParser(description="N2⑤ 电影感字段齐全门禁")
    ap.add_argument("storyboard", help="分镜.md 路径")
    ap.add_argument("--expect-shots", type=int, default=0, help="期望镜数（0=按实际）")
    ap.add_argument("--legacy-ok", action="store_true",
                    help="老项目豁免：缺字段只报 WARN 不 FAIL（退出码仍 0）")
    args = ap.parse_args()

    p = Path(args.storyboard)
    if not p.exists():
        print(f"ERROR: 文件不存在: {p}")
        return 1
    text = p.read_text(encoding="utf-8")

    # 按 ## SHOT-xxx 切块
    # 镜号前缀兼容：SHOT-001 / SHOT-S001 / SHOT-EP01 / SHOT-003B
    # （仓库里三种编号格式都在用，见 §39；\d+ 会漏掉带字母前缀的）
    parts = list(re.finditer(r"^## (SHOT-[A-Za-z]*\d+[A-Za-z]*)[^\n]*\n(.*?)(?=\n## SHOT-|\Z)", text, re.M | re.S))
    if not parts:
        print("ERROR: 未解析到任何 ## SHOT-xxx 镜头块")
        return 1

    errors = []
    warns = []
    for m in parts:
        sid, body = m.group(1), m.group(2)
        for field in REQUIRED:
            hit = re.search(rf"^- {re.escape(field)}：", body, re.M)
            if not hit:
                errors.append(f"{sid} 缺字段 - {field}：")
        # 镜头功能枚举合法性
        fm = re.search(r"^- 镜头功能：(.+)$", body, re.M)
        if fm:
            val = fm.group(1).strip()
            if not any(f in val for f in FUNC_OK):
                warns.append(f"{sid} 镜头功能值不在枚举内: {val}")
        # 转场枚举合法性
        tm = re.search(r"^- 转场：(.+)$", body, re.M)
        if tm:
            val = tm.group(1).strip()
            if not any(t in val for t in TRANS_OK):
                warns.append(f"{sid} 转场值不在枚举内: {val}")

    n = len(parts)
    print(f"镜头数: {n}")
    if args.expect_shots and n != args.expect_shots:
        errors.append(f"镜数不符: 实际 {n} / 期望 {args.expect_shots}")

    if errors:
        print(f"字段缺失/错误: {len(errors)} 项")
        for e in errors[:40]:
            print("  " + e)
        if args.legacy_ok:
            print("WARN: 老项目豁免（--legacy-ok），以上仅提示不阻断")
            return 0
        print("FAIL: 新项目必须补齐三项字段（见公共经验库 §45）")
        return 1

    for w in warns:
        print("  WARN: " + w)
    print(f"PASS: {n} 镜三项字段齐全（表演/转场/声音/镜头功能）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
