#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_asr_subtitles.py 的回归测试（只用标准库）。"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_asr_subtitles import (find_lag, locate_audio_start, normalize_text,
                                 parse_srt, run, similarity)

SRT = """1
00:00:01,000 --> 00:00:03,000
你怎么还没走？

2
00:00:04,000 --> 00:00:06,000
我在等雨停。
"""


class Args:
    def __init__(self, **kw):
        self.srt = None
        self.script = None
        self.asr_json = None
        self.asr_txt = None
        self.wav = None
        self.video = None
        self.report = None
        self.max_drift = 0.35
        self.min_similarity = 0.92
        self.__dict__.update(kw)


class TestASRGate(unittest.TestCase):
    def test_srt_parse(self):
        cues = parse_srt(SRT)
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0]["start"], 1.0)
        self.assertEqual(cues[1]["end"], 6.0)

    def test_normalize_and_similarity(self):
        self.assertEqual(normalize_text("你，怎么还没走？"), normalize_text("你怎么还没走"))
        self.assertGreater(similarity("我在等雨停。", "我在等雨停"), 0.99)
        self.assertLess(similarity("我在等雨停", "你怎么还没走"), 0.5)

    def test_find_lag_recovers_offset(self):
        long_env = [0.0] * 80
        short_env = [1.0, 2.0, 3.0, 2.0, 1.0]
        for i, v in enumerate(short_env):
            long_env[20 + i] = v
        self.assertEqual(find_lag(long_env, short_env, 20), 20)

    def test_locate_audio_start(self):
        env = [0.0] * 100
        seg = [1.0, 3.0, 1.0]
        for i, v in enumerate(seg):
            env[45 + i] = v
        self.assertAlmostEqual(locate_audio_start(env, seg, 0.05, pad_s=3.0), 45 * 0.05)

    def test_aligned_timeline_passes(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "a.srt").write_text(SRT, encoding="utf-8")
            (p / "asr.json").write_text(json.dumps({"segments": [
                {"text": "你怎么还没走？", "start": 1.0},
                {"text": "我在等雨停。", "start": 4.0}]}, ensure_ascii=False), encoding="utf-8")
            rc = run(Args(srt=str(p / "a.srt"), asr_json=str(p / "asr.json"),
                          report=str(p / "r.json")))
            report = json.loads((p / "r.json").read_text(encoding="utf-8"))
            self.assertEqual(rc, 0)
            self.assertEqual(report["summary"]["status"], "PASS")

    def test_ep001_style_2_6s_drift_fails(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "a.srt").write_text(SRT, encoding="utf-8")
            (p / "asr.json").write_text(json.dumps({"segments": [
                {"text": "你怎么还没走？", "start": 1.0},
                {"text": "我在等雨停。", "start": 6.6}]}, ensure_ascii=False), encoding="utf-8")
            rc = run(Args(srt=str(p / "a.srt"), asr_json=str(p / "asr.json"),
                          report=str(p / "r.json")))
            report = json.loads((p / "r.json").read_text(encoding="utf-8"))
            self.assertEqual(rc, 1)
            self.assertEqual(report["summary"]["status"], "FAIL")
            self.assertIn("2.60s", report["lines"][1]["reason"][-1])

    def test_script_text_gate_without_asr(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "a.srt").write_text(SRT, encoding="utf-8")
            (p / "script.json").write_text(json.dumps(
                {"009": "你怎么还没走？", "010": "我在等雨停。"}, ensure_ascii=False), encoding="utf-8")
            run(Args(srt=str(p / "a.srt"), script=str(p / "script.json"),
                     report=str(p / "r.json")))
            report = json.loads((p / "r.json").read_text(encoding="utf-8"))
            self.assertEqual(report["summary"]["status"], "TODO")
            self.assertTrue(all(l["status"] == "TODO" for l in report["lines"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
