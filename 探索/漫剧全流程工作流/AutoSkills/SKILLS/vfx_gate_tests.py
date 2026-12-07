#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_vfx_plan.py 回归测试（2026-12-07）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_vfx_plan import check, main  # noqa: E402

PASS = 0
FAIL = 0


def ok(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("PASS:", name)
    else:
        FAIL += 1
        print("FAIL:", name, detail)


GOOD_LINE = (
    "- S003 | 雨丝 | 后期 | 源=檐外雨幕 | 材质=高对比粗雨丝 | 路径=斜向下落 | "
    "光=逆光发白 | 物=打湿地面反光 | 消散=出画即止 | 终点=无残留 | "
    "层级=Environment | 后处理=剪辑端粒子雨叠加\n"
)
GOOD = "## SHOT-S003\n- 画面：窗外密集雨丝划过深色天空\n\n## 特效归属表\n" + GOOD_LINE + "后处理清单：见剪辑单 §雨丝叠加\n"


def errs(text):
    e, _ = check(text)
    return e


def warns(text):
    _, w = check(text)
    return w


# 1 无特效镜无表 → PASS
ok("无特效不要求建表", not errs("## SHOT-S001\n- 画面：她站在檐下翻包，固定机位\n"))
# 2 有特效词无表 → ERROR
ok("有雨丝却无归属表 ERROR",
   any("特效归属表" in x for x in errs("## SHOT-S001\n- 画面：密集雨丝划过深色天空\n")))
# 3 表存在但空 → ERROR
ok("空表 ERROR", any("无任何" in x for x in errs("## 特效归属表\n\n## 全场级信息\n")))
# 4 合法条目 → 零错零警
ok("合法后期条目全过", not errs(GOOD) and not warns(GOOD), str(errs(GOOD)) + str(warns(GOOD)))
# 5 非法归属 → ERROR
bad = GOOD.replace("| 后期 |", "| 随便 |")
ok("归属非法 ERROR", any("归属" in x and "非法" in x for x in errs(bad)))
# 6 后期缺后处理 → ERROR
bad = GOOD.replace(" | 后处理=剪辑端粒子雨叠加", "")
ok("后期缺后处理 ERROR", any("后处理" in x for x in errs(bad)))
# 7 缺七字段 → ERROR
bad = GOOD.replace(" | 光=逆光发白 | 物=打湿地面反光", "")
ok("缺光/物字段 ERROR", len(errs(bad)) >= 2, str(errs(bad)))
# 8 同镜两条生成内 → ERROR
two = GOOD_LINE.replace("| 后期 |", "| 生成内 |") + GOOD_LINE.replace("| 后期 |", "| 生成内 |").replace("雨丝", "烟雾")
txt = "## 特效归属表\n" + two
ok("一镜一主特效 ERROR", any("一镜一主特效" in x for x in errs(txt)), str(errs(txt)))
# 9 缺层级 → WARN
bad = GOOD.replace(" | 层级=Environment", "")
ok("缺层级 WARN", any("缺层级" in x for x in warns(bad)))
# 10 终点无收束词 → WARN
bad = GOOD.replace("消散=出画即止 | 终点=无残留", "消散=持续 | 终点=继续")
ok("开放式特效 WARN", any("终点无收束" in x for x in warns(bad)))
# 11 同镜 4 条 → WARN
four = "".join(GOOD_LINE.replace("雨丝", f"效果{i}") for i in range(4))
txt = "## 特效归属表\n" + four
ok("同镜 >3 特效 WARN", any(">3" in x for x in warns(txt)), str(warns(txt)))
# 12 后期无清单 → WARN
bad = GOOD.replace("后处理清单：见剪辑单 §雨丝叠加\n", "")
ok("后期无清单 WARN", any("后处理清单" in x for x in warns(bad)))
# 13 表项格式坏 → ERROR
bad = "## 特效归属表\n- 这是一句自然语言的特效描述\n"
ok("坏表项 ERROR", any("格式无法解析" in x for x in errs(bad)))
# 14 端到端 CLI：临时文件 PASS/FAIL
tmp = Path(__file__).with_name("_vfx_gate_tmp.md")
tmp.write_text(GOOD, encoding="utf-8")
ok("CLI PASS rc=0", main(["--storyboard", str(tmp)]) == 0)
tmp.write_text("## SHOT-S001\n- 画面：爆炸火光冲天\n", encoding="utf-8")
ok("CLI FAIL rc=1", main(["--storyboard", str(tmp)]) == 1)
tmp.unlink(missing_ok=True)

print(f"\n{PASS} passed, {FAIL} failed")
sys.exit(1 if FAIL else 0)
