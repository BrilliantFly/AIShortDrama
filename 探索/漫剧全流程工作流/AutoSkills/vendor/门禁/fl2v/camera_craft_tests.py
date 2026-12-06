#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""电影运镜体检回归测试（check_camera_craft.py）。

运行：python h3_lint/camera_craft_tests.py
无第三方依赖（unittest 标准库），不连 ComfyUI、不写方案文件。

覆盖点：
  1. 景别解析：长词优先、**独立「近景」不可合并进「中近景」**
  2. 五个维度的检出能力（反向验证：造错必须能检出）
  3. 降级开关的边界：能降级的降、不该降的挡
  4. 改对必须不再报（工具不得误报）
  5. 真实项目东方不败的判定必须与分镜原文一致

补建原因（2026-11-30）：本工具此前**无任何回归测试覆盖**，
而 r2v 侧同类工具的回归测试曾抓出词表缺陷（把「近景」也归 MCU）。
fl2v 侧的词表当时同样缺「近景」映射——若不加新维度，
用「近景」落点的项目会被误报成「全片无任何近景/特写」。
"""
from __future__ import annotations

import importlib.util
import io
import contextlib
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, "check_camera_craft.py")

_spec = importlib.util.spec_from_file_location("check_camera_craft", TARGET)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

size_in_diag = _mod.size_in_diag
moves_in = _mod.moves_in
shot_key = _mod.shot_key


def run_tool(sb_text: str, pr_text: str, *extra: str) -> tuple[int, str]:
    """在临时文件上跑工具，返回 (exit_code, stdout)。"""
    with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8",
                                     delete=False, newline="") as f:
        f.write(sb_text)
        sb_path = f.name
    with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8",
                                     delete=False, newline="") as f:
        f.write(pr_text)
        pr_path = f.name
    try:
        old_argv = sys.argv
        sys.argv = ["check_camera_craft.py", sb_path, pr_path] + list(extra)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                rc = _mod.main()
            except SystemExit as e:
                rc = e.code if isinstance(e.code, int) else 1
        return rc, buf.getvalue()
    finally:
        sys.argv = old_argv
        os.unlink(sb_path)
        os.unlink(pr_path)


#: 一份最小可用分镜 + 配套提示词
def make_pair(sizes: list[str], focals: list[str] | None = None,
              focus: bool = True, moves: list[str] | None = None) -> tuple[str, str]:
    """生成 (分镜, 提示词)。

    focus=True 时每镜都设计并落地焦点转移。
    moves  控制每镜运镜意图（默认交替「缓推/固定」，避免额外触发
           「运镜种类单一」那个 ERROR 维度而干扰被测维度）。
    """
    focals = focals or ["35mm"] * len(sizes)
    moves = moves or ["缓推", "固定"] * 3
    sb = ["# 测试分镜", ""]
    pr = ["# 测试提示词", ""]
    for i, (sz, fc) in enumerate(zip(sizes, focals), 1):
        sid = f"SHOT-S{i:03d}"
        mid = f"MOTION-DFBZJ-{i:03d}"
        mv = moves[(i - 1) % len(moves)]
        cam_en = ("The camera pushes in with small amplitude at slow speed"
                  if mv == "缓推" else
                  "The camera holds a static shot with no push")
        sb += [
            f"## {sid} · 镜{i}",
            "",
            f"- 景别：{sz}，{fc}。",
            f"- 焦点：{'A → B' if focus else '无'}。",
            "【导演运镜诊断】",
            f"- 运镜意图：**{mv}**。",
            f"- 焦点：{'A → B' if focus else '无'}。",
            "",
        ]
        dd = (f"> detailed_description: [Shot {i}] {cam_en}, "
              f"{sz} framing; "
              + ("The focus shifts from A to B." if focus else "Static composition.")
              + " Motion stays still.")
        pr += [
            f"## {mid}",
            "",
            f"- 分镜：{sid}",
            "",
            "### 可复制提示词",
            "",
            dd,
            "",
        ]
    return "\n".join(sb), "\n".join(pr)


class SizeParsingTests(unittest.TestCase):
    """景别解析：长词优先，「近景」独立。"""

    def test_close_up_not_matched_by_medium_close_up(self):
        self.assertEqual(size_in_diag("- 景别：中近景双人，35mm。"), "MCU")
        self.assertEqual(size_in_diag("- 景别：胸部以上，35mm。"), "MCU")

    def test_near_shot_is_independent(self):
        """「近景」是独立景别 NC，不可与「中近景」MCU 合并。"""
        self.assertEqual(size_in_diag("- 景别：近景，50mm。"), "NC")
        self.assertNotEqual(size_in_diag("- 景别：近景，50mm。"),
                            size_in_diag("- 景别：中近景，50mm。"))

    def test_full_body_variants(self):
        for t in ("全身中景", "全身景", "全身"):
            self.assertEqual(size_in_diag(f"- 景别：{t}，35mm。"), "FS", t)

    def test_long_before_short(self):
        self.assertEqual(size_in_diag("- 景别：大远景，16mm。"), "ELS")
        self.assertEqual(size_in_diag("- 景别：大特写，100mm。"), "ECU")

    def test_medium_wide_before_medium(self):
        self.assertEqual(size_in_diag("- 景别：中全景，35mm。"), "MS")


class CloseupLandingTests(unittest.TestCase):
    """维度 1b：缺特写落点。"""

    def test_detect_missing_closeup_landing(self):
        """全片无近景/特写且无焦点转移 → 必须报错。"""
        sb, pr = make_pair(["全身中景"] * 5, focus=False)
        rc, out = run_tool(sb, pr)
        self.assertEqual(rc, 1, out)
        self.assertIn("高潮没有落点", out)

    def test_focus_shift_downgrades_to_warning(self):
        """全片无近景/特写但有焦点转移 → 降级为提醒（焦点承担了落点）。"""
        sb, pr = make_pair(["全身中景"] * 5, focus=True)
        rc, out = run_tool(sb, pr)
        self.assertIn("无任何近景/特写", out)
        self.assertIn("焦点转移", out)
        # 有焦点转移时不应报 ERROR（该维度降级为提醒）
        self.assertNotIn("高潮没有落点", out)

    def test_closeup_shot_satisfies_landing(self):
        """有一镜特写 → 缺特写落点检查完全不报。"""
        sb, pr = make_pair(["全身中景", "全身中景", "特写", "全身中景", "全身中景"],
                           focus=False)
        rc, out = run_tool(sb, pr)
        self.assertNotIn("无任何近景/特写", out)

    def test_near_shot_counts_as_landing(self):
        """「近景」也算落点——回归测试抓到过把「近景」漏判的词表缺陷。"""
        sb, pr = make_pair(["全身中景", "全身中景", "近景", "全身中景", "全身中景"],
                           focus=False)
        rc, out = run_tool(sb, pr)
        self.assertNotIn("无任何近景/特写", out)
        self.assertIn("NC", out)


class DowngradeBoundaryTests(unittest.TestCase):
    """降级开关的边界：能降的降、不该降的挡。"""

    def test_allow_single_size_downgrades_closeup_landing(self):
        """--allow-single-size 同时降级「全片同一景别」与「缺特写落点」。"""
        # 运镜也要有变化，否则会额外触发「运镜种类单一」那个 ERROR 维度
        sb, pr = make_pair(["全身中景"] * 5, focus=False,
                           moves=["缓推", "固定", "缓推", "固定", "缓推"])
        rc, out = run_tool(sb, pr, "--allow-single-size")
        self.assertEqual(rc, 0, out)
        # 但提醒仍必须可见，不能静默吞掉
        self.assertIn("无任何近景/特写", out)
        self.assertIn("全是同一景别", out)

    def test_unparseable_sizes_still_block(self):
        """一条景别都解析不出来 → 必须阻断（解析失败 ≠ 没问题）。"""
        sb = ["# 测试分镜", ""]
        pr = ["# 测试提示词", ""]
        for i in range(1, 4):
            sb += [f"## SHOT-S{i:03d} · 镜{i}", "", "- 对白：某人说了句话。", ""]
            pr += [f"## MOTION-DFBZJ-{i:03d}", "", f"- 分镜：SHOT-S{i:03d}", "",
                   "### 可复制提示词", "",
                   "> detailed_description: [Shot 1] A still composition. Motion stays still.",
                   ""]
        rc, out = run_tool("\n".join(sb), "\n".join(pr), "--allow-single-size")
        self.assertEqual(rc, 1, out)
        self.assertIn("都没解析出景别", out)

    def test_focus_landing_rate_cannot_be_exempted(self):
        """焦点转移落地率是可自动判定的硬项，任何开关都不能豁免。"""
        sb, pr = make_pair(["全身中景", "特写"], focus=True)
        # 把提示词里的焦点句去掉 → 落地率 0/2 → 必须阻断
        pr = pr.replace("The focus shifts from A to B.", "Static composition.")
        rc, out = run_tool(sb, pr, "--allow-single-size", "--allow-negative-move")
        self.assertEqual(rc, 1, out)
        self.assertIn("焦点转移落地率", out)


class MoveParsingTests(unittest.TestCase):
    """运镜词表：多义词处理（缺陷 38/39 相邻区域）。"""

    def test_ambiguous_push_with_fixed_word(self):
        """「推进」指情节推进 + 同段有「机位锁死」→ STATIC。"""
        txt = "固定：坏掉的灯母题镜，机位锁死，仅靠灯灭与按两次开关推进；"
        self.assertEqual(moves_in(txt), {"STATIC"})

    def test_explicit_push_wins_over_quoted_fixed(self):
        """明确推镜词优先——FIXED 可能是在引用旧提示词的问题。"""
        txt = ("原设计写固定但诊断判定应缓推；提示词此前 camera locked "
               "属运镜未落地，需改 slow push。")
        self.assertEqual(moves_in(txt), {"PUSH"})

    def test_shot_key_supports_insert_shot_suffix(self):
        """插入镜字母后缀必须能对齐（缺陷 38）。"""
        self.assertEqual(shot_key("SHOT-S003"), "3")
        self.assertEqual(shot_key("MOTION-DFBZJ-003"), "3")
        self.assertEqual(shot_key("SHOT-S003B"), "3B")
        self.assertEqual(shot_key("MOTION-DFBZJ-003B"), "3B")


class RealDataTests(unittest.TestCase):
    """真实项目东方不败：判定必须与分镜原文一致。"""

    def test_real_project_consistent(self):
        path = "F:/AIShortDrama/5_漫剧/东方不败名场面-流程测试/分镜/分镜.md"
        ppath = "F:/AIShortDrama/5_漫剧/东方不败名场面-流程测试/分镜/视频提示词.md"
        if not (os.path.isfile(path) and os.path.isfile(ppath)):
            self.skipTest("真实项目不在本机")
        old_argv = sys.argv
        sys.argv = ["check_camera_craft.py", path, ppath]
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = _mod.main()
        finally:
            sys.argv = old_argv
        out = buf.getvalue()
        # 焦点落地率必须 100%（这是已验证过的能力，不能因本次改动退化）
        self.assertIn("焦点转移: 设计 5 镜，落地 5 镜（100%）", out)
        # 运镜分布必须是 PUSH×2 / STATIC×3（改 S005 为固定机位后的真实值）
        self.assertIn("'PUSH': 2", out)
        self.assertIn("'STATIC': 3", out)
        # 全片 FS → 缺特写落点必须被报出（该片确实没有特写镜）
        self.assertIn("无任何近景/特写", out)
        # 且因为它有 5 镜焦点转移，该维度应降级为提醒而非 ERROR
        self.assertIn("焦点转移承担注意力落点", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
