#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""站位文本门禁 + 站位粗图门回归测试（check_blocking_prompts / check_staging_coarse）。"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check_blocking_prompts import check_shot, check_global, check_card  # noqa: E402
import check_blocking_prompts as bp  # noqa: E402
import check_staging_coarse as sc  # noqa: E402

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


CLEAN_STAGE = "- [2 站位]：`沈砚 frame RIGHT midground SEATED facing LEFT anchor DESK angle eye；林知夏 frame LEFT midground standing facing RIGHT anchor WINDOW`"
CLEAN_BODY = ("- [3 本镜正文]：`深夜办公室，沈砚在画面右桌后坐着，林知夏站在画面左门口，"
              "两人全身入镜，脚与地面完整可见。`")

GOOD = f"## SHOT-001 · 测试\n{CLEAN_STAGE}\n{CLEAN_BODY}\n"

# 1 干净镜零报
e, w = check_shot("SHOT-001", GOOD.split("\n", 1)[1])
ok("干净镜 0 错 0 警", not e and not w, f"errs={e} warns={w}")

# 2 缺站位段 → ERROR
no_stage = "## SHOT-001\n- [1 身份锚]：SHEN\n- [3 本镜正文]：他在画面右桌后坐着。\n"
e, _ = check_shot("SHOT-001", no_stage.split("\n", 1)[1])
ok("缺站位段 ERROR", any("缺 [2 站位]" in x for x in e), str(e))

# 3 缺 facing → ERROR
e, _ = check_shot("S1", "- [2 站位]：`沈砚 frame RIGHT midground anchor DESK`\n" + CLEAN_BODY)
ok("缺 facing ERROR", any("facing" in x for x in e), str(e))

# 4 缺 depth/anchor/angle → WARN
e, w = check_shot("S1", "- [2 站位]：`沈砚 frame RIGHT facing LEFT`\n" + CLEAN_BODY)
ok("缺 depth/anchor/angle WARN", len(w) == 3 and not e, f"errs={e} warns={w}")

# 5 SOLO 无令牌 → ERROR
e, _ = check_shot("S1", "- [2 站位]：`沈砚坐在桌后`\n- [3 本镜正文]：`仅沈砚一人，他在画面右桌后。`\n")
ok("SOLO 无令牌 ERROR", any("SOLO" in x for x in e), str(e))

# 6 正文无空间词 → WARN
e, w = check_shot("S1", CLEAN_STAGE + "\n- [3 本镜正文]：`他缓缓抬手，轻声说话，神色复杂。`\n")
ok("正文无空间词 WARN", any("空间词" in x for x in w) and not e, f"errs={e} warns={w}")

# 7 全局缺互换禁令 → ERROR
e, _ = check_global("## SHOT-001\n正文")
ok("缺互换禁令 ERROR", any("互换" in x for x in e), str(e))

# 8 全局有禁令+固定轴 → 0 错
good_global = "> 固定轴：办公桌恒在画面右，落地窗恒在画面左，站位不得互换。\n## SHOT-001\n"
e, w = check_global(good_global)
ok("全局合规 0 错 0 警", not e and not w, f"errs={e} warns={w}")

# 8.5 一行卡模式：双人卡有相对站位 → 0 错；双人卡无空间词 → ERROR；单人特写 → WARN；空镜 SKIP
e, _ = check_card("SHOT-S003", "- SHOT-S003：双人中景，她左他右，隔一道栏杆，全身入镜。")
ok("一行卡有相对站位 0 错", not e, str(e))
e, _ = check_card("SHOT-S011", "- SHOT-S011：双人中景，周屿停在灯斑里说话，两人隔着栏杆，全身入镜。")
ok("一行卡双人有锚 0 错", not e, str(e))
e, w = check_card("SHOT-S004", "- SHOT-S004：夏栀近景，低头压平书页后抬眼。")
ok("单人近景无锚 WARN", not e and len(w) == 1, f"errs={e} warns={w}")
e, _ = check_card("SHOT-S005", "- SHOT-S005：双人中景，周屿往前走近一步，拇指摁表扣。")
ok("双人卡无空间词 ERROR", len(e) == 1, str(e))
e, w = check_card("SHOT-S001", "- SHOT-S001：空操场远景，两盏高杆灯光斑，无人物。")
ok("空镜 SKIP", not e and not w, f"errs={e} warns={w}")

# 9 端到端：跑真实项目文件（路径经环境变量传入，避免脚本内硬编码盘符）
import os  # noqa: E402
real = os.environ.get("STAGING_E2E_PROMPTS", "")
if real and Path(real).exists():
    rc = bp.main(["--prompts", real])
    ok("真实项目提示词端到端 PASS", rc == 0, f"rc={rc}")

# 10 端到端：缺站位文件 FAIL
with tempfile.TemporaryDirectory() as td:
    bad = Path(td) / "bad.md"
    bad.write_text("## SHOT-001\n- [1 身份锚]：SHEN\n", encoding="utf-8")
    rc = bp.main(["--prompts", str(bad)])
    ok("缺站位端到端 FAIL", rc == 1, f"rc={rc}")

    # 11 粗图门：总览+记录全缺 → FAIL
    rc = sc.main(["--overview", str(Path(td) / "no.html"), "--record", str(Path(td) / "no.md")])
    ok("粗图门缺件 FAIL", rc == 1, f"rc={rc}")

    # 12 粗图门：齐全但记录含 FAIL → FAIL
    ov = Path(td) / "ov.html"
    ov.write_text("<html>" + "SHOT-001 SHOT-002" * 30 + "</html>", encoding="utf-8")
    rec_bad = Path(td) / "rec_bad.md"
    rec_bad.write_text("结论：SHOT-002 未通过，需重 roll。", encoding="utf-8")
    rc = sc.main(["--overview", str(ov), "--record", str(rec_bad), "--shots", "SHOT-001,SHOT-002"])
    ok("记录含未通过 FAIL", rc == 1, f"rc={rc}")

    # 13 粗图门：覆盖缺镜 → FAIL
    rec_ok = Path(td) / "rec_ok.md"
    rec_ok.write_text("审核结论：全部通过。", encoding="utf-8")
    rc = sc.main(["--overview", str(ov), "--record", str(rec_ok), "--shots", "SHOT-001,SHOT-009"])
    ok("总览缺镜 FAIL", rc == 1, f"rc={rc}")

    # 14 粗图门：齐全 → PASS
    rc = sc.main(["--overview", str(ov), "--record", str(rec_ok), "--shots", "SHOT-001,SHOT-002"])
    ok("粗图门齐全 PASS", rc == 0, f"rc={rc}")

print(f"\n== 站位门测试：{PASS} 通过 / {FAIL} 失败 ==")
sys.exit(1 if FAIL else 0)
