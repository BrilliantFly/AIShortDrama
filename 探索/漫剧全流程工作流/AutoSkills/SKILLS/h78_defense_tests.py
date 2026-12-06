#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""H7（环境路径告警）/ H8（对白声线计划）防线回归测试。"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_dialogue_voice_plan as voice
import check_env_paths as env


class Args:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class TestEnvPaths(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.report = Path(self.tmp.name) / "r.json"
        self.saved = {k: os.environ.get(k) for k in
                      ("COMFYUI_ROOT", "COMFYUI_INPUT", "COMFYUI_OUTPUT")}

    def tearDown(self):
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def test_all_valid_passes(self):
        os.environ["COMFYUI_ROOT"] = self.tmp.name
        os.environ["COMFYUI_INPUT"] = self.tmp.name
        os.environ["COMFYUI_OUTPUT"] = self.tmp.name
        rc = env.run(Args(report=str(self.report), strict=True))
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(self.report.read_text(encoding="utf-8"))["status"], "PASS")

    def test_invalid_env_is_warn_and_strict_fails(self):
        os.environ["COMFYUI_ROOT"] = str(Path(self.tmp.name) / "不存在")
        os.environ.pop("COMFYUI_INPUT", None)
        os.environ.pop("COMFYUI_OUTPUT", None)
        self.assertEqual(env.run(Args(report=str(self.report), strict=True)), 1)
        data = json.loads(self.report.read_text(encoding="utf-8"))
        self.assertEqual(data["status"], "FAIL")
        self.assertTrue(any(r["reason"] == "已设置但不是有效目录" for r in data["rows"]))


class TestVoicePlan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.script = self.root / "剧本.md"
        self.script.write_text("许棠：<d>[Chinese]你怎么还没走？</d>\n", encoding="utf-8")
        self.plan = self.root / "voice_map.json"

    def tearDown(self):
        self.tmp.cleanup()

    def run_gate(self):
        return voice.run(Args(script=str(self.script), prompts=None, plan=str(self.plan),
                              speaker=None, report=str(self.root / "r.json")))

    def data(self):
        return json.loads((self.root / "r.json").read_text(encoding="utf-8"))

    def test_missing_plan_fails(self):
        self.plan.write_text("{}", encoding="utf-8")
        self.assertEqual(self.run_gate(), 1)
        self.assertEqual(self.data()["status"], "FAIL")
        self.assertIn("许棠", self.data()["missing"])

    def test_plan_present_passes(self):
        self.plan.write_text(json.dumps({"许棠": {"voice": "PLAN-VOICE-LINWAN"}},
                                        ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.run_gate(), 0)
        self.assertEqual(self.data()["status"], "PASS")

    def test_no_dialogue_skips(self):
        self.script.write_text("（无对白）", encoding="utf-8")
        self.plan.write_text("{}", encoding="utf-8")
        self.assertEqual(self.run_gate(), 0)
        self.assertEqual(self.data()["status"], "SKIP")


if __name__ == "__main__":
    unittest.main(verbosity=2)
