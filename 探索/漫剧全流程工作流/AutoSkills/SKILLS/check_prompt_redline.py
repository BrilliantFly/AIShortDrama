#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_prompt_redline.py — 提示词红线门禁（工作台语言泄漏 / 特效光误读 / 自包含）。

方法论来源：tudou-shotlist-builder《MINIMAX_H3_DIRECTORIAL_NATURAL_LANGUAGE》（工作台
语言防线 + 特异性测试）与 seedance-2.5-scene-director《风格与画面的硬约束》（特效光
误读防护）、super-director 铁律「人物不发光」。vendor/依赖 只作内化留档，
本脚本是自有独立实现，不 import 任何 vendor 参考件（2026-12-06 吸收）。

检查三类（对分镜.md 的提示词字段行）：
  E 类 ERROR（必须修，阻断）：
    1. 工作台语言泄漏——选项列表/流程语言/承接式表述漏进成片提示词：
       「A 或 B」式未做决定的镜头描述、承接上一段/保持同前/根据需要/延续前面/
       比上一版/在刚才基础上/下一条信息/待定/TBD/可选方案 等。
    2. 自包含破坏——显式依赖上下文的表述（模型逐镜独立生成，禁假设模型记得前文）。
  W 类 WARN（提示修，不阻断）：
    3. 特效光误读禁词——眼神光/红晕/气场/光晕 等不可见物理描述（改写为可见的
       肌肉收缩、皮肤反光点变化、布料位移）；人物不发光。
  W 类 WARN（出图链危险词根，F145/F132/F134 机检，2026-12-13）：
    6. lean 词根（起身弯腰语义源）/ 强先验否定句（cfg=1.0 下=概念注入）/
       「blank X with no characters」对冲式——改删概念或大写状态句。
  W 类 WARN（A1#7 看镜头防护，2026-12-09 吸收；默认不阻断，--strict 升 ERROR）：
    4. 直视镜头词——直视镜头/看向镜头/看着镜头/望向镜头/直接看镜头/
       look at camera/looking at camera（大小写不敏感）；同行或邻行含
       「理由：」或 `<!-- 允许 -->` 豁免则跳过（视线任务化，见 12-视频提示词）。
    5. 特效光禁词豁免通道（S6 第三轮，2026-12-09 吸收）：命中 GLOW 词的提示词行，
       同行/邻行含「理由：」声明即豁免跳过（叙事必需的身份线索光，登记义务写在
       条文里，脚本只查声明存在性；与直视镜头豁免同构）。

提示词字段识别：行首出现 提示词/视频提示词/prompt（--fields 自定义）即视为
提示词行；--all 扫全部非空行。

用法：
  python SKILLS/check_prompt_redline.py --plan 分镜.md
  python SKILLS/check_prompt_redline.py --plan 分镜.md --all
  python SKILLS/check_prompt_redline.py --plan 分镜.md --strict
  python SKILLS/check_prompt_redline.py --plan 分镜.md --legacy-ok
  python SKILLS/check_prompt_redline.py --csv shotlist.csv

退出码：0 = PASS（或仅 WARN）；1 = 有 ERROR。
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

# E1: 工作台语言 / 选项列表 / 未做决定
WORKBENCH_PATTERNS = (
    (re.compile(r"承接上一[段落]|延续上一[段落]?|延续前面|在刚才基础上|比上一[版段]"),
     "承接式表述（依赖上下文，模型逐镜独立生成会跑偏）"),
    (re.compile(r"保持同前|同前|同上|如前所述|参见上一镜"),
     "指代式表述（自包含破坏）"),
    (re.compile(r"根据需要|视情况|酌情|按需选择|任选|可选方案|二选一"),
     "未做决定的工作台语言"),
    (re.compile(r"下一条信息|下一个镜头切|在第一处关键动作上切"),
     "剪辑指令泄漏（剪辑端的事，不是提示词的事）"),
    (re.compile(r"待定|TBD|placeholder|占位"),
     "占位符泄漏"),
    # 「使用X或Y」式选项列表：抓「使用…或…（角度|景别|构图|画面|机位|视角）」
    (re.compile(r"使用.{1,24}或.{1,24}(?:角度|景别|构图|画面|机位|视角|主导)"),
     "选项列表（导演没做决定：或=两个答案都不是最终提示词）"),
)

# E2: 上下文依赖（英文工作台语常见残留）
CONTEXT_DEP_RE = re.compile(
    r"(?:same\s+as\s+(?:before|previous|above)|as\s+before|continues?\s+from|"
    r"carry\s+over|previous\s+(?:shot|scene|prompt)|see\s+above|as\s+above)",
    re.IGNORECASE)

# W: 特效光误读禁词（不可见物理描述）
GLOW_WORDS_RE = re.compile(r"眼神光|红晕|气场(?:全开)?|光晕|周身发光|发光的眼|能量光环")

# W: 原始风险词（送审拒稿风险，提示转译；仅提示词行内检查）
RISK_WORDS_RE = re.compile(r"流血|血迹斑斑|伤口|痛苦扭曲|惨死|断肢")

# W: 直视镜头词（A1#7 看镜头防护，2026-12-09 吸收）：视线须指向任务对象，
# 无叙事理由直视按穿帮处理。豁免：同行/邻行含「理由：」或 `<!-- 允许 -->`。
# 词表固定，不做正则花活。
LOOK_CAMERA_RE = re.compile(
    r"直视镜头|看向镜头|看着镜头|望向镜头|直接看镜头|look at camera|looking at camera",
    re.IGNORECASE)
LOOK_EXEMPT_RE = re.compile(r"理由：|理由:|<!--\s*允许\s*-->")

# W: Z-Image 出图链危险词根（F145/F132/F134/F149 教训机检，2026-12-13）。
#  ① lean 词根=起身弯腰语义源（F145 实测：S005/S012/S013 站立弯腰即其直接产物）；
#  ② 强先验否定句在 Z-Image cfg=1.0 下=概念注入（F134 实测：no adult/no teacher/
#     no blackboard 全部无效 6/6 出老师；正解=删概念或大写状态句，非否定）；
#  ③ 「blank X with no characters」式对冲无效（F132③：横幅乱码字先验太强）。
# 视频/出图提示词行都扫（WARN 不阻断）；装配器自动注入的尾句（no readable
# letters 等窄词表）不在命中范围。
DANGEROUS_ROOTS = (
    (re.compile(r"\blean(?:s|ed|ing)?\b", re.IGNORECASE),
     "lean 词根=起身弯腰语义源（F145）；改 stays seated upright, only her head turned slightly"),
    (re.compile(r"\b(?:no|without)\s+(?:adult|teacher|blackboard|standing|leaning)\b", re.IGNORECASE),
     "强先验否定句 cfg=1.0 下=概念注入（F132/F134 实测无效）；改删概念（plain empty white wall）或大写状态句（podium COMPLETELY EMPTY）。注：banner 不在黑名单——「plain empty white wall: no banner」是 F132③ 验证过的删概念正解"),
    (re.compile(r"blank\s+(?:banner|board|paper)\s+with\s+no", re.IGNORECASE),
     "「blank X with no characters」对冲无效（F132③）；直接删概念（plain empty white wall: no banner, no slogan）"),
)

# W: 特效光禁词豁免（S6 第三轮，2026-12-09 吸收）：叙事必需的身份线索光
# （仿生人瞳孔微光=身份识别、状态灯）须①登记进 05 特效清单七字段②写成可见
# 物理③带「理由：」声明，三条齐备才豁免；脚本只查「理由：」声明存在性，
# 理由是否成立留人工终审。与 LOOK_EXEMPT_RE 同构，不做正则花活。
GLOW_EXEMPT_RE = re.compile(r"理由：|理由:")

FIELD_RE_DEFAULT = r"(?:[-*]\s*)?(?:视频)?提示词\s*[：:]|prompt\s*[：:]"


def _iter_field_lines(lines: list[str], field_re: re.Pattern | None):
    """yield (lineno, text)——field_re 为 None 时等于全部行（--all 模式）。"""
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if field_re is None or field_re.search(stripped):
            yield i, stripped


def check_text(lines: list[str], field_re: re.Pattern | None) -> tuple[list, list]:
    errors, warns = [], []
    for lineno, text in _iter_field_lines(lines, field_re):
        for pat, label in WORKBENCH_PATTERNS:
            m = pat.search(text)
            if m:
                errors.append((lineno, f"E 工作台语言：{label}", m.group(0), text))
        m = CONTEXT_DEP_RE.search(text)
        if m:
            errors.append((lineno, "E 自包含破坏：英文承接式表述", m.group(0), text))
        m = GLOW_WORDS_RE.search(text)
        if m and not any(
                GLOW_EXEMPT_RE.search(lines[j])
                for j in (lineno - 2, lineno - 1, lineno) if 0 <= j < len(lines)):
            warns.append((lineno, "W 特效光误读禁词（改写为可见物理描写）", m.group(0), text))
        m = RISK_WORDS_RE.search(text)
        if m:
            warns.append((lineno, "W 风险词原始直写（按美学转译表降档）", m.group(0), text))
        # Z-Image 出图链危险词根（F145/F132/F134 机检，2026-12-13）：WARN 不阻断
        for pat, label in DANGEROUS_ROOTS:
            m = pat.search(text)
            if m:
                warns.append((lineno, f"W 出图链危险词根：{label}", m.group(0), text))
        # A1#7 看镜头防护：直视镜头须带叙事理由，同行/邻行豁免则跳过
        m = LOOK_CAMERA_RE.search(text)
        if m and not any(
                LOOK_EXEMPT_RE.search(lines[j])
                for j in (lineno - 2, lineno - 1, lineno) if 0 <= j < len(lines)):
            warns.append((lineno, "W 直视镜头无叙事理由（视线任务化：目光锁定任务对象）", m.group(0), text))
    return errors, warns


def load_md(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def load_csv(path: Path, columns: list[str]) -> list[str]:
    """把 csv 的指定列拼成伪行（lineno 用行号，便于定位）。"""
    out = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader, 2):
            for col in columns:
                val = (row.get(col) or "").strip()
                if val:
                    out.append(f"{col}: {val}")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="提示词红线门禁")
    ap.add_argument("--plan", help="分镜.md 路径")
    ap.add_argument("--csv", help="shotlist.csv 路径（配合 --columns）")
    ap.add_argument("--columns", nargs="*", default=["video_prompt", "提示词"],
                    help="csv 中要扫的列名")
    ap.add_argument("--fields", default=FIELD_RE_DEFAULT,
                    help="提示词字段行识别正则；--all 时忽略")
    ap.add_argument("--all", action="store_true", help="扫描全部非空行（默认只扫提示词字段行）")
    ap.add_argument("--strict", action="store_true",
                    help="WARN 升 ERROR（门禁降级通则，含直视镜头词 A1#7）")
    ap.add_argument("--legacy-ok", action="store_true",
                    help="老项目豁免：ERROR 仅提示不阻断（解析失败除外）")
    args = ap.parse_args(argv)

    if not args.plan and not args.csv:
        ap.error("需要 --plan 或 --csv 其一")
    field_re = None if args.all else re.compile(args.fields, re.IGNORECASE)

    if args.plan:
        lines = load_md(Path(args.plan))
    else:
        lines = load_csv(Path(args.csv), args.columns)

    errors, warns = check_text(lines, field_re)

    if args.strict and warns:
        errors.extend((lineno, f"[strict] {label}", hit, text)
                      for lineno, label, hit, text in warns)
        warns = []

    print(f"== 提示词红线门禁 ==  扫描行数 {len(lines)}")
    for lineno, label, hit, text in errors:
        print(f"  [ERROR] 行{lineno} {label}：「{hit}」｜{text[:60]}")
    for lineno, label, hit, text in warns:
        print(f"  [WARN ] 行{lineno} {label}：「{hit}」｜{text[:60]}")
    print(f"结果：ERROR {len(errors)} / WARN {len(warns)}")
    if args.legacy_ok and errors:
        print(f"WARN: 老项目豁免（--legacy-ok），{len(errors)} 项错误仅提示不阻断")
        errors = []
    if errors:
        print("修复方向：把选项改成单一决定；删承接式表述改为自包含重述；"
              "特效光禁词改写为可见物理描写（见 12-视频提示词 §提示词红线 lint）。")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
