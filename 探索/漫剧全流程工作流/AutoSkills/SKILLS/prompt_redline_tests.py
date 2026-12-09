#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_prompt_redline 测试：A1#7 直视镜头词 WARN（看镜头防护）+ --strict/--legacy-ok。

覆盖：
  1. 直视镜头无理由 → WARN（默认退出 0 不阻断）
  2. 带理由 直视镜头(理由：…) → 豁免跳过
  3. <!-- 允许 --> 豁免（同行 + 邻行）
  4. 干净稿不报
  5. --strict 升 ERROR 退出 1
  6. 英文词 look at camera / LOOKING AT CAMERA 命中（大小写不敏感）
  7. --legacy-ok 降级既有 ERROR 退出 0
  8. 既有检查零变化回归（特效光禁词仍 WARN、工作台语言仍 ERROR）
  9. 解析失败（文件不存在）FAIL-closed 退出 1
"""
import io
import os
import re
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import check_prompt_redline as rl  # noqa: E402

PASS = 0
FAIL = 0


def ok(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"PASS {name}")
    else:
        FAIL += 1
        print(f"FAIL {name} {detail}")


def run_with_output(argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = rl.main(argv)
    return rc, buf.getvalue()


def plan(*lines):
    body = "\n".join(f"- 提示词：{t}" for t in lines)
    return f"# 分镜\n## SHOT-001\n{body}\n"


def check_text_of(md_text):
    return rl.check_text(md_text.splitlines(), re.compile(rl.FIELD_RE_DEFAULT, re.IGNORECASE))

# 1 无理由直视 → WARN（词表命中 + 无豁免）
errs, warns = check_text_of(plan("她缓缓抬头，目光直视镜头。"))
ok("无理由直视 WARN", not errs and len(warns) == 1 and "直视镜头" in warns[0][1],
   f"errs={errs} warns={warns}")

# 2 带理由豁免：同行含「理由：」→ 跳过
errs, warns = check_text_of(plan("直视镜头(理由：第四面墙喜剧吐槽)，她冲观众眨眼。"))
ok("带理由豁免", not errs and not warns, f"errs={errs} warns={warns}")

# 3a <!-- 允许 --> 同行豁免
errs, warns = check_text_of(plan("她看向镜头 <!-- 允许 -->，卡点演出定格。"))
ok("允许-同行豁免", not errs and not warns, f"errs={errs} warns={warns}")

# 3b <!-- 允许 --> 邻行豁免（下一非提示词行）
md = plan("她望向镜头，定格半秒。") + "- 注：卡点设计 <!-- 允许 -->\n"
errs, warns = check_text_of(md)
ok("允许-邻行豁免", not errs and not warns, f"errs={errs} warns={warns}")

# 4 干净稿不报（视线任务化写法）
errs, warns = check_text_of(plan("他目光锁定桌上的怀表，视线投向门口的来人。"))
ok("干净稿不报", not errs and not warns, f"errs={errs} warns={warns}")

# 5 --strict 升 ERROR，退出 1
with tempfile.TemporaryDirectory() as td:
    p = Path(td) / "plan.md"
    p.write_text(plan("她直视镜头，缓缓开口。"), encoding="utf-8")
    rc, out = run_with_output(["--plan", str(p), "--strict"])
    ok("strict 升 ERROR 退出 1", rc == 1 and "[strict]" in out and "直视镜头" in out, f"rc={rc} out={out}")

    # 5b 同稿默认 WARN 不阻断退出 0
    rc, out = run_with_output(["--plan", str(p)])
    ok("默认 WARN 退出 0", rc == 0 and "[WARN ]" in out, f"rc={rc} out={out}")

# 6 英文词命中（大小写不敏感）
errs, warns = check_text_of(plan("she slowly turns her head, look at camera"))
ok("英文词命中 look at camera", len(warns) == 1 and "直视镜头" in warns[0][1], f"warns={warns}")
errs, warns = check_text_of(plan("she stares, LOOKING AT CAMERA in silence"))
ok("英文词命中 LOOKING AT CAMERA", len(warns) == 1, f"warns={warns}")

# 7 --legacy-ok：既有 ERROR 降级退出 0
with tempfile.TemporaryDirectory() as td:
    p = Path(td) / "legacy.md"
    p.write_text(plan("承接上一段的动作继续。"), encoding="utf-8")
    rc, _ = run_with_output(["--plan", str(p)])
    ok("legacy 之前 ERROR 退出 1", rc == 1, f"rc={rc}")
    rc, out = run_with_output(["--plan", str(p), "--legacy-ok"])
    ok("legacy-ok 降级退出 0", rc == 0 and "legacy-ok" in out, f"rc={rc} out={out}")

# 8 既有检查零变化回归：特效光禁词仍 WARN、风险词仍 WARN
errs, warns = check_text_of(plan("她的眼神光在暗处闪动，伤口隐隐作痛。"))
labels = " ".join(w[1] for w in warns)
ok("既有 WARN 回归（特效光/风险词）", not errs and len(warns) == 2 and "特效光" in labels and "风险词" in labels,
   f"errs={errs} warns={warns}")

# 8b 工作台语言泄漏仍 ERROR（默认退出 1、修复方向打印不变）
with tempfile.TemporaryDirectory() as td:
    p = Path(td) / "wb.md"
    p.write_text(plan("使用正面或侧面角度拍摄这一镜。"), encoding="utf-8")
    rc, out = run_with_output(["--plan", str(p)])
    ok("工作台语言仍 ERROR", rc == 1 and "E 工作台语言" in out and "修复方向" in out, f"rc={rc} out={out}")

# 9 解析失败 FAIL-closed：文件不存在 → 退出 1（子进程验证真实退出码）
r = subprocess.run(
    [sys.executable, str(HERE / "check_prompt_redline.py"), "--plan", str(HERE / "no_such_file__.md")],
    capture_output=True, text=True,
    encoding="utf-8", errors="replace",
    env={**os.environ, "PYTHONIOENCODING": "utf-8"})
ok("解析失败 FAIL-closed 退出 1", r.returncode == 1, f"rc={r.returncode} err={r.stderr[-120:]}")

print(f"\n== 提示词红线门禁测试：{PASS} 通过 / {FAIL} 失败 ==")
sys.exit(1 if FAIL else 0)
