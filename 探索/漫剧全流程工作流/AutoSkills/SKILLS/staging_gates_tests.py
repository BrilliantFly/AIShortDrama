#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""调度图 + 轴线连续性门禁回归测试（staging_gates_tests.py）。

覆盖：
  check_blocking_plan.py — 区块识别/六要素/简版豁免/无源之光/孤儿机位/最少区块
  check_axis_continuity.py — 视线反转/运动方向反转/越轴豁免/换机位合法/连续同景别
"""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE / "check_blocking_plan.py"
AXIS = HERE / "check_axis_continuity.py"


def run(script, *args):
    r = subprocess.run([sys.executable, str(script), *args],
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


class PlanTests(unittest.TestCase):
    def test_full_block_pass(self):
        doc = """## 调度图 · EP01-S1 咖啡馆 · 俯视 · 上=北
站位:沈宇 frame RIGHT midground facing LEFT anchor 咖啡桌;林晚 frame LEFT midground facing RIGHT anchor 窗边
机位:C1◀MS(S001-003)·轴线=沈宇↔林晚,机位全北侧
灯位:K1=窗光→(左强右弱)·F1=吊灯→(暖·弱)
"""
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(doc)
            path = f.name
        rc, out = run(PLAN, "--plan", path, "--min-blocks", "1")
        self.assertEqual(rc, 0, out)

    def test_missing_elements_fail(self):
        doc = """【调度图 · EP01-S2 走廊】
站位:甲 frame LEFT midground
机位:C1▲(S004)
"""
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(doc)
            path = f.name
        rc, out = run(PLAN, "--plan", path)
        self.assertEqual(rc, 1, out)
        self.assertIn("灯位", out)

    def test_no_source_light_fails(self):
        doc = """【调度图 · S3】
站位:甲 frame LEFT midground
机位:C1◀MS(S005)·轴线=甲↔乙,机位全左侧
灯位:K1=主光·F1=补光
"""
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(doc)
            path = f.name
        rc, out = run(PLAN, "--plan", path)
        self.assertEqual(rc, 1, out)
        self.assertIn("动机源", out)

    def test_orphan_camera_fails(self):
        doc = """【调度图 · S4】
站位:甲 frame LEFT midground
机位:C1◀MS(无镜号)·轴线=甲↔乙
灯位:K1=窗光→(强)
"""
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(doc)
            path = f.name
        rc, out = run(PLAN, "--plan", path)
        self.assertEqual(rc, 1, out)
        self.assertIn("镜号", out)

    def test_simple_version_ok_and_full_hint_warn(self):
        simple = """### 调度图 · S5 双人静态（简版）
站位:甲窗边坐(不动)|乙门口立
机位:C1◀MS(S006)·C2↗CU(S007)·轴线=甲↔乙,机位全左侧
灯位:K1=窗外天光→(左强右弱)·F1=室内烛台→(暖·弱)
"""
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(simple)
            path = f.name
        rc, out = run(PLAN, "--plan", path)
        self.assertEqual(rc, 0, out)

    def test_min_blocks_enforced(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write("没有调度图的文档\n")
            path = f.name
        rc, out = run(PLAN, "--plan", path, "--min-blocks", "3")
        self.assertEqual(rc, 1, out)
        self.assertIn("≥3", out)


def _row(sid, group, plate, blocking, desc="", summary=""):
    return {"shot_id": sid, "continuity_group": group, "ref_scene_plate": plate,
            "blocking": blocking, "detailed_description": desc, "summary": summary}


class AxisTests(unittest.TestCase):
    def write_csv(self, rows):
        f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False,
                                        encoding="utf-8", newline="")
        w = csv.DictWriter(f, fieldnames=["shot_id", "continuity_group",
                                          "ref_scene_plate", "blocking",
                                          "detailed_description", "summary"])
        w.writeheader()
        w.writerows(rows)
        f.close()
        return f.name

    def test_facing_flip_fails(self):
        rows = [
            _row("S001", "G1", "PLATE", "甲 frame LEFT midground facing RIGHT anchor 桌",
                 "He stands at the table facing screen right."),
            _row("S002", "G1", "PLATE", "甲 frame LEFT midground facing LEFT anchor 桌",
                 "He stands at the table facing screen left."),
        ]
        rc, out = run(AXIS, "--csv", self.write_csv(rows))
        self.assertEqual(rc, 1, out)
        self.assertIn("视线方向", out)

    def test_exempt_passes(self):
        rows = [
            _row("S001", "G1", "PLATE", "甲 frame LEFT midground facing RIGHT anchor 桌",
                 "He faces screen right."),
            _row("S002", "G1", "PLATE", "甲 frame LEFT midground facing LEFT anchor 桌",
                 "He turns around, now facing screen left. 中性镜插入。"),
        ]
        rc, out = run(AXIS, "--csv", self.write_csv(rows))
        self.assertEqual(rc, 0, out)
        self.assertIn("WARN", out)

    def test_angle_change_is_legal(self):
        rows = [
            _row("S001", "G1", "PLATE", "甲 frame LEFT midground facing RIGHT angle FRONT",
                 ""),
            _row("S002", "G1", "PLATE", "甲 frame RIGHT midground facing LEFT angle PROFILE",
                 ""),
        ]
        rc, out = run(AXIS, "--csv", self.write_csv(rows))
        self.assertEqual(rc, 0, out)

    def test_motion_flip_fails(self):
        rows = [
            _row("S001", "G1", "PLATE", "甲 frame LEFT midground facing RIGHT",
                 "She walks in from the left and stops by the door."),
            _row("S002", "G1", "PLATE", "甲 frame LEFT midground facing RIGHT",
                 "She walks in from the right toward the counter."),
        ]
        rc, out = run(AXIS, "--csv", self.write_csv(rows))
        self.assertEqual(rc, 1, out)
        self.assertIn("运动方向", out)

    def test_scene_change_resets(self):
        rows = [
            _row("S001", "G1", "PLATE-A", "甲 frame LEFT midground facing RIGHT",
                 ""),
            _row("S002", "G1", "PLATE-B", "甲 frame RIGHT midground facing LEFT",
                 ""),
        ]
        rc, out = run(AXIS, "--csv", self.write_csv(rows))
        self.assertEqual(rc, 0, out)

    def test_ladder_warns(self):
        rows = [
            _row("S001", "G1", "P", "甲 frame LEFT midground",
                 "medium shot of a man standing"),
            _row("S002", "G1", "P", "甲 frame LEFT midground",
                 "medium shot of a man talking"),
            _row("S003", "G1", "P", "甲 frame LEFT midground",
                 "medium shot of a man leaving"),
        ]
        rc, out = run(AXIS, "--csv", self.write_csv(rows), "--ladder")
        self.assertEqual(rc, 0, out)
        self.assertIn("连续同景别", out)

    def test_ep001_real_shape_no_false_positive(self):
        """EP001 形态：blocking 无 facing/angle 声明时不误报。"""
        rows = [
            _row("S001", "G01", "cafe",
                 "LINWAN frame LEFT midground; SHENYU frame RIGHT midground",
                 "medium-wide shot, Linwan seated by the window on the left"),
            _row("S002", "G01", "cafe",
                 "LINWAN frame LEFT midground; SHENYU frame RIGHT midground",
                 "medium shot, two people at the table"),
        ]
        rc, out = run(AXIS, "--csv", self.write_csv(rows))
        self.assertEqual(rc, 0, out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
