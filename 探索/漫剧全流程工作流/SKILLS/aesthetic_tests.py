#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N13 审美门禁回归测试（check_aesthetic.py）。

运行：python SKILLS/aesthetic_tests.py（在工作流根目录执行）
覆盖：四问齐全、缺问、占位符、回答过短、解析失败不可豁免、legacy 降级、
      合规门禁与审美门禁正交（只查回答存在，不判回答对错）。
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
TARGET = os.path.join(HERE, "check_aesthetic.py")

_spec = importlib.util.spec_from_file_location("check_aesthetic", TARGET)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)


def run_tool(text: str, *extra: str) -> tuple[int, str]:
    with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8",
                                     delete=False, newline="") as f:
        f.write(text)
        path = f.name
    try:
        old_argv = sys.argv
        sys.argv = ["check_aesthetic.py", path] + list(extra)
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


FULL = """# 审片报告

## 审美验收

- 情绪开关：S003 两指夹剑锋前风声骤停的预警触发了紧张，S001 竹风 J-cut 让孤独入戏。
- 电影感镜头：全片有 FS→CU 景别跳切，S003 夹剑锋特写是落点，运镜含推与固定两种。
- 对白模板感：「这酒，敬无名」有信息量且去 AI 腔，非模板。
- 构图单一：竹/湖/崖/路四场机位各异，非同一构图重复。
"""


class AestheticTests(unittest.TestCase):

    def test_full_pass(self):
        rc, out = run_tool(FULL)
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS: 审美四问", out)

    def test_missing_question_fails(self):
        txt = FULL.replace("- 构图单一：竹/湖/崖/路四场机位各异，非同一构图重复。\n", "")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 1, out)
        self.assertIn("构图单一：未回答", out)

    def test_placeholder_fails(self):
        txt = FULL.replace("竹/湖/崖/路四场机位各异，非同一构图重复。", "N/A")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 1, out)
        self.assertIn("占位符", out)

    def test_too_short_fails(self):
        txt = FULL.replace("竹/湖/崖/路四场机位各异，非同一构图重复。", "不单一")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 1, out)
        self.assertIn("回答过短", out)

    def test_parse_failure_never_exempt(self):
        rc, out = run_tool("# 只有格式检查，无审美判断\n- 分辨率：1344x768\n")
        self.assertEqual(rc, 1, out)
        self.assertIn("未找到任何审美问题块", out)
        rc, out = run_tool("# 空\n", "--legacy-ok")
        self.assertEqual(rc, 1, out)

    def test_legacy_ok_downgrades(self):
        rc, out = run_tool("# 审片\n\n## 审美验收\n\n- 情绪开关：N/A\n")
        self.assertEqual(rc, 1, out)
        rc, out = run_tool("# 审片\n\n## 审美验收\n\n- 情绪开关：N/A\n", "--legacy-ok")
        self.assertEqual(rc, 0, out)
        self.assertIn("老项目豁免", out)

    def test_require_evidence_pass_with_evidence(self):
        # 每题都带镜号引用 + 具体手法词，质量门禁应过
        ev = """# 审片报告

## 审美验收

- 情绪开关：S003 两指夹剑锋前风声骤停的预警触发紧张，S001 竹风 J-cut 让孤独入戏。
- 电影感镜头：S002 有 FS→CU 景别跳切，S003 夹剑锋特写是落点，运镜含推与固定两种。
- 对白模板感：S004「这酒，敬无名」有信息量、去 AI 腔，慢半拍的留白不是模板。
- 构图单一：S005 用负空间、S006 用前景遮挡、S007 用侧光，机位各异非重复。
"""
        rc, out = run_tool(ev, "--require-evidence")
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS: 审美四问", out)
        # 同一份 FULL（无证据的空泛回答）在证据模式下应被拦
        rc, out = run_tool(FULL, "--require-evidence")
        self.assertEqual(rc, 1, out)

    def test_require_evidence_fails_empty_answer(self):
        # 无镜号无手法词的空泛回答 --require-evidence 下应 FAIL；默认仍 PASS
        txt = FULL.replace("全片有 FS→CU 景别跳切，S003 夹剑锋特写是落点，运镜含推与固定两种。",
                           "镜头很好看很有电影感，观众一定喜欢这个表现手法。")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 0, out)  # 默认兼容模式
        rc, out = run_tool(txt, "--require-evidence")
        self.assertEqual(rc, 1, out)
        self.assertIn("证据不足", out)

    def test_does_not_judge_correctness(self):
        # 门禁只查回答存在，不判"电影感镜头"回答是否属实
        txt = FULL.replace("全片有 FS→CU 景别跳切，S003 夹剑锋特写是落点，运镜含推与固定两种。",
                           "镜头很好看很有电影感，观众一定喜欢这个表现手法。")
        rc, out = run_tool(txt)
        self.assertEqual(rc, 0, out)  # 有实质回答即 PASS，真假由人判


if __name__ == "__main__":
    unittest.main(verbosity=2)
