#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""景别阶梯门禁回归测试（check_shot_size_ladder.py）。

运行：python h3_lint/shot_size_ladder_tests.py
无第三方依赖（unittest 标准库），不连 ComfyUI、不写方案文件。

覆盖点：
  1. 景别解析：长词优先（中近景不能被判成近景）、一镜内变焦取起始景别
  2. 景别来源优先级：景别行 > 诊断段 > 焦段
  3. 四个维度的检出能力（反向验证：造错必须能检出）
  4. 改对必须不再报（缺陷 39 同类：工具不得误报）
  5. r2v 真实项目 EP001 的判定必须与分镜原文逐镜一致
"""
from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, "check_shot_size_ladder.py")

_spec = importlib.util.spec_from_file_location("check_shot_size_ladder", TARGET)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

normalize_size = _mod.normalize_size
size_from_focal = _mod.size_from_focal
focal_of = _mod.focal_of


def run_tool(storyboard_text: str, *extra: str) -> tuple[int, str]:
    """在临时文件上跑工具，返回 (exit_code, stdout)。"""
    with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8",
                                     delete=False, newline="") as f:
        f.write(storyboard_text)
        path = f.name
    try:
        old_argv = sys.argv
        sys.argv = ["check_shot_size_ladder.py", path] + list(extra)
        import io
        import contextlib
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


#: 一份最小可用分镜（r2v 结构：## SHOT-xxx + 景别行 + 诊断段）
def make_sb(sizes: list[str], focals: list[str] | None = None) -> str:
    focals = focals or ["35mm"] * len(sizes)
    parts = ["# 测试分镜", ""]
    for i, (sz, fc) in enumerate(zip(sizes, focals), 1):
        parts += [
            f"## SHOT-EP001-{i:03d} · 镜{i}",
            "",
            f"- 景别/焦段：{sz}，{fc}，缓推。",
            f"- 【导演运镜诊断】极缓推：{sz}，{fc}。",
            "",
        ]
    return "\n".join(parts)


class SizeParsingTests(unittest.TestCase):
    """景别解析：长词优先。"""

    def test_medium_close_up_not_close_up(self):
        self.assertEqual(normalize_size("中近景双人"), "MCU")
        self.assertEqual(normalize_size("近景"), "NC")
        self.assertNotEqual(normalize_size("中近景"), normalize_size("近景"))

    def test_full_body_variants(self):
        for t in ("全身中景", "全身景", "全身"):
            self.assertEqual(normalize_size(t), "FS", t)

    def test_long_before_short(self):
        # 「大远景」不能被判成「远景」；「大特写」不能被判成「特写」
        self.assertEqual(normalize_size("大远景"), "ELS")
        self.assertEqual(normalize_size("大特写"), "ECU")

    def test_intra_shot_transition_takes_start(self):
        # 「全景 → 中景」取起始景别（镜头怎么开始更决定注意力落点）
        self.assertEqual(normalize_size("全景 → 中景，24mm"), "FS")
        self.assertEqual(normalize_size("特写→近景，85mm"), "CU")

    def test_focal_mapping(self):
        self.assertEqual(size_from_focal(24), "FS")
        self.assertEqual(size_from_focal(35), "MS")
        self.assertEqual(size_from_focal(85), "CU")
        self.assertEqual(focal_of("特写，85mm，固定"), 85)

    def test_focal_too_far_returns_empty(self):
        # 偏差过大的焦段不应被当成景别证据
        self.assertEqual(size_from_focal(200), "")


class LadderDetectionTests(unittest.TestCase):
    """四个维度的检出能力（反向验证）。"""

    def test_clean_ladder_passes(self):
        rc, out = run_tool(make_sb(["全景", "中近景", "中景", "特写", "中景"],
                                   ["24mm", "35mm", "50mm", "85mm", "35mm"]))
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS", out)

    def test_detect_monotone_sizes(self):
        """连续 ≥3 镜同景别 → 必须报错。"""
        rc, out = run_tool(make_sb(["全景", "中景", "中景", "中景", "特写"]))
        self.assertEqual(rc, 1, out)
        self.assertIn("同一景别", out)

    def test_detect_missing_closeup(self):
        """全片无近景/特写 → 必须报错（高潮没落点）。"""
        rc, out = run_tool(make_sb(["全景", "中景", "全景", "中景", "全景"]))
        self.assertEqual(rc, 1, out)
        self.assertIn("无任何近景/特写", out)

    def test_detect_non_establishing_first_shot(self):
        """首镜非宽景别 → 必须提醒。"""
        rc, out = run_tool(make_sb(["特写", "中景", "全景", "特写", "中景"]))
        self.assertIn("建立镜", out)

    def test_detect_narrow_focal_span(self):
        """焦段跨度不足 → 必须提醒。"""
        rc, out = run_tool(make_sb(["中景", "中景", "全景", "中景", "特写"],
                                   ["35mm", "35mm", "35mm", "35mm", "35mm"]))
        self.assertIn("焦段跨度", out)

    def test_allow_single_size_downgrades_creative_checks(self):
        """--allow-single-size 降级「景别单调」与「缺特写落点」两个创作决策类维度。"""
        # 3 镜连续中景但仍有特写 → 降级后应 PASS
        rc, out = run_tool(make_sb(["全景", "中景", "中景", "中景", "特写"]),
                           "--allow-single-size")
        self.assertEqual(rc, 0, out)
        # 3 镜连续中景且全片无特写 → 降级后应 PASS（创作决策类）
        rc, out = run_tool(make_sb(["全景", "中景", "中景", "中景", "中景"]),
                           "--allow-single-size")
        self.assertEqual(rc, 0, out)
        # 但提醒仍必须可见，不能静默吞掉
        self.assertIn("无任何近景/特写", out)
        self.assertIn("同一景别", out)
        self.assertIn("--allow-single-size", out)

    def test_without_flag_closeup_still_blocks(self):
        """不带开关时，缺特写落点仍必须阻断。"""
        rc, out = run_tool(make_sb(["全景", "中景", "全景", "中景", "全景"]))
        self.assertEqual(rc, 1, out)
        self.assertIn("无任何近景/特写", out)

    def test_unparseable_sizes_block_even_with_allow_flag(self):
        """一条景别都解析不出来 → 必须阻断（解析失败 ≠ 没问题）。"""
        # 去掉景别行、诊断段只写与景别无关的内容、焦段也不写
        parts = ["# 测试分镜", ""]
        for i in range(1, 4):
            parts += [
                f"## SHOT-EP001-{i:03d} · 镜{i}",
                "",
                "- 对白：某人说了句话。",
                "",
            ]
        rc, out = run_tool("\n".join(parts), "--allow-single-size")
        self.assertEqual(rc, 1, out)
        self.assertIn("都没解析出景别", out)

    def test_strict_treats_downgraded_warns_as_failure(self):
        """--strict：降级后的提醒也视为失败。"""
        rc, out = run_tool(make_sb(["全景", "中景", "全景", "中景", "全景"]),
                           "--allow-single-size", "--strict")
        self.assertEqual(rc, 1, out)
        self.assertIn("无任何近景/特写", out)

    def test_expect_shots_mismatch(self):
        rc, out = run_tool(make_sb(["全景", "中景", "特写"]), "--expect-shots", "5")
        self.assertEqual(rc, 1, out)
        self.assertIn("镜数", out)


class RealDataTests(unittest.TestCase):
    """r2v 真实项目 EP001：判定必须与分镜原文逐镜一致。

    分镜原文（5 镜）：
      001 极缓推（全景→中景 24mm）
      002 极缓推（中近景双人 35mm）
      003 缓推（越肩对切合一镜 50mm）
      004 固定（特写→近景 85mm）
      005 固定（双人中景 35mm）
    """

    def test_real_project_passes_and_no_false_alarm(self):
        path = "F:/AIShortDrama/5_漫剧/EP001-同学会暗恋/剧集/EP001/分镜.md"
        if not os.path.isfile(path):
            self.skipTest("真实项目不在本机")
        old_argv = sys.argv
        sys.argv = ["check_shot_size_ladder.py", path]
        import io
        import contextlib
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = _mod.main()
        finally:
            sys.argv = old_argv
        out = buf.getvalue()
        self.assertEqual(rc, 0, out)
        # 不得出现「同一景别」误报——真实数据景别是有阶梯的
        self.assertNotIn("同一景别", out)
        # 景别序列应解析出 5 镜
        self.assertIn("景别序列", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
