#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""craft_gates_tests.py — 2026-12-06 三个电影级新门禁的回归测试。

覆盖：
  check_prompt_redline   —— 工作台语言泄漏 / 自包含 / 特效光禁词 / 风险词 / 干净稿通过
  check_timing_budget    —— 语速超长 / 40 硬顶 / 三档字数 / 降额提醒 / 开口时码 / 干净稿通过
  check_frame_pairing    —— 台账缺失 / N-1 数量 / 字段不全 / 策略非法 / 出入画同侧 /
                            头尾余量 WARN / 完整台账通过

运行：python SKILLS/craft_gates_tests.py   （全绿退出 0，任何失败退出 1）
"""
from __future__ import annotations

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
        print(f"  FAIL {name}  {detail}")


def with_md(text: str) -> str:
    f = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8")
    f.write(text)
    f.close()
    return f.name


# ---------------- check_prompt_redline ----------------
print("== check_prompt_redline ==")

DIRTY = with_md("""## SHOT-001
- 提示词：使用远景或道具主导画面，承接上一段的情绪，画面带一丝眼神光。
## SHOT-002
- 表演：她攥紧衣角。
""")
code, out = run("check_prompt_redline.py", "--plan", DIRTY)
check("redline: 脏稿 ERROR 拦截", code == 1, out)
check("redline: 报出选项列表", "选项列表" in out, out)
check("redline: 报出承接式", "承接式" in out, out)
check("redline: 报出特效光禁词", "特效光" in out, out)
check("redline: 非提示词行不扫", "表演" not in out.splitlines()[1] if len(out.splitlines()) > 1 else True, out)

CLEAN = with_md("""## SHOT-001
- 提示词：中景，她转身看向窗外，皮肤反光点在颧骨上，窗帘位移带起风。
""")
code, out = run("check_prompt_redline.py", "--plan", CLEAN)
check("redline: 干净稿 PASS", code == 0 and "PASS" in out, out)

# ---------------- check_timing_budget ----------------
print("== check_timing_budget ==")

OVER = with_md("""## SHOT-001
- 时长：6s
- 台词：「你到底想说什么，这件事从头到尾就是你一个人自导自演的一场戏罢了」
""")
code, out = run("check_timing_budget.py", "--plan", OVER)
check("timing: 语速超长 ERROR", code == 1 and "语速超长" in out, out)

HARD = with_md("""## SHOT-002
- 时长：15s
- 台词：「""" + "字" * 41 + """」
""")
code, out = run("check_timing_budget.py", "--plan", HARD)
check("timing: 40 硬顶 ERROR", code == 1 and "硬顶" in out, out)

TIER = with_md("""## SHOT-003
- 时长：10s
- 台词：「我明白了。」
""")
code, out = run("check_timing_budget.py", "--plan", TIER)
check("timing: 三档偏移 WARN 不阻断", code == 0 and "W1" in out, out)

SLOW = with_md("""## SHOT-004
- 时长：15s
- 台词：「他哽咽着把这句迟疑了很久的话终于说完，然后颤抖着低下头不敢再看她，声音很低」
""")
code, out = run("check_timing_budget.py", "--plan", SLOW)
check("timing: 降额提醒 WARN", "W2" in out, out)

TC = with_md("""## SHOT-005
- 时长：12s
- 台词：「走吧。」
""")
code, out = run("check_timing_budget.py", "--plan", TC, "--require-timecode")
check("timing: 缺开口时码 WARN", "开口时码" in out, out)

CLEAN_T = with_md("""## SHOT-006
- 时长：10s
- 台词：「我明白了。」（第2s开口，说完余波1s）
""")
code, out = run("check_timing_budget.py", "--plan", CLEAN_T, "--require-timecode")
# 10s 档 5 字 <16 → 仍 W1（区间建议），但无 ERROR
check("timing: 干净稿无 ERROR", code == 0, out)

# ---------------- check_frame_pairing ----------------
print("== check_frame_pairing ==")

MISSING = with_md("""## SHOT-001
- 镜号：SHOT-001
## SHOT-002
- 镜号：SHOT-002
""")
code, out = run("check_frame_pairing.py", "--plan", MISSING, "--shots", "2")
check("frame: 台账缺失 ERROR", code == 1 and "E1" in out, out)

BADCOUNT = with_md("""## 边界台账
| 编号 | 策略 | 出段尾帧 | 入段首帧 | 头部余量 | 尾部余量 |
|--|--|--|--|--|--|
| B1 | contrast_cut | 她出画左 | 她入画右 | 0.5s | 0.9s |
""")
code, out = run("check_frame_pairing.py", "--plan", BADCOUNT, "--shots", "3")
check("frame: N-1 不足 ERROR", code == 1 and "E2" in out, out)

BADSTRAT = with_md("""## 边界台账
| 编号 | 策略 | 出段尾帧 | 入段首帧 |
|--|--|--|--|
| B1 | 随便切 | 她出画右 | 她入画左 |
""")
code, out = run("check_frame_pairing.py", "--plan", BADSTRAT, "--shots", "2")
check("frame: 策略非法 ERROR", code == 1 and "E4" in out, out)

SAMESIDE = with_md("""## 边界台账
| 编号 | 策略 | 出段尾帧 | 入段首帧 |
|--|--|--|--|
| B1 | exact_match_continuation | 他向右走出画 | 他从右侧入画 |
""")
code, out = run("check_frame_pairing.py", "--plan", SAMESIDE, "--shots", "2")
check("frame: 出入画同侧 ERROR", code == 1 and "E5" in out, out)

NOHANDLE = with_md("""## 边界台账
| 编号 | 策略 | 出段尾帧 | 入段首帧 |
|--|--|--|--|
| B1 | contrast_cut | 她出画左 | 她入画右 |
""")
code, out = run("check_frame_pairing.py", "--plan", NOHANDLE, "--shots", "2")
check("frame: 缺余量 WARN 不阻断", code == 0 and "W1" in out, out)

GOOD = with_md("""## 边界台账
| 编号 | 策略 | 出段尾帧 | 入段首帧 | 头部余量 | 尾部余量 |
|--|--|--|--|--|--|
| B1 | exact_match_continuation | 她出画左（手仍指门） | 她入画右，手放下 | 0.5s | 0.9s |
| B2 | neutral_bridge | 空镜：门关上 | 空镜续接，灯亮 | 0.6s | 1.0s |
""")
code, out = run("check_frame_pairing.py", "--plan", GOOD, "--shots", "3")
check("frame: 完整台账 PASS", code == 0 and "PASS" in out, out)

# ---------------- summary ----------------
print()
if FAILED:
    print(f"FAILED {len(FAILED)}: {FAILED}")
    sys.exit(1)
print("ALL PASS")
