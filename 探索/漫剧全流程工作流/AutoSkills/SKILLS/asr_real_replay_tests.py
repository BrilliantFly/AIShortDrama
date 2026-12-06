#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ASR 门禁真实回放测试。

输入不是合成夹具，而是从 EP001 正式版成片
（未说出口-EP001-正式版-fl2v-统一字幕-修正.mp4）经 AudioTranscribe 实际转写
得到的 14 段文本，配同项目真实字幕 台词字幕_修正.srt（10 条）。

真实形态要点（合成样例覆盖不到）：
  1) 转写输出是 [m:ss.s,m:ss.s,speaker] 前缀文本，不是 JSON；
  2) 段数 14 != 字幕 10，多出的 4 句是后段未烧字幕的台词；
  3) 第 3/4 句被 ASR 合并成一段，按序号硬对会整片错位；
  4) 中文数字「三个小时」与转写「3个小时」写法不同，属文本差异非字幕错位。
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_asr_subtitles import align_segments, parse_asr_transcript, parse_srt, run  # noqa: E402

# 真实转写输出（AudioTranscribe，2026-12-05）
REAL_ASR_TXT = """[0:5.150,0:7.900,0]  你这个位置10年前也占着。
[0:9.100,0:10.550,0]  我坐后面看得见你。
[0:10.550,0:15.700,1]  你怎么知道你还是不加糖？
[0:18.860,0:19.935,0]  你还是加两块。
[0:21.540,0:22.340,1]  那句话。
[0:23.360,0:24.560,1]  你当年没说完。
[0:25.590,0:28.240,2]  现在说算不算晚？
[0:32.130,0:33.130,1]  你先回答我。
[0:35.370,0:37.995,1]  10年前你在车站等了多久？
[0:40.820,0:41.720,1]  3个小时。
[0:44.480,0:45.780,1]  我晚点了3分钟。
[0:46.680,0:47.705,3]  那我现在说完。
[0:48.700,0:49.450,3]  你还听吗？
[0:54.270,0:55.020,1]  下次吧。
"""

# 真实修正字幕（项目 out/台词字幕_修正.srt，逐字抄录为内嵌夹具）
REAL_SRT = """1
00:00:05,160 --> 00:00:07,910
你这个位置，十年前也占着。

2
00:00:08,960 --> 00:00:10,485
我坐后面，看得见你。

3
00:00:13,180 --> 00:00:14,180
你怎么知道。

4
00:00:14,490 --> 00:00:15,690
你还是不加糖。

5
00:00:18,860 --> 00:00:19,910
你还是加两块。

6
00:00:21,550 --> 00:00:24,495
那句话，你当年没说完。

7
00:00:25,590 --> 00:00:28,240
现在说，算不算晚。

8
00:00:32,280 --> 00:00:33,130
你先回答我。

9
00:00:35,480 --> 00:00:38,105
十年前，你在车站等了多久。

10
00:00:40,840 --> 00:00:41,715
三个小时。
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


class TestRealASRReplay(unittest.TestCase):
    def test_parse_real_audio_transcribe_format(self):
        segs = parse_asr_transcript(REAL_ASR_TXT)
        self.assertEqual(len(segs), 14)
        self.assertAlmostEqual(segs[0]["start"], 5.15)
        self.assertAlmostEqual(segs[-1]["start"], 54.27)
        self.assertEqual(segs[2]["text"], "你怎么知道你还是不加糖？")
        self.assertEqual(segs[2]["speaker"], 1)

    def test_merged_line_aligned_by_text_not_index(self):
        cues = parse_srt(REAL_SRT)
        segs = parse_asr_transcript(REAL_ASR_TXT)
        aligned = align_segments(cues, segs)
        self.assertEqual(aligned[2]["index"], 2)  # 你怎么知道
        self.assertEqual(aligned[3]["index"], 2)  # 你还是不加糖 -> 同一合并段
        self.assertEqual(aligned[0]["index"], 0)
        self.assertEqual(aligned[9]["index"], 9)

    def test_real_replay_flags_actual_drift(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "sub.srt").write_text(REAL_SRT, encoding="utf-8")
            (p / "asr.txt").write_text(REAL_ASR_TXT, encoding="utf-8")
            rc = run(Args(srt=str(p / "sub.srt"), asr_txt=str(p / "asr.txt"),
                          report=str(p / "r.json")))
            report = json.loads((p / "r.json").read_text(encoding="utf-8"))
            self.assertEqual(rc, 1)
            self.assertEqual(report["summary"]["status"], "FAIL")
            # 第 3 句 SRT 13.18s vs 真实语音 10.55s = -2.63s，正是 EP001 错位事故
            self.assertIn("-2.63s", report["lines"][2]["reason"][-1])
            self.assertEqual(report["lines"][2]["status"], "FAIL")
            # 10 条字幕都拿到真实 ASR 匹配，不是按序号硬对
            self.assertTrue(all(l.get("asr_match", {}).get("method") == "text+time"
                                for l in report["lines"]))
            # 未被消费的 ASR 段必须显式列出：4 段后段未烧字幕 + 1 段拆句残段
            self.assertEqual(report["summary"]["unmatched_asr"], 5)
            self.assertEqual(report["unmatched_asr"][0]["index"], 4)
            self.assertEqual([u["index"] for u in report["unmatched_asr"]][1:],
                             [10, 11, 12, 13])

    def test_number_wording_diff_is_warn_not_fail(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "sub.srt").write_text(REAL_SRT, encoding="utf-8")
            (p / "asr.txt").write_text(REAL_ASR_TXT, encoding="utf-8")
            run(Args(srt=str(p / "sub.srt"), asr_txt=str(p / "asr.txt"),
                     report=str(p / "r.json")))
            report = json.loads((p / "r.json").read_text(encoding="utf-8"))
            last = report["lines"][-1]
            self.assertEqual(last["status"], "WARN")
            self.assertIn("合并/拆分句", last["reason"][-1])
            self.assertLess(abs(last["drift_s"]), 0.35)


if __name__ == "__main__":
    unittest.main(verbosity=2)
