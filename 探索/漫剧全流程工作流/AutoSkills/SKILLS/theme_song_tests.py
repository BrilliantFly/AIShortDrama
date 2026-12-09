#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""主题曲轨机检回归测试（check_theme_song_track.py）。

运行：python SKILLS/theme_song_tests.py（在工作流根目录执行）
覆盖：登记含本集+有标识 PASS、登记含本集+无标识 WARN(MISSING_MARK)、
      登记不含本集+有标识 ERROR(UNAUTHORIZED_TRACK)、登记不含本集+无标识 PASS、
      无登记 SKIP（无文件/无登记行）、--strict 升 ERROR、解析失败 FAIL-closed、
      集号格式归一化（EP01 与 01 与 1 等价）、混音记录区块缺失 WARN。
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, "check_theme_song_track.py")
_spec = importlib.util.spec_from_file_location("check_theme_song_track", TARGET)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)


def run_tool(*argv: str) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            rc = _mod.main(list(argv))
        except SystemExit as e:
            rc = e.code if isinstance(e.code, int) else 1
    return rc, buf.getvalue()


def write_tmp(text: str, suffix: str = ".md") -> str:
    fd, path = tempfile.mkstemp(suffix=suffix)
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    return path


CUT_WITH_MARK = """# 剪辑单 EP01

## 混音记录
- EP01 全片接线完成；主题曲轨入点 00:12，副歌接升格
"""

CUT_NO_MARK = """# 剪辑单 EP03

## 混音记录
- EP03 全片接线完成；替代乐档（温柔钢琴）铺底，无主题曲
"""

CUT_NO_BLOCK = """# 剪辑单 EP01

## 剪辑说明
- 尚未执行 14 层混音接线
"""

REG_MD_MULTI = "- 主题曲启用：EP01,EP03,EP05（场景类型：心动/高光，人工定）\n"


class ThemeSongTrackTests(unittest.TestCase):

    def test_enabled_and_mark_pass(self):
        reg = write_tmp(REG_MD_MULTI)
        cut = write_tmp(CUT_WITH_MARK)
        rc, out = run_tool("--registry", reg, "--cut-list", cut, "--episode", "EP01")
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS", out)
        self.assertNotIn("[ERROR]", out)

    def test_enabled_but_missing_mark_warn(self):
        reg = write_tmp(REG_MD_MULTI)
        cut = write_tmp(CUT_NO_MARK.replace("EP03", "EP01"))
        rc, out = run_tool("--registry", reg, "--cut-list", cut, "--episode", "1")
        self.assertEqual(rc, 0, out)  # WARN 不阻断
        self.assertIn("MISSING_MARK", out)
        self.assertIn("WARN", out)

    def test_unauthorized_track_error(self):
        reg = write_tmp("- 主题曲启用：EP01,EP03,EP05\n")
        cut = write_tmp(CUT_WITH_MARK)
        rc, out = run_tool("--registry", reg, "--cut-list", cut, "--episode", "EP07")
        self.assertEqual(rc, 1, out)
        self.assertIn("UNAUTHORIZED_TRACK", out)

    def test_not_enabled_no_mark_pass(self):
        reg = write_tmp(REG_MD_MULTI)
        cut = write_tmp(CUT_NO_MARK)
        rc, out = run_tool("--registry", reg, "--cut-list", cut, "--episode", "EP07")
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS", out)

    def test_no_registry_skip(self):
        # 未传 --registry
        cut = write_tmp(CUT_WITH_MARK)
        rc, out = run_tool("--cut-list", cut, "--episode", "EP01")
        self.assertEqual(rc, 0, out)
        self.assertIn("SKIP", out)
        self.assertIn("NO_REGISTRY", out)
        # 传了但文件无登记行
        reg = write_tmp("# 登记表\n- 其他条目：无关内容\n")
        rc, out = run_tool("--registry", reg, "--cut-list", cut, "--episode", "EP01")
        self.assertEqual(rc, 0, out)
        self.assertIn("NO_REGISTRY", out)

    def test_strict_escalates_warn_to_error(self):
        reg = write_tmp(REG_MD_MULTI)
        cut = write_tmp(CUT_NO_MARK.replace("EP03", "EP01"))
        rc, out = run_tool("--registry", reg, "--cut-list", cut, "--episode", "EP01", "--strict")
        self.assertEqual(rc, 1, out)
        self.assertIn("MISSING_MARK", out)
        self.assertIn("[ERROR]", out)

    def test_parse_fail_closed(self):
        cut = write_tmp(CUT_WITH_MARK)
        # 登记文件不存在
        rc, out = run_tool("--registry", os.path.join(tempfile.gettempdir(), "不存在的登记.md"), "--cut-list", cut, "--episode", "EP01")
        self.assertEqual(rc, 1, out)
        self.assertIn("FAIL-closed", out)
        # 集号非法
        reg = write_tmp(REG_MD_MULTI)
        rc, out = run_tool("--registry", reg, "--cut-list", cut, "--episode", "abc")
        self.assertEqual(rc, 1, out)
        self.assertIn("FAIL-closed", out)
        # 剪辑单不存在
        rc, out = run_tool("--registry", reg, "--cut-list", os.path.join(tempfile.gettempdir(), "不存在.md"), "--episode", "EP01")
        self.assertEqual(rc, 1, out)
        self.assertIn("FAIL-closed", out)

    def test_episode_format_normalization(self):
        cut = write_tmp(CUT_WITH_MARK)
        for tok in ("EP01", "01", "1", "ep1", "第1集"):
            reg = write_tmp(REG_MD_MULTI)
            rc, out = run_tool("--registry", reg, "--cut-list", cut, "--episode", tok)
            self.assertEqual(rc, 0, f"{tok}: {out}")
            self.assertIn("PASS", out)
        # JSON 登记同样归一化
        reg = write_tmp(json.dumps({"enabled_episodes": ["EP01", 3, "05"]}), suffix=".json")
        rc, out = run_tool("--registry", reg, "--cut-list", cut, "--episode", "1")
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS", out)

    def test_mix_record_block_missing_warn(self):
        reg = write_tmp(REG_MD_MULTI)
        cut = write_tmp(CUT_NO_BLOCK)
        rc, out = run_tool("--registry", reg, "--cut-list", cut, "--episode", "EP01")
        self.assertEqual(rc, 0, out)  # WARN 不阻断
        self.assertIn("MIX_RECORD_MISSING", out)
        self.assertIn("14 层混音接线", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
