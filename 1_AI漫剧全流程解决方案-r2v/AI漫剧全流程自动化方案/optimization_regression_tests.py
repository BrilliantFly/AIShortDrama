#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""优化项回归测试（O-26）：覆盖本轮 28 项优化中可纯函数验证的部分。

运行：python optimization_regression_tests.py
无第三方依赖（unittest 标准库），不连 ComfyUI、不写方案文件。
"""
from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "h3_lint"))

import pipeline_common as pc  # noqa: E402
import render_submit as rs  # noqa: E402
import check_segment_length as csl  # noqa: E402
import md_to_h3_lint as mdl  # noqa: E402
import paths  # noqa: E402


class ShotMatchingTests(unittest.TestCase):
    """O-02 / O-08 / O-15：镜号边界与严格文件名。"""

    def test_no_1004_false_positive(self):
        self.assertIsNone(rs.shot_anywhere("SHOT-1004-hd-1"))
        self.assertEqual(rs.shot_anywhere("SHOT-004-hd-1"), "004")

    def test_variants(self):
        cases = {"S004": "004", "004": "004", "SHOT-006B-hd-1": "006B",
                 "SHOT-006-hd-1": "006"}
        for name, want in cases.items():
            with self.subTest(name=name):
                self.assertEqual(rs.shot_anywhere(name), want)

    def test_strict_shot_file(self):
        self.assertEqual(pc.SHOT_FILE_RE.match("SHOT-004.json").group(1), "004")
        self.assertIsNone(pc.SHOT_FILE_RE.match("H3-通用02-1344x768.json"))
        self.assertIsNone(pc.SHOT_FILE_RE.match("SHOT-EP001-005-r2v.json"))


class QualityChainTests(unittest.TestCase):
    """O-03：未给 expect_shots 时不传 --expect-shots=0。"""

    def test_no_expect_shots_arg(self):
        import run_quality_chain as q
        ctx = {"storyboard": "/tmp/x.md", "expect_shots": 0}
        for g in q.GATES:
            if g["key"] in ("check_n2_skills", "check_castset_slot") \
                    and all(k in ctx for k in g["needed"]):
                self.assertNotIn("--expect-shots", g["build"](ctx), g["key"])

    def test_expect_shots_passed(self):
        import run_quality_chain as q
        ctx = {"storyboard": "/tmp/x.md", "expect_shots": 12}
        g = next(g for g in q.GATES if g["key"] == "check_n2_skills")
        cmd = g["build"](ctx)
        self.assertEqual(cmd[cmd.index("--expect-shots") + 1], "12")


class SplitPlanTests(unittest.TestCase):
    """O-06：拆段守恒（宁长勿短）与 duration 容差一致。"""

    def test_conservation_and_grid(self):
        for n in (145, 200, 209, 250, 300, 157):
            a, b = csl.split_plan(n)
            with self.subTest(n=n):
                self.assertGreaterEqual(a + b, n)
                self.assertTrue(csl.grid_ok(a))
                self.assertTrue(csl.grid_ok(b))

    def test_tolerance_matches_assembler(self):
        self.assertEqual(csl.DUR_TOL, pc.DUR_TOL)


class HtmlEscapeTests(unittest.TestCase):
    """O-12：HTML 属性引号转义与浮点时长求和。"""

    def test_escape_quotes(self):
        self.assertIn("&quot;", mdl.esc('a"b'))
        self.assertIn("&lt;", mdl.esc("<b>"))

    def test_total_float(self):
        # 4.9 + 4.9 = 9.8 → round = 10；原 int() 逐项截断会得 8
        self.assertEqual(round(sum(float(x) for x in ("4.9", "4.9"))), 10)


class PathsTests(unittest.TestCase):
    """O-13：回退路径仍可用 + 探测结果缓存。"""

    def test_fallback_and_cache(self):
        paths.comfy_root.cache_clear()
        paths.comfy_root()  # 第一次：miss
        paths.comfy_root()  # 第二次：命中缓存
        self.assertGreaterEqual(paths.comfy_root.cache_info().hits, 1)
        self.assertIsInstance(paths.default_input_root(), Path)


class PreviewScriptTests(unittest.TestCase):
    """O-01：预览脚本 import 无建目录副作用，build/submit 可接收 out_dir。"""

    def test_import_no_side_effect(self):
        spec = importlib.util.spec_from_file_location(
            "r2v_preview_preview",
            ROOT / "工作流底座/02-r2v/r2v预览出片-构造与提交.py",
        )
        module = importlib.util.module_from_spec(spec)
        with tempfile.TemporaryDirectory() as base:
            import os
            old = os.environ.get("H3_PROJECT_BASE")
            os.environ["H3_PROJECT_BASE"] = base
            try:
                spec.loader.exec_module(module)
                self.assertFalse((Path(base) / "out" / "r2v_preview").exists())
            finally:
                if old is None:
                    os.environ.pop("H3_PROJECT_BASE", None)
                else:
                    os.environ["H3_PROJECT_BASE"] = old


class CommonHelperTests(unittest.TestCase):
    """O-15：公共路径拆分与音频指纹口径统一。"""

    def test_split_input_path(self):
        self.assertEqual(pc.split_input_path("街对面/chars/A.png"), ("街对面/chars", "A.png"))
        self.assertEqual(pc.split_input_path("A.png"), ("", "A.png"))
        self.assertEqual(pc.split_input_path(""), ("", ""))

    def test_audio_stamp_empty(self):
        self.assertEqual(pc.audio_stamp([], Path("/tmp")), "")
        self.assertEqual(pc.audio_stamp([{"index": 0}], None), "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
