#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_asset_plates.py 回归测试（需 Pillow；缺失则跳过）。"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from PIL import Image
    import check_asset_plates as gate
except ImportError:
    Image = None
    gate = None


@unittest.skipIf(Image is None, "Pillow 不可用（请用 ComfyUI 自带 python 跑）")
class TestAssetPlatesGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.proj = self.base / "PROJ"
        for d in ("chars", "scenes", "props"):
            (self.proj / d).mkdir(parents=True)
        self.out = self.proj / "out"
        self.report = self.out / "静帧审核报告_v1.md"
        self.csv = self.proj / "shotlist_EP001.csv"
        self.sizes = json.dumps({"chars": [16, 16], "scenes": [32, 16], "props": [16, 16]})

    def tearDown(self):
        self.tmp.cleanup()

    def make_csv(self, with_fields=True):
        header = "shot_id,frame_key,%s\n" % ",".join(gate.REF_FIELDS)
        if with_fields:
            row = ("S001,PROJ/frames/S001.png,PROJ/chars/IMG-CAST-SHEET.png,"
                   "PROJ/scenes/IMG-EP1-X-PLATE.png,PROJ/props/IMG-COSTUME-PAIR.png\n")
        else:
            row = "S001,PROJ/frames/S001.png,,,\n"
        self.csv.write_text(header + row, encoding="utf-8")

    def make_assets(self):
        Image.new("RGB", (16, 16), "gray").save(self.proj / "chars" / "IMG-CAST-SHEET.png")
        Image.new("RGB", (32, 16), "gray").save(self.proj / "scenes" / "IMG-EP1-X-PLATE.png")
        Image.new("RGB", (16, 16), "gray").save(self.proj / "props" / "IMG-COSTUME-PAIR.png")

    def make_report(self, text="审核放行结论：放行"):
        self.out.mkdir(exist_ok=True)
        self.report.write_text(text, encoding="utf-8")

    def run_gate(self, extra=()):
        saved = sys.argv
        args = ["--root", str(self.proj), "--input-root", str(self.base),
                "--csv", str(self.csv), "--out", str(self.out), "--sizes", self.sizes]
        try:
            sys.argv = ["check_asset_plates.py"] + args + list(extra)
            return gate.main()
        finally:
            sys.argv = saved

    def report_json(self):
        return json.loads((self.out / "_资产板机器自检.json").read_text(encoding="utf-8"))

    def test_pass(self):
        self.make_csv(); self.make_assets(); self.make_report()
        self.assertEqual(self.run_gate(["--report", str(self.report)]), 0)
        d = self.report_json()
        self.assertEqual(d["status"], "PASS")
        self.assertEqual(d["refs_total"], 3)
        self.assertEqual(d["machine"]["fail"], 0)

    def test_missing_asset_fails(self):
        self.make_csv(); self.make_assets(); self.make_report()
        (self.proj / "scenes" / "IMG-EP1-X-PLATE.png").unlink()
        self.assertEqual(self.run_gate(["--report", str(self.report)]), 1)
        d = self.report_json()
        self.assertTrue(any("MISSING" in r["reason"] for r in d["machine"]["rows"]))

    def test_wrong_size_fails(self):
        self.make_csv(); self.make_assets(); self.make_report()
        Image.new("RGB", (16, 16), "gray").save(self.proj / "scenes" / "IMG-EP1-X-PLATE.png")
        self.assertEqual(self.run_gate(["--report", str(self.report)]), 1)
        d = self.report_json()
        self.assertTrue(any("SIZE" in r["reason"] for r in d["machine"]["rows"]))

    def test_dir_pollution_fails(self):
        # CSV 把角色板引用路径写到 scenes/ 下（文件存在且尺寸对，只有目录类别错）
        header = "shot_id,frame_key,%s\n" % ",".join(gate.REF_FIELDS)
        self.csv.write_text(
            header + "S001,PROJ/frames/S001.png,PROJ/scenes/IMG-CAST-SHEET.png,"
            "PROJ/scenes/IMG-EP1-X-PLATE.png,PROJ/props/IMG-COSTUME-PAIR.png\n", encoding="utf-8")
        Image.new("RGB", (32, 16), "gray").save(self.proj / "scenes" / "IMG-CAST-SHEET.png")
        Image.new("RGB", (32, 16), "gray").save(self.proj / "scenes" / "IMG-EP1-X-PLATE.png")
        Image.new("RGB", (16, 16), "gray").save(self.proj / "props" / "IMG-COSTUME-PAIR.png")
        self.make_report()
        self.assertEqual(self.run_gate(["--report", str(self.report)]), 1)
        d = self.report_json()
        self.assertTrue(any("目录污染" in r["reason"] for r in d["machine"]["rows"]))

    def test_missing_report_fails(self):
        self.make_csv(); self.make_assets()
        self.assertEqual(self.run_gate(["--report", str(self.report)]), 1)
        self.assertEqual(self.report_json()["manual_report"]["status"], "FAIL")

    def test_manual_fail_word_fails(self):
        self.make_csv(); self.make_assets(); self.make_report("审核放行结论：不放行")
        self.assertEqual(self.run_gate(["--report", str(self.report)]), 1)

    def test_template_checkbox_not_false_positive(self):
        # 模板说明含「☐ 不通过」「FAIL-closed」但显式结论放行 -> PASS（F46/F57 类假阳性防线）
        self.make_csv(); self.make_assets()
        self.make_report("> FAIL-closed：含 FAIL / 不通过 不放行\n结论：☐ 通过　☐ 不通过\n审核放行结论：放行")
        self.assertEqual(self.run_gate(["--report", str(self.report)]), 0)

    def test_no_verdict_line_fails(self):
        # 无显式放行结论行 -> 未签署，不放行
        self.make_csv(); self.make_assets(); self.make_report("C10 人工审核：看起来没问题")
        self.assertEqual(self.run_gate(["--report", str(self.report)]), 1)
        self.assertIn("缺显式", self.report_json()["manual_report"]["reason"])

    def test_no_report_check_skips(self):
        self.make_csv(); self.make_assets()
        self.assertEqual(self.run_gate(["--no-report-check"]), 0)
        self.assertEqual(self.report_json()["status"], "SKIP")

    def test_csv_without_ref_fields_fails(self):
        self.make_csv(with_fields=False); self.make_assets(); self.make_report()
        self.assertEqual(self.run_gate(["--report", str(self.report)]), 1)
        self.assertEqual(self.report_json()["csv_missing_ref_fields"], ["shotlist_EP001.csv"])

    def test_csv_glob(self):
        self.make_csv(); self.make_assets(); self.make_report()
        saved = sys.argv
        args = ["--root", str(self.proj), "--input-root", str(self.base),
                "--csv-glob", "shotlist_EP*.csv", "--out", str(self.out),
                "--sizes", self.sizes, "--report", str(self.report)]
        try:
            sys.argv = ["check_asset_plates.py"] + args
            self.assertEqual(gate.main(), 0)
        finally:
            sys.argv = saved
        self.assertEqual(self.report_json()["status"], "PASS")


if __name__ == "__main__":
    unittest.main(verbosity=2)
