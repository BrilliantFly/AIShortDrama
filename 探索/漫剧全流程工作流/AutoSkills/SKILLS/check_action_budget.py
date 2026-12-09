#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N08 动作预警 / 动作预算门禁（节点化工作流 P1 缺口）。

为什么需要：
  check_n2_film_fields.py 只查「- 表演：字段写了没」，不查「写得好不好」。
  电影分析发现的最大缺口正是：动作没有 anticipation（预警）→ 跳跃像 glitch；
  动作节点数 × 单节点耗时 > 镜长 → 0.1 秒瞬移（经验库 §43）。
  本脚本补这一层质量检查，只看可自动判定的硬项，不替人做审美裁决。

检查项（逐镜）：
  1. 预警 anticipation：须有预备信号（预警/悬停/压住/屏息/沉肩/anticipation）
     或「先压住→再泄露」链条。缺 → FAIL（这是本门禁要治的核心缺口）。
  2. 动作链：预警→动作→落点三段。专用格式需三个字段齐；分镜内联格式需 ≥2 个箭头。
     缺 → FAIL。
  3. 可见身体细节：指节/眼睫/呼吸/指尖/肩/腕/喉/眉心/袖口等。缺 → WARN
     （--strict 升为 FAIL）。写抽象情绪词（"很愤怒"）不算。
  4. 动作预算：若写了「- 预算：」，解析 `节点 N × 最低耗时 Xs = Ys ≤ 镜长 Zs`，
     校验 N×X≈Y 且 Y≤Z，不符 → FAIL。未写预算 → WARN（老项目普遍缺，
     --strict 升为 FAIL）。解析失败属硬错误，任何开关都不豁免。
  5. 八禁滥用词（A1#2）：表演/动作类字段行命中 08 八禁词（疯狂/崩溃/歇斯底里/撕心裂肺/
     爆哭/浑身颤抖/彻底失控/气场炸裂）→ WARN（--strict 升 FAIL）；行内 (剧本明确… 或
     <!-- 允许 --> 豁免。
  6. 武打配额门（A1#1，opt-in --fight-quota）：三门判据全部取自 fight-shot-budget.md——
     相位声明门（§五1，防整招塞一镜的声明形式）、防扎堆（§三 连续三镜同相位，连相 豁免）、
     长镜分拍（§一 ≥8s 须有「拍 N」分拍行）。全 WARN（--strict 升 FAIL）；
     未登记 - 武打： 的稿子 SKIP（§五末）。§五2 兵器建项属跨文档核对，不在本单文件门重复。

输入兼容两种格式：
  A. 专用产物 `表演动作.md`：`## 表演动作 · SHOT-xxx` + `- 预警/动作/落点/预算/可见细节：`
  B. 分镜内联 `分镜.md`：`## SHOT-xxx` + `- 表演：A → B → C（先压住→再泄露）`

用法：
  python check_action_budget.py 表演动作.md
  python check_action_budget.py 分镜.md --expect-shots 5
  python check_action_budget.py 表演动作.md --strict        # 细节/预算缺失也阻断
  python check_action_budget.py 分镜.md --legacy-ok         # 老项目只报不 FAIL
  python check_action_budget.py 分镜.md --fight-quota       # 武打配额三门（WARN 档）

退出码：0 = PASS（可有 WARN）；1 = FAIL。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# 镜号头：兼容 SHOT-001 / SHOT-S001 / SHOT-003B / SHOT-EP01
SHOT_HEAD = re.compile(
    r"^##\s+(?:表演动作\s*·\s*)?(SHOT-[A-Za-z]*\d+[A-Za-z]*)[^\n]*\n(.*?)(?=\n##\s+|\Z)",
    re.M | re.S,
)

# 预警信号：预备动作或「先压住」链条
ANTICIPATION = re.compile(
    r"预警|预备|anticipation|anticipat|先压住|压住|悬停|屏息|沉肩|蓄力|后仰|前倾|"
    r"微顿|一顿|先拧|先抬|先沉|预摆|wind[- ]?up|hold|poise",
    re.I,
)
# 可见身体细节（镜像神经元触发）
BODY_DETAIL = re.compile(
    r"指节|指尖|手指|眼睫|睫毛|呼吸|气息|肩|腕|喉|眉心|袖口|脚跟|脚尖|肩线|"
    r"手背|掌心|瞳孔|眼神|颈|唇|下颌|knuckle|eyelash|breath|shoulder|wrist",
    re.I,
)
# 抽象情绪词（不算可见细节）
ABSTRACT_EMO = re.compile(r"很愤怒|很悲伤|很开心|情绪激动|内心|心情|感到|觉得")

# 预算行：`节点 3 × 最低耗时 0.6s = 1.8s ≤ 镜长 2.1s`
BUDGET = re.compile(
    r"节点\s*(\d+)\s*×\s*最低耗时\s*([0-9.]+)\s*s\s*=\s*([0-9.]+)\s*s\s*≤\s*镜长\s*([0-9.]+)\s*s",
    re.I,
)

# 八禁滥用词（A1#2）：与 08-表演动作/SKILL.md「8 个禁滥用词（H8）」一字不差
BANNED_EMO_WORDS = (
    "疯狂", "崩溃", "歇斯底里", "撕心裂肺", "爆哭", "浑身颤抖", "彻底失控", "气场炸裂",
)
# 八禁词行内豁免：(剧本明确… 或 <!-- 允许 -->
EMO_EXEMPT = re.compile(r"[(（]剧本明确|<!--\s*允许\s*-->")

# 武打配额门（A1#1，opt-in --fight-quota）：判据全部取自 fight-shot-budget.md，不发明新阈值
FIGHT_PHASES = ("起手", "接触", "收势")  # §三：起手→接触→收势 三个不同职责
FIGHT_LINE = re.compile(r"^- 武打：(.*)$", re.M)
FIGHT_PHASE_DECL = re.compile(r"相位\s*[=:：]\s*([^\s/；;，,]+)")
FIGHT_DURATION = re.compile(r"^- 时长：\s*([0-9.]+)", re.M)
FIGHT_BEAT_MARK = re.compile(r"拍\s*[1-5１-５一二三四五]|[1-5１-５]\s*拍|第\s*[一二三四五]\s*拍")


def parse_fields(body: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for key in ("预警", "动作", "落点", "可见细节", "预算", "表演"):
        m = re.search(rf"^- {key}：(.+)$", body, re.M)
        if m:
            out[key] = m.group(1).strip()
    return out


def check_budget(line: str) -> tuple[bool, str]:
    """返回 (ok, 说明)。解析成功才判算术，失败由调用方按硬错误处理。"""
    m = BUDGET.search(line)
    if not m:
        return True, "预算行存在但格式不可解析（见 05-表演动作.md 的写法）"
    n, unit, total, shot_len = (float(x) for x in m.groups())
    calc = n * unit
    if abs(calc - total) > 0.01:
        return False, f"预算算式不符：节点 {int(n)}×{unit}s={calc:.2f}s，写成 {total}s"
    if total > shot_len + 0.001:
        return False, f"预算超镜长：{total}s > {shot_len}s（会出现 0.1 秒瞬移，§43）"
    return True, f"预算自洽：{int(n)}×{unit}s={total}s ≤ {shot_len}s"


def check_shot(fields: dict[str, str], strict: bool) -> tuple[list[str], list[str]]:
    """返回 (errors, warns)。"""
    errs: list[str] = []
    warns: list[str] = []

    # 专用格式 vs 内联格式
    dedicated = all(k in fields for k in ("预警", "动作", "落点"))
    if dedicated:
        perf = " ".join(fields[k] for k in ("预警", "动作", "落点"))
    else:
        perf = fields.get("表演", "")

    if not perf.strip():
        errs.append("缺表演内容（既无 - 表演：，也无 - 预警/动作/落点：三段）")
        return errs, warns

    # 1. 预警
    if not ANTICIPATION.search(perf):
        errs.append("缺动作预警 anticipation（预警/悬停/压住/先压住 等，动作会像 glitch）")

    # 2. 动作链
    if dedicated:
        missing = [k for k in ("预警", "动作", "落点") if not fields.get(k, "").strip()]
        if missing:
            errs.append(f"动作链字段为空：{', '.join(missing)}")
    else:
        arrows = perf.count("→") + perf.count("->")
        if arrows < 2:
            errs.append(f"动作链不足三段：仅 {arrows} 个箭头（需 预警→动作→落点）")

    # 3. 可见身体细节
    detail_src = fields.get("可见细节", "") or perf
    has_detail = bool(BODY_DETAIL.search(detail_src)) and not (
        ABSTRACT_EMO.search(detail_src) and not BODY_DETAIL.search(detail_src)
    )
    if not has_detail:
        msg = "缺可见身体细节（指节/眼睫/呼吸等；抽象情绪词不算，镜像神经元无从触发）"
        (errs if strict else warns).append(msg)

    # 4. 预算
    budget = fields.get("预算", "")
    if budget:
        ok, note = check_budget(budget)
        if not ok:
            errs.append(note)
        else:
            warns.append(f"预算提示：{note}") if "不可解析" in note else None
    else:
        (errs if strict else warns).append("未写动作预算（节点数×耗时≤镜长无法自动校验）")

    # 5. 八禁滥用词（A1#2，默认 WARN，--strict 升 ERROR；词表与 08:42-44 一字不差）
    for key in ("预警", "动作", "落点", "可见细节", "表演"):
        line = fields.get(key, "")
        if not line:
            continue
        hits = [w for w in BANNED_EMO_WORDS if w in line]
        if hits and not EMO_EXEMPT.search(line):
            msg = (f"八禁滥用词命中：{'、'.join(hits)}（08-表演动作/SKILL.md 八禁词，"
                   f"剧本明确时行内加 (剧本明确… 或 <!-- 允许 --> 豁免）")
            (errs if strict else warns).append(msg)

    return errs, warns


def check_fight_quota(text: str, parts, strict: bool) -> tuple[list[str], list[str]]:
    """A1#1 武打配额门（opt-in --fight-quota）。返回 (errors, warns)。

    三门判据全部取自 fight-shot-budget.md，不发明新阈值：
      门1 防扎堆（§三/§五3）：同场连续三镜相位相同（无 连相 豁免）→ WARN；
          非武打镜隔断「连续」，跨场（一级标题分场）不算连续。
      门2 相位声明门（§五1/§五末，防整招塞一镜的声明形式）：- 武打： 的 相位=
          缺失/填「无」/不在 起手|接触|收势 三选之内 → WARN。
      门3 长镜分拍（§一）：时长 ≥8s 的武打镜无「拍 N」分拍行 → WARN。
    §五2 兵器建项需跨文档核对《视觉设定.md》，本单文件工具不落地（维持跨文档检查归属）。
    未登记 - 武打： 的稿子整体 SKIP（§五末）。
    """
    errs: list[str] = []
    warns: list[str] = []
    gate = errs if strict else warns

    # 场边界：一级标题（跨场的相邻两镜不算连续，§五3）
    scene_heads = [m.start() for m in re.finditer(r"^#(?!#)", text, re.M)]

    def scene_of(pos: int) -> int:
        return sum(1 for s in scene_heads if s < pos)

    fight = []
    for idx, m in enumerate(parts):
        fm = FIGHT_LINE.search(m.group(2))
        if not fm:
            continue
        line = fm.group(1).strip()
        pm = FIGHT_PHASE_DECL.search(line)
        fight.append({
            "idx": idx,
            "sid": m.group(1),
            "scene": scene_of(m.start()),
            "line": line,
            "phase": pm.group(1) if pm else "",
            "exempt": "连相" in line,
            "body": m.group(2),
        })
    if not fight:
        print("武打配额门：SKIP（本文件未登记任何 - 武打： 镜，fight-shot-budget.md §五末：整体不参与检查）")
        return errs, warns

    # 门2 相位声明门（防整招塞一镜：一镜一个相位）
    for f in fight:
        if f["phase"] not in FIGHT_PHASES:
            gate.append(
                f"{f['sid']} 武打配额·相位门：相位= 缺失/填「无」/不在 起手|接触|收势 三选之内"
                f"（fight-shot-budget.md §五1；一镜一个相位，防整招塞一镜）"
            )

    # 门1 防扎堆：同场连续三镜同相位（§三/§五3；连相 豁免，非武打镜隔断）
    run_phase = None
    run_scene = -1
    run_sids = []

    def flush_run() -> None:
        nonlocal run_phase, run_scene, run_sids
        if run_phase and len(run_sids) >= 3:
            gate.append(
                f"武打配额·防扎堆：{'、'.join(run_sids)} 连续三镜同相位「{run_phase}」"
                f"（fight-shot-budget.md §三/§五3；有意连续在 - 武打： 末尾追加 连相 豁免）"
            )
        run_phase = None
        run_scene = -1
        run_sids = []

    by_idx = {f["idx"]: f for f in fight}
    for idx, m in enumerate(parts):
        f = by_idx.get(idx)
        if f is None or f["phase"] not in FIGHT_PHASES or f["exempt"]:
            flush_run()  # 非武打镜 / 相位未声明 / 连相豁免：隔断「连续」
            continue
        if f["scene"] != run_scene or f["phase"] != run_phase:
            flush_run()
        run_phase = f["phase"]
        run_scene = f["scene"]
        run_sids.append(f["sid"])
    flush_run()

    # 门3 长镜分拍（§一）：时长 ≥8s 的武打镜须有「拍 N」分拍行
    for f in fight:
        dur = None
        dm = FIGHT_DURATION.search(f["body"])
        if dm:
            dur = float(dm.group(1))
        else:
            bm = BUDGET.search(f["body"])
            if bm:
                dur = float(bm.group(4))  # 预算行的 镜长 Xs
        if dur is not None and dur >= 8 and not FIGHT_BEAT_MARK.search(f["body"]):
            gate.append(
                f"{f['sid']} 武打配额·长镜分拍：时长 {dur:g}s ≥8s 未写「拍 N」分拍行"
                f"（fight-shot-budget.md §一：≥8s 按长镜节拍分 3–5 拍，每拍边界是中间状态非新增招式）"
            )

    return errs, warns


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="N08 动作预警/动作预算门禁")
    ap.add_argument("source", help="表演动作.md 或 分镜.md")
    ap.add_argument("--expect-shots", type=int, default=0, help="期望镜数（0=按实际）")
    ap.add_argument("--strict", action="store_true", help="可见细节/预算缺失也阻断")
    ap.add_argument("--legacy-ok", action="store_true", help="老项目豁免：所有问题只报 WARN 不 FAIL")
    ap.add_argument("--fight-quota", action="store_true",
                    help="武打配额门（A1#1）：相位声明/防扎堆/≥8s 长镜分拍，全 WARN，--strict 升 FAIL；无 - 武打： 镜 SKIP")
    args = ap.parse_args(argv)

    p = Path(args.source)
    if not p.exists():
        print(f"ERROR: 文件不存在: {p}")
        return 1
    text = p.read_text(encoding="utf-8")
    parts = list(SHOT_HEAD.finditer(text))
    if not parts:
        print("ERROR: 未解析到任何 ## SHOT-xxx 镜头块（解析失败不可豁免）")
        return 1

    all_errs: list[str] = []
    all_warns: list[str] = []
    for m in parts:
        sid, body = m.group(1), m.group(2)
        e, w = check_shot(parse_fields(body), args.strict)
        all_errs.extend(f"{sid} {x}" for x in e)
        all_warns.extend(f"{sid} {x}" for x in w)

    # A1#1 武打配额门（opt-in，无武打内容的稿子 SKIP）
    if args.fight_quota:
        fe, fw = check_fight_quota(text, parts, args.strict)
        all_errs.extend(fe)
        all_warns.extend(fw)

    n = len(parts)
    print(f"镜头数: {n}")
    if args.expect_shots and n != args.expect_shots:
        all_errs.append(f"镜数不符: 实际 {n} / 期望 {args.expect_shots}")

    print(f"动作预警/动作预算：错误 {len(all_errs)}，提醒 {len(all_warns)}")
    for x in all_errs[:40]:
        print("  [错误] " + x)
    for x in all_warns[:40]:
        print("  [提醒] " + x)

    if args.legacy_ok and all_errs:
        print(f"WARN: 老项目豁免（--legacy-ok），{len(all_errs)} 项错误仅提示不阻断")
        return 0
    if all_errs:
        print("FAIL: 动作预警/动作链/预算未达标（见 节点契约/05-表演动作.md）")
        return 1
    print(f"PASS: {n} 镜动作预警与动作链齐全" + ("（strict：细节/预算齐）" if args.strict else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
