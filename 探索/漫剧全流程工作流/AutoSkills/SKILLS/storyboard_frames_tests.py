#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_storyboard_frames.py 回归测试（需 Pillow；缺失则跳过）。"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from PIL import Image
    import check_storyboard_frames as gate
except ImportError:
    Image = None
    gate = None


@unittest.skipIf(Image is None, "Pillow 不可用（请用 ComfyUI 自带 python 跑）")
class TestStoryboardGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.frames = self.root / "frames"
        self.frames.mkdir()
        self.out = self.root / "out"
        self.args = ["--frames", str(self.frames), "--out", str(self.out), "--size", "64x32"]

    def tearDown(self):
        self.tmp.cleanup()

    def make_frame(self, name="SHOT-001.png", size=(64, 32)):
        Image.new("RGB", size, "gray").save(self.frames / name)

    def make_report(self, text="人工五道门禁：PASS"):
        self.out.mkdir(exist_ok=True)
        p = self.out / "静帧审核报告_v1.md"
        p.write_text(text, encoding="utf-8")
        return p

    def run_gate(self, extra=()):
        saved = sys.argv
        try:
            sys.argv = ["check_storyboard_frames.py"] + self.args + list(extra)
            return gate.main()
        finally:
            sys.argv = saved

    def test_pass(self):
        self.make_frame()
        self.make_report()
        self.assertEqual(self.run_gate(["--report", str(self.out / "静帧审核报告_v1.md")]), 0)
        report = json.loads((self.out / "_静帧机器门禁.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "PASS")

    def test_wrong_size_fails(self):
        self.make_frame(size=(32, 16))
        self.make_report()
        self.assertEqual(self.run_gate(["--report", str(self.out / "静帧审核报告_v1.md")]), 1)

    def test_missing_report_fails(self):
        self.make_frame()
        self.assertEqual(self.run_gate(["--report", str(self.out / "不存在.md")]), 1)

    def test_manual_fail_fails(self):
        self.make_frame()
        self.make_report("结论：FAIL 需重出")
        self.assertEqual(self.run_gate(["--report", str(self.out / "静帧审核报告_v1.md")]), 1)

    def test_props_declared_passes(self):
        self.make_frame()
        self.make_report("### SHOT-001\n关键道具：咖啡杯 ×2 已在桌面 ✅\n")
        props = self.root / "props.json"
        props.write_text(json.dumps({"SHOT-001": ["咖啡杯"]}, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.run_gate(["--report", str(self.out / "静帧审核报告_v1.md"),
                                        "--props", str(props)]), 0)

    def test_props_missing_fails(self):
        self.make_frame()
        self.make_report("### SHOT-001\n桌面为空\n")
        props = self.root / "props.json"
        props.write_text(json.dumps({"SHOT-001": ["咖啡杯"]}, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.run_gate(["--report", str(self.out / "静帧审核报告_v1.md"),
                                        "--props", str(props)]), 1)

    def test_expect_and_missing_shot(self):
        self.make_frame()
        self.make_report()
        exp = self.root / "expect.json"
        exp.write_text(json.dumps({"SHOT-001": 1, "SHOT-002": 2}, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.run_gate(["--report", str(self.out / "静帧审核报告_v1.md"),
                                        "--expect", str(exp)]), 1)
        report = json.loads((self.out / "_静帧机器门禁.json").read_text(encoding="utf-8"))
        self.assertEqual(report["machine"]["fail"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
