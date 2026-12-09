#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N08 动作预警/动作预算门禁回归测试（check_action_budget.py）。

运行：python SKILLS/action_budget_tests.py（在工作流根目录执行）
无第三方依赖（unittest 标准库），不连 ComfyUI、不写方案文件。

覆盖点：
  1. 专用格式 / 分镜内联格式都能解析
  2. 核心缺口「缺预警」「动作链不足」必须能检出（反向验证）
  3. 预算算式错误、预算超镜长必须能检出
  4. 改对必须不再报（不得误报）
  5. 降级开关边界：可降的降（legacy-ok），不可降的不降（解析失败）
  6. strict 把细节/预算缺失升为阻断
  7. A1#2 八禁滥用词：命中 WARN / strict 升 ERROR / 行内豁免 / 干净稿不报
  8. A1#1 武打配额门（--fight-quota）：相位声明门 / 防扎堆 / 长镜分拍 / 无武打 SKIP
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, "check_action_budget.py")

_spec = importlib.util.spec_from_file_location("check_action_budget", TARGET)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)


def run_tool(text: str, *extra: str) -> tuple[int, str]:
    with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8",
                                     delete=False, newline="") as f:
        f.write(text)
        path = f.name
    try:
        old_argv = sys.argv
        sys.argv = ["check_action_budget.py", path] + list(extra)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                rc = _mod.main()
            except SystemExit as e:
                rc = e.code if isinstance(e.code, int) else 1
        return rc, buf.getvalue()
    finally:
        sys.argv = old_argv
        os.unlink(path)


def dedicated(anticip="预警：右腕悬停压住壶倾角（0.8s）",
              action="动作：指节微松酒线将落（1.2s）",
              land="落点：竹叶擦肩眼睫低垂（0.6s）",
              budget="预算：节点 3 × 最低耗时 0.6s = 1.8s ≤ 镜长 2.1s",
              detail="可见细节：指节 / 眼睫 / 呼吸"):
    lines = [f"## 表演动作 · SHOT-S001", ""]
    for x in (anticip, action, land, budget, detail):
        if x is not None:
            lines.append("- " + x)
    return "\n".join(lines) + "\n"


def inline(perf="右腕悬停压住壶倾角 → 指节微松酒线将落 → 竹叶擦肩眼睫低垂（先压住→再泄露）"):
    return "\n".join([
        "## SHOT-S001 竹林独酌", "",
        "- 镜号：S001",
        f"- 表演：{perf}",
    ]) + "\n"


class ActionBudgetTests(unittest.TestCase):

    def test_dedicated_full_pass(self):
        rc, out = run_tool(dedicated())
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS: 1 镜", out)

    def test_inline_real_format_pass(self):
        rc, out = run_tool(inline())
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS", out)

    def test_missing_anticipation_fails(self):
        # 只有动作+落点，无预警信号 —— 这是本门禁要治的核心缺口
        txt = dedicated(anticip="预警：右手直接出拳（0.3s）")  # 无预警词
        rc, out = run_tool(txt)
        self.assertEqual(rc, 1, out)
        self.assertIn("缺动作预警", out)

    def test_short_action_chain_fails(self):
        # 内联格式只有 1 个箭头（两段），不足三段
        txt = inline("手抬起 → 酒落下")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 1, out)
        self.assertIn("动作链不足三段", out)

    def test_budget_arithmetic_wrong_fails(self):
        txt = dedicated(budget="预算：节点 3 × 最低耗时 0.6s = 2.4s ≤ 镜长 2.1s")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 1, out)
        self.assertIn("预算算式不符", out)

    def test_budget_over_shot_length_fails(self):
        # §43 的 0.1 秒瞬移就是预算超镜长
        txt = dedicated(budget="预算：节点 4 × 最低耗时 0.6s = 2.4s ≤ 镜长 2.1s")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 1, out)
        self.assertIn("预算超镜长", out)

    def test_budget_consistent_pass(self):
        txt = dedicated(budget="预算：节点 3 × 最低耗时 0.6s = 1.8s ≤ 镜长 2.1s")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 0, out)

    def test_missing_detail_warn_by_default_fail_strict(self):
        # 三段正文也全无身体部位词，才算真缺细节
        txt = dedicated(
            anticip="预警：手臂悬停（0.8s）",
            action="动作：物件缓缓落下（1.2s）",
            land="落点：风声骤停（0.6s）",
            detail=None,
        )
        rc, out = run_tool(txt)
        self.assertEqual(rc, 0, out)  # 默认只提醒
        self.assertIn("缺可见身体细节", out)
        rc, out = run_tool(txt, "--strict")
        self.assertEqual(rc, 1, out)  # strict 升为阻断

    def test_missing_budget_warn_by_default_fail_strict(self):
        txt = dedicated(budget=None)
        rc, out = run_tool(txt)
        self.assertEqual(rc, 0, out)
        self.assertIn("未写动作预算", out)
        rc, out = run_tool(txt, "--strict")
        self.assertEqual(rc, 1, out)

    def test_parse_failure_never_exempt(self):
        # 没有任何 SHOT 块 → 解析失败，任何开关都不能豁免（防"什么都没查到却报 OK"）
        rc, out = run_tool("# 空文档，没有镜头\n\n- 表演：悬停 → 落下\n")
        self.assertEqual(rc, 1, out)
        self.assertIn("未解析到任何", out)
        rc, out = run_tool("# 空文档\n", "--legacy-ok")
        self.assertEqual(rc, 1, out)

    def test_legacy_ok_downgrades_errors(self):
        txt = dedicated(anticip="预警：直接出拳", action="动作：打出", land="落点：命中")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 1, out)
        rc, out = run_tool(txt, "--legacy-ok")
        self.assertEqual(rc, 0, out)
        self.assertIn("老项目豁免", out)

    def test_expect_shots_mismatch_fails(self):
        rc, out = run_tool(dedicated(), "--expect-shots", "5")
        self.assertEqual(rc, 1, out)
        self.assertIn("镜数不符", out)

    def test_abstract_emotion_not_counted_as_detail(self):
        # 只有抽象情绪词，无身体部位 → 不算法则触发
        txt = dedicated(detail="可见细节：很愤怒、情绪激动")
        rc, out = run_tool(txt, "--strict")
        self.assertEqual(rc, 1, out)
        self.assertIn("缺可见身体细节", out)


# ---------------------------------------------------------------------------
# A1#2 八禁滥用词 WARN + A1#1 武打配额门（追加用例，不删既有）
# ---------------------------------------------------------------------------

def fight_shot(sid, phase="起手", dur=None, beats=None, exempt=False,
               perf="右腕悬停压住 → 指节微松酒线将落 → 眼睫低垂（先压住→再泄露）"):
    """构造登记了 - 武打： 的镜头块（内联表演格式，基线各项只 WARN 不 FAIL）。"""
    lines = [f"## SHOT-{sid}", ""]
    if dur is not None:
        lines.append(f"- 时长：{dur}s")
    lines.append(f"- 表演：{perf}")
    wl = []
    if phase is not None:
        wl.append(f"相位={phase}")
    wl.append("兵器·短刀")
    if exempt:
        wl.append("连相")
    lines.append("- 武打：" + " ".join(wl))
    if beats:
        for i, b in enumerate(beats, 1):
            lines.append(f"  拍 {i}：{b}")
    return "\n".join(lines) + "\n"


def fight_doc(*shots):
    return "# 第一场 巷战\n\n" + "\n".join(shots)


class FightQuotaAndEmoWordTests(unittest.TestCase):
    # ---- A1#2 八禁滥用词（默认开启，词表与 08:42-44 一字不差）----

    def test_emo_word_hit_warns_by_default(self):
        txt = dedicated(action="动作：她彻底失控挥手（1.2s）")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 0, out)
        self.assertIn("八禁滥用词命中", out)
        self.assertIn("彻底失控", out)

    def test_emo_word_strict_elevates_to_error(self):
        txt = dedicated(action="动作：她歇斯底里挥手（1.2s）")
        rc, out = run_tool(txt, "--strict")
        self.assertEqual(rc, 1, out)
        self.assertIn("八禁滥用词命中", out)

    def test_emo_word_exempt_by_script_declaration(self):
        txt = dedicated(action="动作：崩溃怒吼（剧本明确写崩溃）（1.2s）")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 0, out)
        self.assertNotIn("八禁滥用词", out)

    def test_emo_word_exempt_by_html_comment(self):
        txt = dedicated(detail="可见细节：爆哭 <!-- 允许 -->")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 0, out)
        self.assertNotIn("八禁滥用词", out)

    def test_clean_doc_no_emo_report(self):
        rc, out = run_tool(dedicated())
        self.assertEqual(rc, 0, out)
        self.assertNotIn("八禁", out)

    # ---- A1#1 武打配额门（opt-in --fight-quota，全 WARN 档）----

    def test_fight_quota_skip_without_fight(self):
        rc, out = run_tool(dedicated(), "--fight-quota")
        self.assertEqual(rc, 0, out)
        self.assertIn("武打配额门：SKIP", out)
        self.assertNotIn("武打配额·", out)

    def test_fight_gate_phase_missing_warns(self):
        txt = fight_doc(fight_shot("S001", phase=None))
        rc, out = run_tool(txt, "--fight-quota")
        self.assertEqual(rc, 0, out)
        self.assertIn("武打配额·相位门", out)
        rc, out = run_tool(txt, "--fight-quota", "--strict")
        self.assertEqual(rc, 1, out)

    def test_fight_gate_phase_wu_rejected(self):
        # fight-shot-budget.md §五末：填「无」同样报
        txt = fight_doc(fight_shot("S001", phase="无"))
        rc, out = run_tool(txt, "--fight-quota")
        self.assertEqual(rc, 0, out)
        self.assertIn("武打配额·相位门", out)

    def test_fight_crowding_three_same_phase_warns(self):
        # 门1 防扎堆（§三）：同场连续三镜同相位
        txt = fight_doc(fight_shot("S001"), fight_shot("S002"), fight_shot("S003"))
        rc, out = run_tool(txt, "--fight-quota")
        self.assertEqual(rc, 0, out)
        self.assertIn("武打配额·防扎堆", out)
        rc, out = run_tool(txt, "--fight-quota", "--strict")
        self.assertEqual(rc, 1, out)

    def test_fight_crowding_lianxiang_exempt(self):
        # §三：- 武打： 末尾追加 连相，门放行
        txt = fight_doc(fight_shot("S001"), fight_shot("S002"),
                        fight_shot("S003", exempt=True))
        rc, out = run_tool(txt, "--fight-quota")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("武打配额·防扎堆", out)

    def test_fight_crowding_broken_by_non_fight_shot(self):
        plain = ("## SHOT-S009\n\n"
                 "- 表演：右腕悬停压住 → 指节微松酒线将落 → 眼睫低垂（先压住→再泄露）\n")
        txt = fight_doc(fight_shot("S001"), fight_shot("S002"), plain, fight_shot("S003"))
        rc, out = run_tool(txt, "--fight-quota")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("武打配额·防扎堆", out)

    def test_fight_long_shot_beats_missing_warns(self):
        # 门3 长镜分拍（§一）：≥8s 无「拍 N」分拍行
        txt = fight_doc(fight_shot("S001", dur=9))
        rc, out = run_tool(txt, "--fight-quota")
        self.assertEqual(rc, 0, out)
        self.assertIn("武打配额·长镜分拍", out)
        rc, out = run_tool(txt, "--fight-quota", "--strict")
        self.assertEqual(rc, 1, out)

    def test_fight_long_shot_with_beats_passes(self):
        txt = fight_doc(fight_shot("S001", dur=9,
                                   beats=["起手压住", "接触爆点", "收势余波"]))
        rc, out = run_tool(txt, "--fight-quota")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("武打配额·长镜分拍", out)

    def test_fight_short_shot_no_beat_requirement(self):
        txt = fight_doc(fight_shot("S001", dur=2.1))
        rc, out = run_tool(txt, "--fight-quota")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("武打配额·长镜分拍", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
