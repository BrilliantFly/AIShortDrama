#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_frames_release_gate.py 门级锁回归测试（2026-12-22 双锁固化）。

专测 verify_asset_prereq：资产板层 C0 + C12 放行前置校验。
需 Pillow（缺则跳过），用 ComfyUI 自带 python 跑。
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from PIL import Image
    import check_frames_release_gate as gate
except ImportError:
    Image = None
    gate = None


@unittest.skipIf(gate is None, "Pillow 不可用（请用 ComfyUI 自带 python 跑）")
class TestAssetPrereq(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.asset = self.root / "资产"
        self.asset.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def add_c0(self):
        (self.asset / gate.ASSET_C0_REPORT).write_text("{}", encoding="utf-8")

    def add_report(self, verdict="放行结论：放行"):
        p = self.asset / "静帧审核报告_v1.md"
        p.write_text(verdict, encoding="utf-8")

    def test_missing_dir_fails(self):
        ok, errs = gate.verify_asset_prereq(self.root / "不存在")
        self.assertFalse(ok)
        self.assertTrue(any("目录不存在" in e for e in errs))

    def test_missing_c0_fails(self):
        self.add_report()
        ok, errs = gate.verify_asset_prereq(self.asset)
        self.assertFalse(ok)
        self.assertTrue(any("C0" in e for e in errs))

    def test_missing_manual_report_fails(self):
        self.add_c0()
        ok, errs = gate.verify_asset_prereq(self.asset)
        self.assertFalse(ok)
        self.assertTrue(any("人工审核报告" in e for e in errs))

    def test_manual_report_without_verdict_fails(self):
        self.add_c0()
        self.add_report("本报告只是一段说明，没有结论行")
        ok, errs = gate.verify_asset_prereq(self.asset)
        self.assertFalse(ok)
        self.assertTrue(any("放行结论" in e for e in errs))

    def test_negative_verdict_fails(self):
        self.add_c0()
        self.add_report("放行结论：不放行")
        ok, errs = gate.verify_asset_prereq(self.asset)
        self.assertFalse(ok)
        self.assertTrue(any("不放行" in e for e in errs))

    def test_full_pass(self):
        self.add_c0()
        self.add_report()
        ok, errs = gate.verify_asset_prereq(self.asset)
        self.assertTrue(ok, errs)
        self.assertEqual(errs, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
