#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""换脸画质机器自检门回归测试（swap_quality_tests.py，2026-12-10 补）。

覆盖 check_swap_quality.py：
  诊断指标（糊/外溢/背景偏离/低diff WARN）/ 阈值覆盖 / 成品存在 /
  人工报告显式放行行 / 词表假阳性防护 / 空诊断 / 调试绕过口。
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE = HERE / "check_swap_quality.py"


def run(*args):
    r = subprocess.run([sys.executable, str(GATE), *args], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def row(sid, sharp=1.2, area=0.01, bg=1.0, pixel=0.2, ep="EP001"):
    return {"sid": sid, "ep": ep, "face_sharp_ratio": sharp,
            "diff_area_ratio": area, "bg_sharp_ratio": bg, "pixel_diff_mean": pixel}


class TempCase(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.root = Path(self.d.name)

    def tearDown(self):
        self.d.cleanup()

    def write_diag(self, rows, name="diag.json"):
        p = self.root / name
        p.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        return p

    def write_report(self, text, name="report.md"):
        p = self.root / name
        p.write_text(text, encoding="utf-8")
        return p

    def swap_with(self, sids, ep="EP001"):
        sd = self.root / "swap" / ep
        sd.mkdir(parents=True, exist_ok=True)
        for sid in sids:
            (sd / f"{sid}.png").write_bytes(b"PNG")
        return self.root / "swap"


class DiagTests(TempCase):
    def test_all_pass_with_verdict(self):
        diag = self.write_diag([row("S001"), row("S002", sharp=1.05)])
        rep = self.write_report("换脸放行结论：放行\n")
        rc, out = run("--diag", str(diag), "--report", str(rep), "--out", str(self.root))
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS", out)

    def test_blur_face_fails(self):
        diag = self.write_diag([row("S001", sharp=0.7)])
        rep = self.write_report("换脸放行结论：放行\n")
        rc, out = run("--diag", str(diag), "--report", str(rep), "--out", str(self.root))
        self.assertEqual(rc, 1, out)
        self.assertIn("变糊", out)

    def test_diff_area_overflow_fails(self):
        diag = self.write_diag([row("S001", area=0.08)])
        rep = self.write_report("换脸放行结论：放行\n")
        rc, out = run("--diag", str(diag), "--report", str(rep), "--out", str(self.root))
        self.assertEqual(rc, 1, out)
        self.assertIn("外溢", out)

    def test_bg_drift_warns_not_fails(self):
        diag = self.write_diag([row("S001", bg=0.8)])
        rep = self.write_report("换脸放行结论：放行\n")
        rc, out = run("--diag", str(diag), "--report", str(rep), "--out", str(self.root))
        self.assertEqual(rc, 0, out)
        self.assertIn("WARN", out)
        self.assertIn("背景", out)

    def test_low_pixel_warns_not_fails(self):
        diag = self.write_diag([row("S026", pixel=0.005)])
        rep = self.write_report("换脸放行结论：放行\n")
        rc, out = run("--diag", str(diag), "--report", str(rep), "--out", str(self.root))
        self.assertEqual(rc, 0, out)
        self.assertIn("WARN", out)
        self.assertIn("未生效", out)

    def test_custom_threshold(self):
        diag = self.write_diag([row("S001", sharp=0.8)])
        rep = self.write_report("换脸放行结论：放行\n")
        rc, out = run("--diag", str(diag), "--report", str(rep),
                      "--min-sharp-ratio", "0.7", "--out", str(self.root))
        self.assertEqual(rc, 0, out)

    def test_missing_metric_field_fails(self):
        diag = self.write_diag([{"sid": "S001", "ep": "EP001"}])
        rep = self.write_report("换脸放行结论：放行\n")
        rc, out = run("--diag", str(diag), "--report", str(rep), "--out", str(self.root))
        self.assertEqual(rc, 1, out)
        self.assertIn("指标字段缺失", out)


class ReportTests(TempCase):
    def test_missing_verdict_fails(self):
        diag = self.write_diag([row("S001")])
        rep = self.write_report("已看对比总览，应该没问题。\n")
        rc, out = run("--diag", str(diag), "--report", str(rep), "--out", str(self.root))
        self.assertEqual(rc, 1, out)
        self.assertIn("放行结论", out)

    def test_not_release_fails(self):
        diag = self.write_diag([row("S001")])
        rep = self.write_report("换脸放行结论：不放行\n")
        rc, out = run("--diag", str(diag), "--report", str(rep), "--out", str(self.root))
        self.assertEqual(rc, 1, out)

    def test_fail_word_in_mechanism_no_false_positive(self):
        """机制说明含 FAIL-closed 字样但有显式放行行 -> PASS（F58/F66 假阳性防护）。"""
        diag = self.write_diag([row("S001")])
        rep = self.write_report("机制：未签署即 FAIL-closed 失败即阻断。\n换脸放行结论：放行\n")
        rc, out = run("--diag", str(diag), "--report", str(rep), "--out", str(self.root))
        self.assertEqual(rc, 0, out)

    def test_no_report_fails(self):
        diag = self.write_diag([row("S001")])
        rc, out = run("--diag", str(diag), "--out", str(self.root))
        self.assertEqual(rc, 1, out)
        self.assertIn("不存在", out)

    def test_no_report_check_debug_bypass(self):
        diag = self.write_diag([row("S001")])
        rc, out = run("--diag", str(diag), "--no-report-check", "--out", str(self.root))
        self.assertEqual(rc, 0, out)
        self.assertIn("SKIP", out)


class FileTests(TempCase):
    def test_swap_files_present(self):
        diag = self.write_diag([row("S001"), row("S002")])
        rep = self.write_report("换脸放行结论：放行\n")
        sd = self.swap_with(["S001", "S002"])
        rc, out = run("--diag", str(diag), "--report", str(rep),
                      "--swap-dir", str(sd), "--out", str(self.root))
        self.assertEqual(rc, 0, out)
        self.assertIn("2/2", out)

    def test_missing_swap_file_fails(self):
        diag = self.write_diag([row("S001"), row("S002")])
        rep = self.write_report("换脸放行结论：放行\n")
        sd = self.swap_with(["S001"])
        rc, out = run("--diag", str(diag), "--report", str(rep),
                      "--swap-dir", str(sd), "--out", str(self.root))
        self.assertEqual(rc, 1, out)
        self.assertIn("缺换脸成品", out)


class DiagInputTests(TempCase):
    def test_empty_diag_fails(self):
        diag = self.write_diag([])
        rc, out = run("--diag", str(diag))
        self.assertEqual(rc, 2, out)

    def test_missing_diag_fails(self):
        rc, out = run("--diag", str(self.root / "nope.json"))
        self.assertEqual(rc, 2, out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
