#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""continuity_gate_tests.py — check_continuity_selfcheck.py 回归测试。

覆盖：
  E1 状态互斥（湿/干）ERROR / 带变化声明豁免 / 干净稿通过
  E2 跨场景无转场 ERROR / 带转场豁免
  W1 同场景构图雷同 WARN / 有意跳切豁免
  W2 日夜光线突变 WARN / 带变化声明豁免
  W3 表情跳变（哭↔笑反向对）WARN / 变化声明豁免 / 干净稿不误报 / --strict 升 ERROR
  --report 缺失 FAIL-closed / 含 FAIL FAIL-closed / 干净报告通过
  单镜边界（不误报）

运行：python SKILLS/continuity_gate_tests.py（全绿退出 0，任何失败退出 1）
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FAILED: list[str] = []


def run(*args: str) -> tuple[int, str]:
    p = subprocess.run([sys.executable, str(HERE / "check_continuity_selfcheck.py"), *args],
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


def two_shots(a_ctrl: str, b_ctrl: str, *, a_scene="SC001", b_scene="SC001",
              a_frame="中景画左", b_frame="中景画左", extra_a="", extra_b="") -> str:
    return f"""## 场景站位 · {a_scene}

## SHOT-S001 · 甲
- 来源：{a_scene}
- 景别/机位：{a_frame}
- 视觉依据：道具「茶杯」（控制：{a_ctrl}）
{extra_a}

## 场景站位 · {b_scene}

## SHOT-S002 · 乙
- 来源：{b_scene}
- 景别/机位：{b_frame}
- 视觉依据：道具「茶杯」（控制：{b_ctrl}）
{extra_b}
"""


print("=== E1 状态互斥 ===")
code, out = run("--shots", with_md(two_shots("杯沿湿", "杯沿干")))
check("E1 湿→干无声明 ERROR", code == 1 and "E1" in out, out)
code, out = run("--shots", with_md(two_shots("杯沿湿", "杯沿干", extra_a="- 变化：杯沿由湿变干")))
check("E1 带变化声明豁免", code == 0 and "PASS" in out, out)
code, out = run("--shots", with_md(two_shots("双层杯身", "深色杯垫")))
check("E1 非互斥控制词 PASS", code == 0 and "PASS" in out, out)

print("=== E2 跨场景无转场 ===")
code, out = run("--shots", with_md(two_shots("完好", "完好", a_scene="SC001", b_scene="SC002")))
check("E2 跨场景无转场 ERROR", code == 1 and "E2" in out, out)
code, out = run("--shots", with_md(two_shots(
    "完好", "完好", a_scene="SC001", b_scene="SC002", extra_b="- 转场：scene_transition")))
check("E2 带转场豁免", code == 0 and "PASS" in out, out)

print("=== W1 构图雷同 ===")
code, out = run("--shots", with_md(two_shots("完好", "完好", a_frame="中景，画左", b_frame="中景，画左")))
check("W1 同场景构图雷同 WARN", code == 0 and "W1" in out, out)
code, out = run("--shots", with_md(two_shots(
    "完好", "完好", a_frame="中景，画左", b_frame="中景，画左", extra_b="- 转场：有意跳切")))
check("W1 有意跳切豁免", code == 0 and "W1" not in out, out)

print("=== W2 光线突变 ===")
code, out = run("--shots", with_md(two_shots(
    "完好", "完好", a_frame="日光下中景", b_frame="夜色冷光中景")))
check("W2 日→夜 WARN", code == 0 and "W2" in out, out)
code, out = run("--shots", with_md(two_shots(
    "完好", "完好", a_frame="日光下中景", b_frame="夜色冷光中景", extra_b="- 变化：入夜")))
check("W2 带变化声明豁免", code == 0 and "W2" not in out, out)

print("=== --report 人工报告 ===")
GOOD = with_md(two_shots("双层杯身", "双层杯身", a_frame="中景画左", b_frame="近景画右"))
code, out = run("--shots", GOOD, "--report", str(HERE / "no-such-report.md"))
check("report 缺失 FAIL-closed", code == 1 and "报告不存在" in out, out)
bad_report = with_md("## 连续性自检\n- 删镜测试：未通过\n")
code, out = run("--shots", GOOD, "--report", bad_report)
check("report 含未通过 FAIL-closed", code == 1 and "未通过标记" in out, out)
good_report = with_md("## 连续性自检\n- 删镜测试：通过\n- 动作匹配：通过\n")
code, out = run("--shots", GOOD, "--report", good_report)
check("report 干净稿 PASS", code == 0 and "PASS" in out, out)

print("=== 边界 ===")
code, out = run("--shots", with_md("## SHOT-S001 · 单镜\n- 来源：SC001\n- 景别/机位：全景\n"))
check("单镜不误报", code == 0 and "PASS" in out, out)
code, out = run("--shots", str(HERE / "no-such-shots.md"))
check("分镜文件不存在 FAIL", code == 1 and "不存在" in out, out)

print("=== W3 表情跳变 ===")
W3_A = "- 表演：角色伏案大哭"
W3_B = "- 表演：角色仰头大笑"
code, out = run("--shots", with_md(two_shots("完好", "完好", extra_a=W3_A, extra_b=W3_B)))
check("W3 哭→笑跨镜无声明 WARN", code == 0 and "W3" in out, out)
code, out = run("--shots", with_md(two_shots("完好", "完好", extra_a=W3_A,
                                             extra_b="- 表演：情绪转折后角色仰头大笑")))
check("W3 后镜含「情绪转折」声明豁免", code == 0 and "W3" not in out, out)
code, out = run("--shots", with_md(two_shots("完好", "完好", extra_a="- 表演：角色伏案大哭",
                                             extra_b="- 变化：表情变化由悲转喜\n- 表演：角色仰头大笑")))
check("W3 独立「变化」声明行豁免", code == 0 and "W3" not in out, out)
code, out = run("--shots", with_md(two_shots("完好", "完好")))
check("W3 干净稿（无表演跳变）不报", code == 0 and "W3" not in out, out)
code, out = run("--shots", with_md(two_shots("完好", "完好",
                                             extra_a="- 表演：角色狞笑逼近",
                                             extra_b="- 表演：角色眼角落泪")))
check("W3 狞笑→落泪反向对 WARN", code == 0 and "W3" in out, out)
code, out = run("--shots", with_md(two_shots("完好", "完好", extra_a=W3_A, extra_b=W3_B)),
                "--strict")
check("W3 --strict 升 ERROR", code == 1 and "ERROR: W3" in out, out)
code, out = run("--shots", with_md(two_shots("完好", "完好", extra_a="- 表演：角色低头不语",
                                             extra_b="- 表演：角色抬头苦笑")))
check("W3 非词对内中性表情不误报", code == 0 and "W3" not in out, out)

print("=== 第三轮审计 E3：结构重复豁免 ===")
code, out = run("--shots", with_md(two_shots(
    "完好", "完好", a_frame="中景，画左", b_frame="中景，画左",
    extra_b="- 结构重复：同构图回归，仅改茶杯位置")))
check("W1 结构重复声明豁免", code == 0 and "W1" not in out, out)
code, out = run("--shots", with_md(two_shots(
    "完好", "完好", a_frame="中景，画左", b_frame="中景，画左")))
check("W1 结构重复无声明仍报", code == 0 and "W1" in out, out)
code, out = run("--shots", with_md(two_shots(
    "完好", "完好", a_frame="中景，画左", b_frame="中景，画左",
    extra_b="- 转场：有意跳切")))
check("W1 有意跳切豁免行为不变", code == 0 and "W1" not in out, out)
code, out = run("--shots", with_md(two_shots(
    "完好", "完好", a_frame="日光下中景", b_frame="夜色冷光中景")))
check("W2 无声明仍报（CHANGE_DECL 加词不影响既有判定）", code == 0 and "W2" in out, out)

print()
if FAILED:
    print(f"FAILED {len(FAILED)}: {FAILED}")
    sys.exit(1)
print("ALL PASS")
