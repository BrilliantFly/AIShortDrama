#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""deslop_tests.py — check_deslop_lint.py 回归测试（子进程调用式）。

覆盖（11 项）：
  干净文本 PASS / 套话命中 ERROR / 同句 ack 附理由豁免 / ack 空理由仍 ERROR /
  --ack 全局理由豁免 / 白名单逐句豁免 / 白名单不关整类检查 /
  advisory 仅 WARN / 文件缺失 FAIL-closed / 空文件 FAIL-closed /
  <!-- 去味:跳过 --> 注释标记豁免。

运行：python SKILLS/deslop_tests.py（全绿退出 0，任何失败退出 1）
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FAILED: list[str] = []
TMP: list[str] = []


def run(*args: str) -> tuple[int, str]:
    p = subprocess.run([sys.executable, str(HERE / "check_deslop_lint.py"), *args],
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, (p.stdout + p.stderr)


def check(name: str, cond: bool, detail: str = "") -> None:
    if cond:
        print(f"  ok   {name}")
    else:
        FAILED.append(name)
        print(f"  FAIL {name}  {detail}")


def with_file(text: str, suffix: str = ".md") -> str:
    f = tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False, encoding="utf-8")
    f.write(text)
    f.close()
    TMP.append(f.name)
    return f.name


CLEAN = "林越把茶杯放在桌上。\n他看了一眼窗外，楼下的灯亮着。\n她没有回头。\n"
CLICHE = "林越把茶杯放在桌上。仿佛整个世界都静止了。他继续往前走。\n"
TWO_CLICHES = "仿佛整个世界都静止了。他往前走。不由得倒吸一口凉气。\n"

print("=== 门禁 D：去 AI 味表达层 ===")
code, out = run("--text", with_file(CLEAN))
check("干净文本 PASS", code == 0 and "PASS" in out, out)

code, out = run("--text", with_file(CLICHE))
check("套话命中 ERROR", code == 1 and "review_required" in out and "仿佛整个世界都静止了" in out, out)

ACKED = "仿佛整个世界都静止了<!-- 去味:ack 理由:角色主观幻觉，保留 -->。他继续往前走。\n"
code, out = run("--text", with_file(ACKED))
check("同句 ack 附理由豁免", code == 0 and "已豁免" in out and "PASS" in out, out)

EMPTY_ACK = "仿佛整个世界都静止了<!-- 去味:ack 理由: -->。他继续往前走。\n"
code, out = run("--text", with_file(EMPTY_ACK))
check("ack 空理由仍 ERROR", code == 1 and "review_required" in out, out)

code, out = run("--text", with_file(CLICHE), "--ack", "角色口头禅，保留")
check("--ack 全局理由豁免", code == 0 and "PASS" in out, out)

code, out = run("--text", with_file(CLICHE), "--ack", "")
check("--ack 空理由仍 ERROR", code == 1 and "review_required" in out, out)

WL = with_file("# 允许的角色口头禅\n仿佛整个世界都静止了\n", ".txt")
code, out = run("--text", with_file(CLICHE), "--whitelist", WL)
check("白名单逐句豁免", code == 0 and "白名单字面片段" in out and "PASS" in out, out)

code, out = run("--text", with_file(TWO_CLICHES), "--whitelist", WL)
check("白名单不关整类检查（别的套话仍 ERROR）",
      code == 1 and "倒吸一口凉气" in out and "review_required" in out, out)

ADVISORY = (
    "他缓缓地推开门，兴高采烈地走进去。\n\n"
    "他缓缓地抬起头，目瞪口呆地看着眼前的一切。\n\n"
    "他缓缓地转过身，若无其事地离开。\n"
)
code, out = run("--text", with_file(ADVISORY))
check("advisory 仅 WARN", code == 0 and "W1 advisory" in out and "W2 advisory" in out, out)

code, out = run("--text", str(HERE / "no-such-text.md"))
check("文件缺失 FAIL-closed", code == 1 and "不存在" in out, out)

code, out = run("--text", with_file("   \n\n\t\n"))
check("空文件 FAIL-closed", code == 1 and "为空" in out, out)

SKIP = "<!-- 去味:跳过 -->\n" + CLICHE
code, out = run("--text", with_file(SKIP))
check("<!-- 去味:跳过 --> 注释标记豁免", code == 0 and "去味:跳过" in out and "PASS" in out, out)

for tmp in TMP:
    try:
        Path(tmp).unlink(missing_ok=True)
    except OSError:
        pass

print()
if FAILED:
    print(f"FAILED {len(FAILED)}: {FAILED}")
    sys.exit(1)
print("ALL PASS")
