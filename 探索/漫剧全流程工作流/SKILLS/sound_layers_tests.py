#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N12 声音四层 + J/L-cut 门禁回归测试（check_sound_layers.py）。

运行：python SKILLS/sound_layers_tests.py（在工作流根目录执行）
覆盖：四层齐全、裸 N/A 检出、带理由 N/A 放行、J/L-cut 闭环双向检出、
      降级开关边界、解析失败不可豁免、strict 升级、真实东方不败判定。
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
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TARGET = os.path.join(HERE, "check_sound_layers.py")

_spec = importlib.util.spec_from_file_location("check_sound_layers", TARGET)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)


def run_tool(text: str, *extra: str) -> tuple[int, str]:
    with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8",
                                     delete=False, newline="") as f:
        f.write(text)
        path = f.name
    try:
        old_argv = sys.argv
        sys.argv = ["check_sound_layers.py", path] + list(extra)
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


def inline(sound: str) -> str:
    return "\n".join(["## SHOT-S001 测试镜", "", "- 镜号：S001",
                      f"- 声音：{sound}"]) + "\n"


GOOD = ("阿青「且归去。」+ 夜竹风声 + 酒液细流拟音 "
        "+ 音乐意图：弦乐渐起推孤独（理由：收尾要余韵）；S002 琴音 J-cut 提前入，本镜琴音 L-cut 延入 S002")


class SoundLayersTests(unittest.TestCase):

    def test_four_layers_pass(self):
        rc, out = run_tool(inline(GOOD))
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS", out)

    def test_missing_ambient_warn_default_fail_strict(self):
        txt = inline("阿青「走。」+ 音乐意图：鼓点（理由：推进）；J-cut 提前入，L-cut 延入")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 0, out)
        self.assertIn("缺环境声层", out)
        rc, out = run_tool(txt, "--strict")
        self.assertEqual(rc, 1, out)

    def test_missing_foley_strict_fails(self):
        txt = inline("阿青「走。」+ 夜竹风声 + 音乐意图：鼓点（理由：推进）；J-cut 入，L-cut 延入")
        rc, out = run_tool(txt, "--strict")
        self.assertEqual(rc, 1, out)
        self.assertIn("缺拟音层", out)

    def test_bare_na_flagged(self):
        # 裸 N/A —— 项目 P1 缺口的标准形态
        txt = inline("阿青「走。」+ 夜竹风声 + 脚步拟音 + 音乐意图无（N/A）；J-cut 入，L-cut 延入")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 0, out)
        self.assertIn("未给理由", out)
        rc, out = run_tool(txt, "--strict")
        self.assertEqual(rc, 1, out)

    def test_na_with_reason_pass(self):
        txt = inline("阿青「走。」+ 夜竹风声 + 脚步拟音 + 音乐意图 N/A（理由：刻意静默留白）；J-cut 入，L-cut 延入")
        rc, out = run_tool(txt, "--strict")
        self.assertEqual(rc, 0, out)

    def test_no_jl_warn_default_fail_strict(self):
        txt = inline("阿青「走。」+ 夜竹风声 + 脚步拟音 + 音乐意图：鼓点（理由：推进）")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 0, out)
        self.assertIn("全片无 J-cut / L-cut", out)
        rc, out = run_tool(txt, "--strict")
        self.assertEqual(rc, 1, out)

    def test_only_one_cut_warns(self):
        txt = inline("阿青「走。」+ 夜竹风声 + 脚步拟音 + 音乐意图：鼓点（理由：推进）；J-cut 提前入")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 0, out)
        self.assertIn("只有一种", out)

    def test_parse_failure_never_exempt(self):
        rc, out = run_tool("# 空文档\n- 声音：风声\n")
        self.assertEqual(rc, 1, out)
        self.assertIn("未解析到任何", out)
        rc, out = run_tool("# 空文档\n", "--legacy-ok")
        self.assertEqual(rc, 1, out)

    def test_legacy_ok_downgrades(self):
        txt = inline("阿青「走。」+ 夜竹风声 + 脚步拟音 + 音乐意图无（N/A）；J-cut 入，L-cut 延入")
        rc, out = run_tool(txt, "--strict")
        self.assertEqual(rc, 1, out)
        rc, out = run_tool(txt, "--strict", "--legacy-ok")
        self.assertEqual(rc, 0, out)

    def test_expect_shots_mismatch(self):
        rc, out = run_tool(inline(GOOD), "--expect-shots", "5")
        self.assertEqual(rc, 1, out)
        self.assertIn("镜数不符", out)

    def test_real_dongfangbubai_surfaces_na_gap(self):
        # 真实项目 5 镜音乐意图全裸 N/A —— 门禁必须把这个 P1 缺口报出来
        path = os.path.join(REPO_ROOT, "5_漫剧", "东方不败名场面-流程测试", "分镜", "分镜.md")
        if not os.path.isfile(path):
            self.skipTest("真实项目不在仓库内")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        rc, out = run_tool(text, "--expect-shots", "5")
        self.assertEqual(rc, 0, out)  # 默认 PASS，但提醒
        self.assertIn("未给理由", out)
        self.assertIn("J-cut 出现 3 处", out)
        self.assertIn("L-cut 出现 8 处", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
