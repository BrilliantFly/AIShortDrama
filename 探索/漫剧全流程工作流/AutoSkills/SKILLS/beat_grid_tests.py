#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""beat_grid_tests.py — check_beat_grid.py 回归测试（自有测试，不读 vendor）。

覆盖：干净网格 / 6 个 ERROR / 6 个 WARN / --strict 升级 / SKIP / FAIL-closed /
中文入出帧写法 / JSON plan。运行：python SKILLS/beat_grid_tests.py，全绿退出 0。
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FAILED: list[str] = []


def run(script: str, *args: str) -> tuple[int, str]:
    p = subprocess.run([sys.executable, str(HERE / script), *args],
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, (p.stdout + p.stderr)


def check(name: str, cond: bool, detail: str = "") -> None:
    if cond:
        print(f"  ok   {name}")
    else:
        FAILED.append(name)
        print(f"  FAIL {name}  {detail.strip()}")


def with_text(text: str, suffix: str = ".md") -> str:
    f = tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False, encoding="utf-8")
    f.write(text)
    f.close()
    return f.name


G = "- 节拍网格：bpm=120,offset=0,fps=24,meter=4"


def cut(no: str, start: int, end: int, extra: str = "", grid: str = G) -> str:
    return (f"## CUT-{no}\n- 入出帧：from={start},to={end}\n{grid}\n{extra}\n")


CLEAN = with_text(cut("01", 0, 48) + cut("02", 48, 96) + cut("03", 96, 144))

print("== check_beat_grid ==")

# 1 干净网格稿
code, out = run("check_beat_grid.py", "--plan", CLEAN)
check("grid: 干净网格稿 PASS", code == 0 and "PASS" in out, out)

# 2 OFF_GRID
OFF = with_text(cut("01", 5, 48) + cut("02", 48, 96) + cut("03", 96, 144))
code, out = run("check_beat_grid.py", "--plan", OFF)
check("grid: OFF_GRID ERROR", code == 1 and "OFF_GRID" in out, out)

# 3 SHORT_READ
SHORT = with_text(
    cut("01", 0, 12, "- 画面文字：这是一段很长的屏显文字用来测试阅读时间是否足够")
    + cut("02", 12, 144))
code, out = run("check_beat_grid.py", "--plan", SHORT)
check("grid: SHORT_READ ERROR", code == 1 and "SHORT_READ" in out, out)

# 4 GAP_OR_OVERLAP
GAP = with_text(cut("01", 0, 48) + cut("02", 52, 96) + cut("03", 96, 144))
code, out = run("check_beat_grid.py", "--plan", GAP)
check("grid: GAP_OR_OVERLAP ERROR", code == 1 and "GAP_OR_OVERLAP" in out, out)

# 5 SFX_LATE
SFX = with_text(cut("01", 0, 48, "- 音效：impact.wav（peak=@50）")
                + cut("02", 48, 96) + cut("03", 96, 144))
code, out = run("check_beat_grid.py", "--plan", SFX)
check("grid: SFX_LATE ERROR", code == 1 and "SFX_LATE" in out, out)

# 6 PAST_SONG
code, out = run("check_beat_grid.py", "--plan", CLEAN, "--song-frames", "100")
check("grid: PAST_SONG ERROR", code == 1 and "PAST_SONG" in out, out)

# 7 ENDS_MID_PHRASE
PHRASE = with_text(cut("01", 0, 48) + cut("02", 48, 96) + cut("03", 96, 120))
code, out = run("check_beat_grid.py", "--plan", PHRASE)
check("grid: ENDS_MID_PHRASE ERROR", code == 1 and "ENDS_MID_PHRASE" in out, out)

# 8 W7 BIG_OFF_BAR（k=5，非强拍；from=60 仍在网格上）
BAR = with_text(cut("01", 0, 60) + cut("02", 60, 96, "- 重音：是") + cut("03", 96, 144))
code, out = run("check_beat_grid.py", "--plan", BAR)
check("grid: BIG_OFF_BAR WARN 不阻断", code == 0 and "BIG_OFF_BAR" in out, out)

# 9 W8 ACCENT_FLOOD（30s 内 4 次重音）
FLOOD = with_text(cut("01", 0, 48, "- 重音：是") + cut("02", 48, 96, "- 重音：是")
                  + cut("03", 96, 144, "- 重音：是") + cut("04", 144, 192, "- 重音：是")
                  + cut("05", 192, 240))
code, out = run("check_beat_grid.py", "--plan", FLOOD)
check("grid: ACCENT_FLOOD WARN", code == 0 and "ACCENT_FLOOD" in out, out)

# 10 W10 HIT_UNDER_VOICE
VOICE = with_text(cut("01", 0, 48) + cut("02", 48, 96, "- 重音：是\n- 台词：「小心！」")
                  + cut("03", 96, 144))
code, out = run("check_beat_grid.py", "--plan", VOICE)
check("grid: HIT_UNDER_VOICE WARN", code == 0 and "HIT_UNDER_VOICE" in out, out)

# 11 W9 ACCENT_CROWD（两小节内两次重音）
CROWD = with_text(cut("01", 0, 48, "- 重音：是") + cut("02", 48, 96, "- 重音：是")
                  + cut("03", 96, 144))
code, out = run("check_beat_grid.py", "--plan", CROWD)
check("grid: ACCENT_CROWD WARN", code == 0 and "ACCENT_CROWD" in out, out)

# 12 W11 STALL（同画面 + 前段 144 帧 = 6s）
STALL = with_text(cut("01", 0, 144, "- 画面：雨夜街口，她转身。")
                  + cut("02", 144, 192, "- 画面：雨夜街口，她转身。"))
code, out = run("check_beat_grid.py", "--plan", STALL)
check("grid: STALL WARN", code == 0 and "STALL" in out, out)

# 13 W12 LOW_CONFIDENCE
LOW = with_text(cut("01", 0, 48, grid=G + ",confidence=0.42")
                + cut("02", 48, 96, grid=G + ",confidence=0.42")
                + cut("03", 96, 144, grid=G + ",confidence=0.42"))
code, out = run("check_beat_grid.py", "--plan", LOW)
check("grid: LOW_CONFIDENCE WARN", code == 0 and "LOW_CONFIDENCE" in out, out)

# 14 --strict 升级 WARN 为 ERROR
code, out = run("check_beat_grid.py", "--plan", BAR, "--strict")
check("grid: --strict WARN 升 ERROR", code == 1 and "[strict]" in out and "BIG_OFF_BAR" in out, out)

# 15 全无网格声明 → SKIP
NOGRID = with_text("## CUT-01\n- 入出帧：from=0,to=48\n"
                   "## CUT-02\n- 入出帧：from=48,to=96\n")
code, out = run("check_beat_grid.py", "--plan", NOGRID)
check("grid: 无网格 SKIP", code == 0 and "SKIP: 无网格声明，本门禁 opt-in 未启用" in out, out)

# 16~19 FAIL-closed
code, out = run("check_beat_grid.py", "--plan", str(HERE / "不存在的剪辑单.md"))
check("grid: 文件缺失 FAIL-closed", code == 1 and "FAIL-closed" in out, out)

BADG = with_text(cut("01", 0, 48, grid="- 节拍网格：bpm=0,offset=0,fps=24,meter=4"))
code, out = run("check_beat_grid.py", "--plan", BADG)
check("grid: bpm<=0 FAIL-closed", code == 1 and "FAIL-closed" in out, out)

NOCUT = with_text("# 随便一份文档\n没有 CUT 段。\n")
code, out = run("check_beat_grid.py", "--plan", NOCUT)
check("grid: 无 CUT 段 FAIL-closed", code == 1 and "FAIL-closed" in out, out)

HALF = with_text(f"## CUT-01\n- 入出帧：from=0\n{G}\n")
code, out = run("check_beat_grid.py", "--plan", HALF)
check("grid: 入出帧半边 FAIL-closed", code == 1 and "FAIL-closed" in out, out)

# 20 中文写法（入帧: / 入帧= / 入帧：）
ZH = with_text("## CUT-01\n- 入出帧：入帧:0 出帧:48\n" + G + "\n"
               "## CUT-02\n- 入出帧：入帧=48，出帧=96\n" + G + "\n"
               "## CUT-03\n- 入出帧：入帧：96 出帧：144\n" + G + "\n")
code, out = run("check_beat_grid.py", "--plan", ZH)
check("grid: 中文等号/冒号写法兼容", code == 0 and "PASS" in out, out)

# 21~22 JSON plan
PLAN = {"song": {"bpm": 120, "offset": 0, "meter": 4, "confidence": 0.9}, "fps": 24,
        "shots": [{"id": "a", "from": 0, "duration": 48},
                  {"id": "b", "from": 48, "duration": 48},
                  {"id": "c", "from": 96, "duration": 48}],
        "sfx": []}
JP = with_text(json.dumps(PLAN, ensure_ascii=False), ".json")
code, out = run("check_beat_grid.py", "--json", JP)
check("grid: JSON 干净稿 PASS", code == 0 and "PASS" in out, out)

PLAN["shots"][1]["from"] = 50
JP2 = with_text(json.dumps(PLAN, ensure_ascii=False), ".json")
code, out = run("check_beat_grid.py", "--json", JP2)
check("grid: JSON OFF_GRID ERROR", code == 1 and "OFF_GRID" in out, out)

# 23~29 第三轮类型片审计 A 档：豁免词（蒙太奇段/调度长镜/音乐主导段）
print("== 第三轮审计 A 档豁免词 ==")

# 23 蒙太奇段：重音密集 + 同画面重复 → W8/W11 均不报
MONT = (cut("01", 0, 144, "- 画面：雨夜街口，她转身。\n- 重音：是\n- 备注：蒙太奇段（快剪重复）")
        + cut("02", 144, 192, "- 画面：雨夜街口，她转身。\n- 重音：是\n- 备注：蒙太奇段（快剪重复）")
        + cut("03", 192, 240, "- 重音：是\n- 备注：蒙太奇段（快剪重复）")
        + cut("04", 240, 288, "- 重音：是\n- 备注：蒙太奇段（快剪重复）"))
code, out = run("check_beat_grid.py", "--plan", with_text(MONT))
check("豁免: 蒙太奇段跳过 W8/W11", code == 0 and "ACCENT_FLOOD" not in out
      and "STALL" not in out, out)

# 24 对照组：同稿去掉豁免词 → W8/W11 仍报
PLAIN = MONT.replace("- 备注：蒙太奇段（快剪重复）", "")
code, out = run("check_beat_grid.py", "--plan", with_text(PLAIN))
check("对照组: 无豁免词 W8/W11 仍报", code == 0 and "ACCENT_FLOOD" in out
      and "STALL" in out, out)

# 25 调度长镜：同画面长镜 → W11 不报
MONO = (cut("01", 0, 144, "- 画面：雨夜街口，她转身。\n- 备注：调度长镜（镜头等人物）")
        + cut("02", 144, 192, "- 画面：雨夜街口，她转身。"))
code, out = run("check_beat_grid.py", "--plan", with_text(MONO))
check("豁免: 调度长镜跳过 W11", code == 0 and "STALL" not in out, out)

# 26 映射精确性：调度长镜不豁免 W8（4 次重音仍 FLOOD）
DMONT = (cut("01", 0, 48, "- 重音：是\n- 备注：调度长镜")
         + cut("02", 48, 96, "- 重音：是\n- 备注：调度长镜")
         + cut("03", 96, 144, "- 重音：是\n- 备注：调度长镜")
         + cut("04", 144, 192, "- 重音：是\n- 备注：调度长镜"))
code, out = run("check_beat_grid.py", "--plan", with_text(DMONT))
check("映射: 调度长镜不豁免 W8", code == 0 and "ACCENT_FLOOD" in out, out)

# 27 音乐主导段：重音压台词 + 重音密集 → W10/W8 均不报
MUSIC = (cut("01", 0, 48, "- 重音：是\n- 台词：「听。」\n- 备注：音乐主导段（音乐压倒画面）")
         + cut("02", 48, 96, "- 重音：是\n- 备注：音乐主导段")
         + cut("03", 96, 144, "- 重音：是\n- 备注：音乐主导段")
         + cut("04", 144, 192, "- 重音：是\n- 备注：音乐主导段"))
code, out = run("check_beat_grid.py", "--plan", with_text(MUSIC))
check("豁免: 音乐主导段跳过 W10/W8", code == 0 and "HIT_UNDER_VOICE" not in out
      and "ACCENT_FLOOD" not in out, out)

# 28 映射精确性：蒙太奇段不豁免 W10（重音压台词仍提示）
MVOICE = (cut("01", 0, 48) + cut("02", 48, 96, "- 重音：是\n- 台词：「小心！」\n- 备注：蒙太奇段")
          + cut("03", 96, 144))
code, out = run("check_beat_grid.py", "--plan", with_text(MVOICE))
check("映射: 蒙太奇段不豁免 W10", code == 0 and "HIT_UNDER_VOICE" in out, out)

# 29 豁免段 ERROR 不豁免：蒙太奇段含 OFF_GRID 仍 FAIL
MERR = (cut("01", 5, 48, "- 备注：蒙太奇段") + cut("02", 48, 96) + cut("03", 96, 144))
code, out = run("check_beat_grid.py", "--plan", with_text(MERR))
check("豁免段 ERROR 仍报（OFF_GRID 不豁免）", code == 1 and "OFF_GRID" in out, out)

print()
if FAILED:
    print(f"FAILED {len(FAILED)}: {FAILED}")
    sys.exit(1)
print("ALL PASS")
