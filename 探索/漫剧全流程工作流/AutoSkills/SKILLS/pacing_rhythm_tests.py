#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pacing_rhythm_tests.py — check_pacing_rhythm.py 回归测试（自有，不读 vendor）。

覆盖：干净稿 / W1 镜均 / W2 镜数 / W3 短镜簇 / W4 硬切率 / --strict / 蒙太奇豁免 /
无转场 SKIP / FAIL-closed（文件缺失·无有效镜）/ 入出点推导 / CSV / JSON。
运行：python SKILLS/pacing_rhythm_tests.py，全绿退出 0。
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


def plan(durs: list[float], soft: bool = False, extra: str = "") -> str:
    out = []
    for i, d in enumerate(durs, 1):
        trans = "- 转场：出|入 · dissolve · 12帧\n" if soft else ""
        out.append(f"## CUT-{i:02d}\n- 时长：{d}s\n{trans}{extra}")
    return "".join(out)


print("== check_pacing_rhythm ==")

# 1 干净稿：5 镜×4s=20s，镜均4>3，镜数5≤6，无短簇，无转场SKIP
CLEAN = with_text(plan([4, 4, 4, 4, 4]))
code, out = run("check_pacing_rhythm.py", "--plan", CLEAN)
check("干净稿 PASS（硬切率 SKIP）", code == 0 and "PASS" in out and "SKIP" in out, out)

# 2 W1 镜均过低（10 镜×2s，min-avg 3.0）
LOWAVG = with_text(plan([2] * 10))
code, out = run("check_pacing_rhythm.py", "--plan", LOWAVG)
check("W1 镜均过低 WARN", code == 0 and "W1" in out, out)

# 3 W2 镜数超预算（30 镜×3s=90s，上限 30…… 用 min-avg 4 → 上限22）
MANY = with_text(plan([3] * 30))
code, out = run("check_pacing_rhythm.py", "--plan", MANY, "--min-avg", "4.0")
check("W2 镜数超预算 WARN", code == 0 and "W2" in out, out)

# 4 W3 短镜簇（6 个 1s 连排）
CLUSTER = with_text(plan([1] * 6 + [5, 5]))
code, out = run("check_pacing_rhythm.py", "--plan", CLUSTER)
check("W3 短镜簇 WARN", code == 0 and "W3" in out, out)

# 5 W4 硬切率高（10 镜全硬切但显式声明手法=硬切，其中0个soft）
HARD = with_text("".join(
    f"## CUT-{i:02d}\n- 时长：3s\n- 转场：出|入 · 硬切 · 0帧\n" for i in range(1, 11)))
code, out = run("check_pacing_rhythm.py", "--plan", HARD)
check("W4 硬切率高 WARN", code == 0 and "W4" in out, out)

# 6 --strict 升 ERROR
code, out = run("check_pacing_rhythm.py", "--plan", LOWAVG, "--strict")
check("--strict 把 WARN 升 ERROR 并 rc=1", code == 1 and "[ERROR] W1" in out, out)

# 7 蒙太奇段豁免 W1/W3（全部标蒙太奇段，短镜簇不报）
MONTAGE = with_text(plan([1] * 8, extra="- 画面：蒙太奇段 训练快剪\n"))
code, out = run("check_pacing_rhythm.py", "--plan", MONTAGE)
check("蒙太奇段豁免 W1/W3", code == 0 and "W1" not in out and "W3" not in out, out)

# 8 FAIL-closed：文件不存在
code, out = run("check_pacing_rhythm.py", "--plan", "/nonexistent/nope.md")
check("FAIL-closed 文件缺失", code == 1 and "E0" in out, out)

# 9 FAIL-closed：无任何时长
EMPTY = with_text("## CUT-01\n- 画面：无时长字段\n")
code, out = run("check_pacing_rhythm.py", "--plan", EMPTY)
check("FAIL-closed 无有效镜", code == 1 and "E0" in out, out)

# 10 入出点推导时长（0→4 等，镜均4）
INOUT = with_text("".join(
    f"## CUT-{i:02d}\n- 入点: {i*4}\n- 出点: {(i+1)*4}\n" for i in range(5)))
code, out = run("check_pacing_rhythm.py", "--plan", INOUT)
check("入出点推导时长", code == 0 and "镜均=4" in out, out)

# 11 分镜 md 输入
MD = with_text("".join(f"- 镜号 SHOT-{i:03d}\n- 时长：4s\n" for i in range(1, 6)))
code, out = run("check_pacing_rhythm.py", "--md", MD)
check("分镜 md 输入 PASS", code == 0 and "镜数=5" in out, out)

# 12 CSV 输入（无转场列 → SKIP）
CSVP = with_text("shot,duration\n001,4\n002,4\n003,4\n", ".csv")
code, out = run("check_pacing_rhythm.py", "--csv", CSVP)
check("CSV 输入 + 无转场 SKIP", code == 0 and "镜数=3" in out and "SKIP" in out, out)

# 13 JSON 输入
JP = with_text(json.dumps({"segments": [{"id": i, "duration": 4} for i in range(5)]}), ".json")
code, out = run("check_pacing_rhythm.py", "--json", JP)
check("JSON 输入 PASS", code == 0 and "镜数=5" in out, out)

# 14 互斥输入报错
code, out = run("check_pacing_rhythm.py", "--plan", CLEAN, "--csv", CSVP)
check("互斥输入报错", code != 0, out)

if FAILED:
    print(f"\n结果：{len(FAILED)} 项 FAILED → {FAILED}")
    sys.exit(1)
print("\n结果：全绿 PASS（14 项）")
