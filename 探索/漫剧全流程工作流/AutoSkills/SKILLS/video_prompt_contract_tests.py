#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""视频 prompt 契约自检门回归测试（video_prompt_contract_tests.py，2026-12-10 补）。

覆盖 check_video_prompt_contract.py：
  正例 / F73 六段式元描述各类 / F74 烧字指令 / 缺禁烧字尾句 /
  段名与台词 WARN / timeline+api 抽取去重 / 目录批量 / 空输入 / 中文路径 / 假阳性防护。
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE = HERE / "check_video_prompt_contract.py"

GOOD = "medium close-up. A woman smiles and answers. Spoken dialogue in Mandarin: 「没的事。」. No text, no watermark, no subtitles burned into the image. Subtitles are added in post."


def run(*args):
    r = subprocess.run([sys.executable, str(GATE), *args], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def write_txt(root, text, name="prompt.txt"):
    p = root / name
    p.write_text(text, encoding="utf-8")
    return p


def api_json(prompt):
    return {"1": {"class_type": "MiniMaxH3Director",
                  "inputs": {"global_prompt": prompt,
                             "timeline_data": json.dumps({"segments": [{"prompt": prompt}]})}}}


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.root = Path(self.d.name)

    def tearDown(self):
        self.d.cleanup()

    def test_good_passes(self):
        p = write_txt(self.root, GOOD)
        rc, out = run("--shot-file", str(p), "--out", str(self.root))
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS", out)

    def test_picture_marker_fails(self):
        p = write_txt(self.root, GOOD + " <Picture 1> is the opening frame anchor.")
        rc, out = run("--shot-file", str(p))
        self.assertEqual(rc, 1, out)
        self.assertIn("元描述", out)

    def test_subject_definitions_fails(self):
        p = write_txt(self.root, "subject_definitions: <Picture 2> is cast reference sheet. " + GOOD)
        rc, out = run("--shot-file", str(p))
        self.assertEqual(rc, 1, out)
        self.assertIn("元描述", out)

    def test_retention_and_fully_preserved_fails(self):
        p = write_txt(self.root, "retention_analysis: identity locked per panel, fully_preserved. " + GOOD)
        rc, out = run("--shot-file", str(p))
        self.assertEqual(rc, 1, out)
        self.assertTrue("元描述" in out)

    def test_burn_line_fails(self):
        p = write_txt(self.root, "她说话。台词逐字为：「没的事。」口型与台词逐字精准对齐。" + GOOD)
        rc, out = run("--shot-file", str(p))
        self.assertEqual(rc, 1, out)
        self.assertIn("烧字", out)

    def test_c12b_verbatim_with_strong_tail_passes(self):
        """C12-b：verbatim 台词 + 强禁字尾句三锚齐全 = 合法（普通话对白/画面无字）。"""
        p = write_txt(self.root,
            "她说话。台词逐字为：「没的事。」口型与台词逐字精准对齐。 "
            "No on-screen text, no captions, no subtitles, no burned-in words of any language; "
            "the dialogue is spoken aloud in Mandarin Chinese only, all subtitles are added in post-production.")
        rc, out = run("--shot-file", str(p), "--out", str(self.root))
        self.assertEqual(rc, 0, out)
        self.assertIn("C12-b 豁免生效", out)

    def test_c12b_verbatim_weak_tail_still_fails(self):
        """C12-b：verbatim 台词只配普通弱尾句不足以豁免，仍 FAIL 防烧字。"""
        p = write_txt(self.root, "她说话。台词逐字为：「没的事。」口型与台词逐字精准对齐。" + GOOD)
        rc, out = run("--shot-file", str(p))
        self.assertEqual(rc, 1, out)
        self.assertIn("烧字", out)

    def test_c12b_strong_tail_missing_mandarin_fails(self):
        """C12-b：强尾句缺 Mandarin 语言锚 → 不豁免，FAIL。"""
        p = write_txt(self.root,
            "台词逐字为：「没的事。」No on-screen text, no captions; "
            "the dialogue is spoken aloud, all subtitles are added in post-production.")
        rc, out = run("--shot-file", str(p))
        self.assertEqual(rc, 1, out)
        self.assertIn("烧字", out)

    def test_missing_no_burn_tail_fails(self):
        p = write_txt(self.root, "medium close-up. She answers with a smile. Spoken dialogue in Mandarin: 「好」.")
        rc, out = run("--shot-file", str(p))
        self.assertEqual(rc, 1, out)
        self.assertIn("禁烧字尾句", out)

    def test_segname_warns_not_fails(self):
        p = write_txt(self.root, "detailed_description: " + GOOD)
        rc, out = run("--shot-file", str(p))
        self.assertEqual(rc, 0, out)
        self.assertIn("WARN", out)
        self.assertIn("detailed_description", out)

    def test_cn_quote_without_spoken_warns(self):
        p = write_txt(self.root, "She answers 「没的事。」warmly. No text, no watermark. Subtitles are added in post.")
        rc, out = run("--shot-file", str(p))
        self.assertEqual(rc, 0, out)
        self.assertIn("WARN", out)
        self.assertIn("Spoken dialogue", out)

    def test_api_json_extract_and_dedup(self):
        p = self.root / "api_S006.json"
        p.write_text(json.dumps(api_json(GOOD), ensure_ascii=False), encoding="utf-8")
        rc, out = run("--timeline", str(p), "--out", str(self.root))
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS", out)
        # global_prompt / segment.prompt / tl.global.prompt 多次出现应去重为 1 条
        rep = json.loads((self.root / "_视频prompt契约机器自检.json").read_text(encoding="utf-8"))
        self.assertEqual(rep["checked"], 1, out)

    def test_timeline_shots_extract(self):
        tl = {"timeline_data": {"shots": [
            {"shot": "SHOT-S001", "prompt": GOOD},
            {"shot": "SHOT-S006", "prompt": GOOD + " <Picture 1> exists."},
        ]}}
        p = self.root / "timeline_EP001_fl2v.json"
        p.write_text(json.dumps(tl, ensure_ascii=False), encoding="utf-8")
        rc, out = run("--timeline", str(p))
        self.assertEqual(rc, 1, out)
        self.assertIn("FAIL", out)

    def test_dir_batch(self):
        d = self.root / "视频试跑"
        d.mkdir()
        (d / "api_S001.json").write_text(json.dumps(api_json(GOOD), ensure_ascii=False), encoding="utf-8")
        (d / "api_S101.json").write_text(json.dumps(api_json(GOOD), ensure_ascii=False), encoding="utf-8")
        rc, out = run("--timeline", str(d))
        self.assertEqual(rc, 0, out)
        self.assertIn("检查2条", out)

    def test_cn_path(self):
        d = self.root / "相思苦试跑"
        d.mkdir()
        p = d / "prompt.txt"
        p.write_text(GOOD, encoding="utf-8")
        rc, out = run("--shot-file", str(p))
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS", out)

    def test_empty_input_fails(self):
        rc, out = run()
        self.assertEqual(rc, 2, out)
        self.assertIn("未提供", out)

    def test_missing_file_fails(self):
        rc, out = run("--shot-file", str(self.root / "nope.txt"))
        self.assertEqual(rc, 2, out)
        self.assertIn("不存在", out)

    def test_false_positive_english_no_text(self):
        """英文 natural prompt 含 'no text' 不算元描述污染。"""
        p = write_txt(self.root, "A quiet room. Soft light. No text on walls. No watermark. Subtitles are added in post.")
        rc, out = run("--shot-file", str(p))
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS", out)

    def test_burn_word_in_no_burn_tail_no_false_positive(self):
        """禁烧字尾句含 'subtitles burned' 不该被 BURN_MARKERS 误判（BURN 只匹配中文指令）。"""
        p = write_txt(self.root, "She smiles. No text, no watermark, no subtitles burned into the image.")
        rc, out = run("--shot-file", str(p))
        self.assertEqual(rc, 0, out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
