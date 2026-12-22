#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""outline_contract_tests.py — check_outline_contract.py 回归测试（子进程调用式）。

覆盖（13 项）：
  三字段齐全 PASS / 缺关键选择 ERROR / 含 [待补充] ERROR /
  抽象词关键选择 ERROR / --strict 词数目标缺失 ERROR / 默认 WARN 不阻断 /
  advisory 缺失仅 WARN / 文件缺失 FAIL-closed / 空解析 FAIL-closed /
  --episode 只检某一集 /
  默认 001-大纲.md 已确认 PASS / 默认 001-大纲.md 未确认 ERROR /
  显式 --outline 其他文件无 status 仍 PASS。

运行：python SKILLS/outline_contract_tests.py（全绿退出 0，任何失败退出 1）
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FAILED: list[str] = []
TMP: list[str] = []
TMPDIRS: list[str] = []


def run(*args: str, cwd: str | None = None) -> tuple[int, str]:
    p = subprocess.run([sys.executable, str(HERE / "check_outline_contract.py"), *args],
                       capture_output=True, text=True, encoding="utf-8", cwd=cwd)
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
    TMP.append(f.name)
    return f.name


def with_outline_dir(name: str, text: str) -> str:
    """在临时目录里放一份指定文件名的 markdown，返回该目录（供默认路径测试用 cwd 进入）。"""
    d = tempfile.mkdtemp(prefix="outline-gate-")
    TMPDIRS.append(d)
    (Path(d) / name).write_text(text, encoding="utf-8")
    return d


def outline(*, emotion="紧张 → 期待", goal="拿到档案室的报告",
            choice="林越推开档案室的门，取走报告", wordcount="1800",
            include_choice=True, include_wordcount=True, advice=True) -> str:
    lines = [
        "# 第1集：夜查",
        "",
        "## 第一幕 · 引子",
        f"- 目标情绪：{emotion}",
        f"- 主角目标：{goal}",
    ]
    if include_choice:
        lines.append(f"- 关键选择：{choice}")
    if include_wordcount:
        lines.append(f"- 字数目标：{wordcount}")
    if advice:
        lines.extend([
            "- 起因：林越收到匿名信",
            "- 发展：他查到档案室位置",
            "- 转折：门锁着",
            "- 高潮：他撬开门",
            "- 结尾：报告到手",
            "",
            "| # | 情节点 | 作用 |",
            "| --- | --- | --- |",
            "| 1 | 林越收到匿名信 | 触发 |",
        ])
    return "\n".join(lines) + "\n"


print("=== 门禁 A：细纲契约 ===")
code, out = run("--outline", with_md(outline()))
check("三字段齐全 PASS", code == 0 and "PASS" in out, out)

code, out = run("--outline", with_md(outline(include_choice=False)))
check("缺关键选择 ERROR", code == 1 and "关键选择" in out, out)

code, out = run("--outline", with_md(outline(choice="[待补充]")))
check("含 [待补充] ERROR", code == 1 and "占位符" in out, out)

code, out = run("--outline", with_md(outline(choice="抉择")))
check("抽象词关键选择 ERROR", code == 1 and "抽象词" in out, out)

code, out = run("--outline", with_md(outline(include_wordcount=False)), "--strict")
check("--strict 词数目标缺失 ERROR", code == 1 and "strict" in out and "字数目标" in out, out)

code, out = run("--outline", with_md(outline(include_wordcount=False)))
check("默认 WARN 不阻断", code == 0 and "WARN" in out and "字数目标" in out, out)

code, out = run("--outline", with_md(outline(advice=False)))
check("advisory 缺失仅 WARN", code == 0 and "A1" in out and "A2" in out, out)

code, out = run("--outline", str(HERE / "no-such-outline.md"))
check("文件缺失 FAIL-closed", code == 1 and "不存在" in out, out)

code, out = run("--outline", with_md("这是一段没有结构化字段的正文。\n没有任何幕或单元标题。\n"))
check("空解析 FAIL-closed", code == 1 and "解析" in out and "FAIL-closed" in out, out)

MULTI = "\n".join([
    "# 第1集：开场",
    "",
    "## 第一幕 · 引子",
    "- 目标情绪：平静 → 紧张",
    "- 主角目标：接下委托",
    "- 关键选择：林越接过信封，转身下楼",
    "- 字数目标：1600",
    "",
    "# 第2集：夜查",
    "",
    "## 第一幕 · 引子",
    "- 目标情绪：紧张 → 期待",
    "- 主角目标：拿到报告",
    "- 关键选择：抉择",
    "- 字数目标：1800",
]) + "\n"

code, out = run("--outline", with_md(MULTI), "--episode", "2")
check("--episode 只检第2集（命中 ERROR）", code == 1 and "抽象词" in out, out)
code, out = run("--outline", with_md(MULTI), "--episode", "1")
check("--episode 只检第1集（不误报）", code == 0 and "PASS" in out, out)

# 默认 001-大纲.md：人工确认闸门（status: accepted）与显式 --outline 覆盖路径
ACCEPTED_MD = "status: accepted\n确认日期：2026-12-09\n" + outline()
code, out = run(cwd=with_outline_dir("001-大纲.md", ACCEPTED_MD))
check("默认 001-大纲.md 已确认 PASS", code == 0 and "PASS" in out, out)

UNCONFIRMED_MD = "status: pending\n" + outline()
code, out = run(cwd=with_outline_dir("001-大纲.md", UNCONFIRMED_MD))
check("默认 001-大纲.md 未确认 ERROR", code == 1 and "status: accepted" in out, out)

# F196/fix-20261222: 官方规范（02-开发分集 L33）要求 status:accepted 写在引用块
QUOTED_MD = "> **status: accepted**　确认日期：2026-12-22\n" + outline()
code, out = run(cwd=with_outline_dir("001-大纲.md", QUOTED_MD))
check("默认 001-大纲.md 引用块 accepted PASS", code == 0 and "PASS" in out, out)

OTHER_MD = "status: pending\n" + outline()  # 无 accepted，显式覆盖路径不应被新检查误伤
code, out = run("--outline", "其他文件.md", cwd=with_outline_dir("其他文件.md", OTHER_MD))
check("显式 --outline 其他文件无 status 仍 PASS", code == 0 and "PASS" in out, out)

for tmp in TMP:
    try:
        Path(tmp).unlink(missing_ok=True)
    except OSError:
        pass
for d in TMPDIRS:
    try:
        shutil.rmtree(d, ignore_errors=True)
    except OSError:
        pass

print()
if FAILED:
    print(f"FAILED {len(FAILED)}: {FAILED}")
    sys.exit(1)
print("ALL PASS")
