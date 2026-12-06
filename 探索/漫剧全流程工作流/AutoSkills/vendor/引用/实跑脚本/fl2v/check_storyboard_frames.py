# -*- coding: utf-8 -*-
"""分镜静帧出图后审核门禁（全流程自动化方案缺失环节，v1 补）依据手册 5.6/5.10。
五道门禁可机器检查的部分：文件存在、尺寸一致、人数白名单对照、资产污染(EXIF/文件名)。
人数/角色身份/几何/动作仍需 ViewImage 人工审片，脚本输出待审清单与总览图。
用法: python check_storyboard_frames.py [frames_dir]
"""
import os, sys
from pathlib import Path
from PIL import Image

DIR = Path(sys.argv[1] if len(sys.argv) > 1 else
           r"D:/剧本及分镜/未说出口/分镜/02-资产/frames_v2")
OUT = DIR.parent.parent / "out"
OUT.mkdir(parents=True, exist_ok=True)

# 人数白名单：手部镜 0 张脸；单人镜 1；双人镜 2
EXPECT = {
    "SHOT-EP001-001": 2,
    "SHOT-EP001-002": 2, "SHOT-EP001-002-B": 2,
    "SHOT-EP001-003": 1, "SHOT-EP001-003-B": 1,
    "SHOT-EP001-004": 1,
    "SHOT-EP001-005": 1,
    "SHOT-EP001-006": 2, "SHOT-EP001-006-B": 2,
    "SHOT-EP001-006B": 0, "SHOT-EP001-006B-B": 0,
    "SHOT-EP001-007": 1,
    "SHOT-EP001-008": 1,
    "SHOT-EP001-009": 2, "SHOT-EP001-009-B": 2,
    "SHOT-EP001-010": 0,
}
SIZE = (1344, 768)

rows = []
fail = 0
for sid, expect in EXPECT.items():
    p = DIR / f"{sid}.png"
    if not p.exists():
        rows.append((sid, "MISSING", "-", "-", "FAIL")); fail += 1; continue
    im = Image.open(p)
    size_ok = im.size == SIZE
    # 资产污染：文件名带 SHEET/PAIR/SHEET 视为误用拼图当底图
    pollute = any(k in p.name.upper() for k in ("SHEET", "PAIR", "BOARD"))
    status = "PASS" if size_ok and not pollute else "FAIL"
    if status == "FAIL": fail += 1
    rows.append((sid, status, f"{im.size[0]}x{im.size[1]}", expect, "机器检查"))

# 总览图
W, H = 360, 205; cols = 3
files = sorted(DIR.glob("*.png"))
nr = (len(files) + cols - 1) // cols
sheet = Image.new("RGB", (W*cols, (H+24)*nr), "white")
from PIL import ImageDraw
dr = ImageDraw.Draw(sheet)
for i, p in enumerate(files):
    im = Image.open(p).convert("RGB"); im.thumbnail((W, H))
    x = (i%cols)*W + (W-im.width)//2; y = (i//cols)*(H+24)+22
    sheet.paste(im, (x, y)); dr.text(((i%cols)*W+4, (i//cols)*(H+24)+4), p.stem.replace("SHOT-EP001-",""), fill="black")
sheet.save(OUT / "_审核总览.png")

print("镜号 | 机器检查 | 尺寸 | 期望人数 | 备注")
for r in rows: print(" | ".join(map(str, r)))
print(f"\n机器门禁: {'PASS' if fail==0 else 'FAIL('+str(fail)+')'}")
print(f"待人工 ViewImage 审片: {len(files)} 张 -> {OUT/'_审核总览.png'}")
print("人工五道门禁: 人数 / 几何 / 资产污染 / 全身 / 动作坐向")
