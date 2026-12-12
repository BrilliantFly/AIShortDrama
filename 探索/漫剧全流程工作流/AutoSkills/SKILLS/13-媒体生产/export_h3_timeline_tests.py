#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""export_h3_timeline.py 的机械门与双路线装配测试。"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
SCRIPT = HERE / "export_h3_timeline.py"

FIXTURE = """# EP001 视频提示词

## MOTION-EP001-001 · 拐角相遇

- 分镜：SHOT-EP001-001
- 时长：5s
- 生成方式：图生视频
- 输入参考图：PLAN-SHOT-START（顺序：1）· 起始帧《SHOT-EP001-001.png》；PLAN-SD-SHEET（顺序：2）· 男主三视图《IMG-SD.png》；PLAN-CORRIDOR（顺序：3）· 场景板《IMG-CORRIDOR.png》。
- 参考音频：LINWAN 固定声音参考（Audio 1）。
- 起始帧：夜晚走廊空镜。
- 终点：两人对望。

### 可复制提示词
> subject_definitions: <Picture 1> is the corridor.
> summary: They freeze facing each other.
> overall_soundscape: no speech.

## MOTION-EP001-002 · 好久不见

- 分镜：SHOT-EP001-002
- 时长：4.25s
- 生成方式：图生视频
- 输入参考图：PLAN-SHOT-START（顺序：1）· 起始帧《SHOT-EP001-002.png》。
- 参考音频：REF-LW-VOICE（顺序：1）· EP001/audio/linwan.wav《林晚声音参考》（用途：音色；角色：林晚；控制：音色、共鸣；不得控制：台词、语气、情绪）
- 状态链：起始帧 → 递汽水悬停（1 句台词）

### 可复制提示词
> subject_definitions: <Picture 1> is the two-shot.
> summary: LINWAN greets him softly; 「好久不见」 is her only line.
> overall_soundscape: her voice close and clear.
"""

# N12 实战产物格式：中文「秒」+括号尾注，且「生成档 N 帧」为网格权威值（F50）
FIXTURE_N12 = """# EP001 视频提示词

## MOTION-S001 · 空教室定场

- 分镜：SHOT-S001
- 时长：3.0 秒（生成档 73 帧 / 3.042s，网格对齐）
- 生成方式：图生视频（fl2v，首帧像素锁）
- 输入参考图：PLAN-SHOT-START（顺序：1）· 起始帧《EP001/frames/SHOT-S001.png》。

### 可复制提示词
> subject_definitions: <Picture 1> is the opening frame anchor.
> summary: Dust motes drift through hot light.

## MOTION-S002 · 黑板死线

- 分镜：SHOT-S002
- 时长：2.5 秒（生成档 56 帧 / 2.333s，网格对齐）
- 生成方式：图生视频（fl2v，首帧像素锁）
- 输入参考图：PLAN-SHOT-START（顺序：1）· 起始帧《EP001/frames/SHOT-S002.png》。

### 可复制提示词
> subject_definitions: <Picture 1> is the blackboard.
> summary: Chalk words sharp.
"""

PASSED = []


def run_cli_on(text: str, route: str, extra: list[str]) -> tuple[int, dict, str]:
    with tempfile.TemporaryDirectory() as td:
        md = pathlib.Path(td) / "视频提示词.md"
        md.write_text(text, encoding="utf-8")
        out = pathlib.Path(td) / "timeline.json"
        cmd = [sys.executable, str(SCRIPT), str(md), "--route", route, "-o", str(out)] + extra
        r = subprocess.run(cmd, text=True, capture_output=True, encoding="utf-8")
        doc = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
        return r.returncode, doc, (r.stdout or "") + (r.stderr or "")


def run_cli(route: str, extra: list[str]) -> tuple[int, dict, str]:
    return run_cli_on(FIXTURE, route, extra)
    with tempfile.TemporaryDirectory() as td:
        md = pathlib.Path(td) / "视频提示词.md"
        md.write_text(FIXTURE, encoding="utf-8")
        out = pathlib.Path(td) / "timeline.json"
        cmd = [sys.executable, str(SCRIPT), str(md), "--route", route, "-o", str(out)] + extra
        r = subprocess.run(cmd, text=True, capture_output=True, encoding="utf-8")
        doc = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
        return r.returncode, doc, (r.stdout or "") + (r.stderr or "")


def test(name: str, cond: bool, detail: str = "") -> None:
    PASSED.append((name, cond, detail))
    print(("PASS" if cond else "FAIL") + " - " + name + ((" :: " + detail) if detail and not cond else ""))


def main() -> int:
    # ---- fl2v ----
    rc, doc, log = run_cli("fl2v", ["--image-root", "EP001/frames"])
    tl = doc.get("timeline_data", {})
    shots = tl.get("shots", [])
    test("fl2v: 装配 2 个 shots", len(shots) == 2, str(len(shots)))
    test("fl2v: startImage 带 image-root 全路径",
         shots and shots[0]["startImage"] == "EP001/frames/SHOT-EP001-001.png",
         shots[0]["startImage"] if shots else "")
    test("fl2v: refAudios 被剥离（伪能力）",
         all("refAudios" not in s for s in shots))
    test("fl2v: 剥离音频有告警", "剥离参考音频" in log)
    test("fl2v: 多余参考告警（index0 首帧）", "仅 index0 首帧" in log)
    test("fl2v: 非 17k+5 网格时长逐镜告警（snap 后字幕轴须重算）",
         log.count("不在 17k+5 网格") == 2, str(log.count("不在 17k+5 网格")))
    test("fl2v: route 标注", doc.get("route") == "fl2v")

    # ---- r2v ----
    rc2, doc2, log2 = run_cli("r2v", [])
    tl2 = doc2.get("timeline_data", {})
    segs = tl2.get("segments", [])
    test("r2v: 装配 2 个 segments", len(segs) == 2, str(len(segs)))
    test("r2v: refs index 1-based",
         segs and segs[0]["refs"][0]["index"] == 1 and segs[0]["refs"][1]["index"] == 2,
         json.dumps(segs[0]["refs"], ensure_ascii=False) if segs else "")
    test("r2v: 带路径参考音频进 refAudios 且无 index 字段",
         segs and segs[1]["refAudios"] == [{"audioFile": "EP001/audio/linwan.wav"}],
         json.dumps(segs[1]["refAudios"], ensure_ascii=False) if segs else "")
    test("r2v: 无路径参考音频报 gate（需回填 VID-27 行）", "无路径" in log2)
    test("r2v: VID-27 字段内分号不被误切（带路径音频单条装载，旧式无路径行报错不装载）",
         segs and segs[1]["refAudios"] == [{"audioFile": "EP001/audio/linwan.wav"}]
         and segs[0]["refAudios"] == [],
         json.dumps([s["refAudios"] for s in segs], ensure_ascii=False) if segs else "")
    test("r2v: 120 帧非 17 倍数报错并给最近合法值", "17 的倍数" in log2 and "最近合法值 119" in log2)
    test("r2v: length 记录原始帧数", segs and segs[0]["length"] == 120)
    test("r2v: totalFrames 求和", doc2.get("totalFrames") == 120 + 102, str(doc2.get("totalFrames")))
    test("r2v: 默认 global_prompt 留空档告警", "global_prompt 留空" in log2)

    # ---- 场景圣经档 ----
    rc3, doc3, log3 = run_cli("r2v", ["--scene-bible", "夜晚系馆走廊，木质安全门在画面右。"])
    g = doc3.get("timeline_data", {}).get("global", {})
    test("r2v: 场景圣经档 global.prompt+commonEnabled",
         g.get("commonEnabled") is True and "走廊" in g.get("prompt", ""), str(g))

    # ---- strict ----
    rc4, _, log4 = run_cli("r2v", ["--strict"])
    test("r2v: strict 模式 gate 失败非零退出", rc4 != 0, str(rc4))

    # ---- 剧本外台词机械门 ----
    bad = FIXTURE.replace("「好久不见」", "「好久不见啊老同学」和「第二句」再加「第三句」")
    with tempfile.TemporaryDirectory() as td:
        md = pathlib.Path(td) / "bad.md"
        md.write_text(bad, encoding="utf-8")
        out = pathlib.Path(td) / "t.json"
        r = subprocess.run([sys.executable, str(SCRIPT), str(md), "--route", "fl2v",
                            "-o", str(out)], text=True, capture_output=True, encoding="utf-8")
        test("机械门: 「」超 1 对报错", "每段 ≤1 对" in (r.stdout or ""), r.stdout or "")

    # ---- 2026-12-12 引号口径订正：同一句台词在 detailed+soundscape 双写 + 地点标记不算多句 ----
    DUP_FIXTURE = """# EP001 视频提示词

## MOTION-S001 · 双写台词

- 分镜：SHOT-S001
- 时长：4.25s
- 生成方式：图生视频
- 输入参考图：PLAN-SHOT-START（顺序：1）· 起始帧《SHOT-S001.png》。

### 可复制提示词
> subject_definitions: <Picture 1> is the opening frame.
> summary: 问候.
> detailed_description: 地点「IMG-LOC-CLASSROOM」; 「好久不见」 said on screen, lip-sync exact.
> overall_soundscape: 台词：「好久不见」.
"""
    with tempfile.TemporaryDirectory() as td:
        md = pathlib.Path(td) / "dup.md"
        md.write_text(DUP_FIXTURE, encoding="utf-8")
        out = pathlib.Path(td) / "dup.json"
        r = subprocess.run([sys.executable, str(SCRIPT), str(md), "--route", "fl2v",
                            "-o", str(out)], text=True, capture_output=True, encoding="utf-8")
        test("引号口径: 同一句双写+地点标记不算多句（无 FAIL）",
             "GATE-FAIL" not in (r.stdout or "") and "每段 ≤1 对" not in (r.stdout or ""),
             r.stdout or "")
    # 多句不同台词仍必须报错（新口径下 detailed_description 里放两句）
    MULTI_FIXTURE = DUP_FIXTURE.replace(
        "「好久不见」 said on screen, lip-sync exact.",
        "「好久不见」 and 「你来了」 both said on screen.")
    with tempfile.TemporaryDirectory() as td:
        md = pathlib.Path(td) / "multi.md"
        md.write_text(MULTI_FIXTURE, encoding="utf-8")
        out = pathlib.Path(td) / "multi.json"
        r = subprocess.run([sys.executable, str(SCRIPT), str(md), "--route", "fl2v",
                            "-o", str(out)], text=True, capture_output=True, encoding="utf-8")
        test("引号口径: 两句不同台词仍报错（防吞字原意保留）",
             "每段 ≤1 对" in (r.stdout or ""), r.stdout or "")

    # ---- F50: N12 实战产物时长格式（中文秒 + 括号尾注 + 生成档帧数优先）----
    rc5, doc5, log5 = run_cli_on(FIXTURE_N12, "fl2v", [])
    shots5 = doc5.get("timeline_data", {}).get("shots", [])
    test("F50: N12 中文秒+括号尾注格式解析出 2 镜", len(shots5) == 2, str(len(shots5)))
    test("F50: 无「缺时长」gate（旧正则会 2 镜全 FAIL）", "缺「时长」" not in log5, log5[:200])
    test("F50: 生成档帧数优先反推时长 73/24≈3.042 而非展示 3.0",
         shots5 and abs(shots5[0]["durationSec"] - 73 / 24) < 1e-9,
         str(shots5[0]["durationSec"]) if shots5 else "")
    test("F50: 73/56 帧合法 17k+5 网格零误报",
         "不在 17k+5 网格" not in log5, log5[:200])
    test("F50: 旧式 5s/4.25s 格式仍兼容（回归）", len(shots) == 2 and 4.25 in
         [s["durationSec"] for s in shots], str([s["durationSec"] for s in shots]))

    failed = [p for p in PASSED if not p[1]]
    print(f"\n{len(PASSED) - len(failed)}/{len(PASSED)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
