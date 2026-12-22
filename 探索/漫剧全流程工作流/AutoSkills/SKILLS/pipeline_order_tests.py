#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_pipeline_order.py 回归测试（2026-12-22 双锁固化）。纯标准库，任何 python 可跑。"""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_pipeline_order as gate


class TestPipelineOrder(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.asset = self.root / "资产"
        self.frames = self.root / "审核报告"
        self.asset.mkdir()
        self.frames.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def full_chain(self):
        (self.asset / gate.ASSET_C0).write_text("{}", encoding="utf-8")
        (self.asset / "静帧审核报告_v1.md").write_text("放行结论：放行", encoding="utf-8")
        (self.frames / gate.FRAMES_C9).write_text(json.dumps({"status": "PASS"}), encoding="utf-8")
        (self.frames / gate.FRAMES_RECEIPT).write_text(
            json.dumps({"status": "PASS", "verdict": "放行", "asset_prereq": "PASS", "frame_count": 48}),
            encoding="utf-8")

    def test_full_chain_pass(self):
        self.full_chain()
        ok, errs, _ = gate.check_chain(self.asset, self.frames, 48)
        self.assertTrue(ok, errs)

    def test_missing_asset_c0_fails(self):
        self.full_chain()
        (self.asset / gate.ASSET_C0).unlink()
        ok, errs, _ = gate.check_chain(self.asset, self.frames)
        self.assertFalse(ok)
        self.assertTrue(any("L1" in e for e in errs))

    def test_missing_asset_release_fails(self):
        self.full_chain()
        (self.asset / "静帧审核报告_v1.md").unlink()
        ok, errs, _ = gate.check_chain(self.asset, self.frames)
        self.assertFalse(ok)
        self.assertTrue(any("L2" in e for e in errs))

    def test_missing_frames_c9_fails(self):
        self.full_chain()
        (self.frames / gate.FRAMES_C9).unlink()
        ok, errs, _ = gate.check_chain(self.asset, self.frames)
        self.assertFalse(ok)
        self.assertTrue(any("L3" in e for e in errs))

    def test_missing_frames_receipt_fails(self):
        self.full_chain()
        (self.frames / gate.FRAMES_RECEIPT).unlink()
        ok, errs, _ = gate.check_chain(self.asset, self.frames)
        self.assertFalse(ok)
        self.assertTrue(any("L4" in e for e in errs))

    def test_asset_prereq_in_receipt_fails(self):
        self.full_chain()
        p = self.frames / gate.FRAMES_RECEIPT
        d = json.loads(p.read_text(encoding="utf-8"))
        d["asset_prereq"] = "N/A-legacy"
        p.write_text(json.dumps(d), encoding="utf-8")
        ok, errs, _ = gate.check_chain(self.asset, self.frames)
        self.assertFalse(ok)
        self.assertTrue(any("资产板前置" in e for e in errs))

    def test_time_inversion_fails(self):
        self.full_chain()
        ar = self.asset / "静帧审核报告_v1.md"
        rp = self.frames / gate.FRAMES_RECEIPT
        now = time.time_ns()
        os.utime(ar, ns=(now + 10_000_000_000, now + 10_000_000_000))
        os.utime(rp, ns=(now, now))
        ok, errs, _ = gate.check_chain(self.asset, self.frames)
        self.assertFalse(ok)
        self.assertTrue(any("时序倒置" in e for e in errs))

    def test_shot_coverage_fails(self):
        self.full_chain()
        ok, errs, _ = gate.check_chain(self.asset, self.frames, 50)
        self.assertFalse(ok)
        self.assertTrue(any("覆盖" in e for e in errs))


if __name__ == "__main__":
    unittest.main(verbosity=2)
