#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N15 光影门禁回归测试（check_lighting.py）。

运行：python SKILLS/lighting_tests.py（在工作流根目录执行）
覆盖：三字段齐全 PASS、缺字段 FAIL、解析失败不可豁免、emotion-link WARN/strict、
      色板占比校验、legacy 降级、
      光源实体 opt-in（--require-light-source）WARN/通过/未传开关零影响/strict/豁免。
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
TARGET = os.path.join(HERE, "check_lighting.py")
_spec = importlib.util.spec_from_file_location("check_lighting", TARGET)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)


def run_tool(text: str, *extra: str) -> tuple[int, str]:
    with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8",
                                     delete=False, newline="") as f:
        f.write(text)
        path = f.name
    try:
        old_argv = sys.argv
        sys.argv = ["check_lighting.py", path] + list(extra)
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


FULL = """# 分镜

## SHOT-S001 竹林独酌
- 光线：侧光 + 冷 5000K，依据 L2-表演:S001 压抑情绪
- 构图：主体偏左，前方竹叶做前景遮挡
- 色彩情绪：低饱和冷蓝灰 90% + 暖金 10%，依据 L2-表演:S001 情绪

## SHOT-S002 转折
- beat类型：转折
- 光线：顶光压下来，情绪从压抑转暴怒
- 构图：破水平斜角
- 色彩情绪：冷蓝灰 60% + 暖金 40% shift
"""


class LightingTests(unittest.TestCase):

    def test_full_pass(self):
        rc, out = run_tool(FULL)
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS:", out)

    def test_missing_field_fails(self):
        txt = FULL.replace("- 色彩情绪：低饱和冷蓝灰 90% + 暖金 10%，依据 L2-表演:S001 情绪\n", "")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 1, out)
        self.assertIn("缺 - 色彩情绪", out)

    def test_parse_failure_never_exempt(self):
        rc, out = run_tool("# 只有骨架\n- 镜号：S001\n", "--legacy-ok")
        self.assertEqual(rc, 1, out)
        self.assertIn("解析失败不可豁免", out)

    def test_emotion_link_warn_then_strict_fail(self):
        txt = FULL.replace("依据 L2-表演:S001 压抑情绪", "自然光")
        txt = txt.replace("，依据 L2-表演:S001 情绪", "")
        rc, out = run_tool(txt, "--require-emotion-link")
        self.assertEqual(rc, 0, out)  # WARN 不 FAIL
        self.assertIn("提醒", out)
        rc, out = run_tool(txt, "--require-emotion-link", "--strict")
        self.assertEqual(rc, 1, out)  # strict 升 FAIL

    def test_palette_sum_warn(self):
        txt = FULL.replace("冷蓝灰 90% + 暖金 10%", "冷蓝灰 90% + 暖金 30%")
        rc, out = run_tool(txt, "--require-palette")
        self.assertEqual(rc, 0, out)
        self.assertIn("占比之和", out)

    def test_legacy_ok_downgrades(self):
        txt = FULL.replace("- 构图：主体偏左，前方竹叶做前景遮挡\n", "")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 1, out)
        rc, out = run_tool(txt, "--legacy-ok")
        self.assertEqual(rc, 0, out)
        self.assertIn("老项目豁免", out)

    # ---- A1#5 光源实体 opt-in（--require-light-source）----

    NO_SOURCE = FULL.replace("侧光 + 冷 5000K", "轮廓光 + 冷 5000K").replace(
        "顶光压下来", "底光压上来")

    def test_no_light_source_warn(self):
        rc, out = run_tool(self.NO_SOURCE, "--require-light-source")
        self.assertEqual(rc, 0, out)  # WARN 不 FAIL
        self.assertIn("无光源实体词", out)

    def test_light_source_present_passes(self):
        txt = self.NO_SOURCE.replace("轮廓光", "窗光轮廓").replace("底光", "顶灯底光")
        rc, out = run_tool(txt, "--require-light-source")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("无光源实体词", out)
        self.assertIn("PASS:", out)

    def test_flag_absent_zero_impact(self):
        rc, out = run_tool(self.NO_SOURCE)
        self.assertEqual(rc, 0, out)  # 未传开关完全不检查
        self.assertNotIn("无光源实体词", out)
        self.assertIn("PASS:", out)

    def test_no_light_source_strict_fails(self):
        rc, out = run_tool(self.NO_SOURCE, "--require-light-source", "--strict")
        self.assertEqual(rc, 1, out)
        self.assertIn("无光源实体词", out)

    def test_no_source_decl_and_allow_exempt(self):
        txt = self.NO_SOURCE.replace(
            "- 光线：轮廓光 + 冷 5000K，依据 L2-表演:S001 压抑情绪",
            "- 光线：轮廓光 + 冷 5000K（无源之光：夜戏剪影，不交代光源）")
        txt = txt.replace("- 光线：底光压上来，情绪从压抑转暴怒",
                          "- 光线：底光压上来，情绪从压抑转暴怒 <!-- 允许 -->")
        rc, out = run_tool(txt, "--require-light-source")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("无光源实体词", out)
        self.assertIn("PASS:", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
