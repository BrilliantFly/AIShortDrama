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


if __name__ == "__main__":
    unittest.main(verbosity=2)
