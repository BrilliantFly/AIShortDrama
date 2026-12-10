#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""换脸层全批总览：把 67 镜的 换脸前(起始帧) | 换脸后(inswapper) 拼成单文件 HTML。

数据来源：
  - 换脸前：项目 frames/EP00X/SHOT-SXXX.png（C10-b 已放行起始帧）
  - 换脸后：ComfyUI output/相思苦/swap/EP00X/SHOT-SXXX_00001_.png
  - 换脸策略：出图/swap_faces_log.json 的 steps（角色/性别过滤/可见主角）
  - 镜号顺序：shotlist_EP*.csv

用 PIL 缩略图（宽 220，前后并排）控制体积，base64 内嵌，0 外链可独立打开。
运行：用 ComfyUI 自带 Python（带 PIL）：
  D:/ComfyUI-aki-v3.2/python/python.exe build_swap_overview.py
"""
from __future__ import annotations

import base64
import csv
import io
import json
from pathlib import Path

from PIL import Image, ImageDraw

PROJ = Path(__file__).resolve().parent.parent.parent  # EP002-明明知道相思苦
FRAMES = PROJ / "frames"
AUDIT = PROJ / "13-媒体生产" / "资产审核"
LOG = PROJ / "13-媒体生产" / "出图" / "swap_faces_log.json"
SWAP = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/swap")
OUT_HTML = AUDIT / "资产总览-换脸前后对比.html"

ROLE_CN = {"LINXIANGYANG": "林向阳", "SUWANQING": "苏晚晴", "QIAOQIAO": "乔乔", "DAFEI": "大飞"}
GENDER_CN = {"male": "男脸", "female": "女脸", "no": "可见主角"}


def thumb_b64(path: Path, w: int = 220) -> str:
    with Image.open(path) as im:
        im = im.convert("RGB")
        h = round(im.height * w / im.width)
        im = im.resize((w, h), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=76)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def main() -> int:
    entries = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else {}
    rows = []
    for ep in ("EP001", "EP002"):
        with open(PROJ / f"shotlist_{ep}.csv", encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh):
                rows.append((ep, r["shot_id"]))

    cells, missing, skip = [], [], 0
    for ep, sid in rows:
        e = entries.get(sid, {})
        if e.get("skip"):
            skip += 1
            continue
        before = FRAMES / ep / f"SHOT-{sid}.png"
        # 找换脸输出（可能 _00001_ 或更高序号，取最新）
        numbered = sorted((SWAP / ep).glob(f"SHOT-{sid}_*.png"))
        after = numbered[-1] if numbered else None
        if not before.exists() or after is None or not after.exists():
            missing.append(f"{ep}/{sid}")
            continue
        steps = e.get("steps", [])
        strat = "；".join(
            f"{ROLE_CN.get(s['role'], s['role'])}({GENDER_CN.get(s['gender'], s['gender'])})" for s in steps
        ) or "—"
        b = thumb_b64(before)
        a = thumb_b64(after)
        cells.append(f"""<div class="cell">
  <div class="hd">{ep} · SHOT-{sid}</div>
  <div class="pair"><figure><img src="data:image/jpeg;base64,{b}"/><figcaption>换脸前</figcaption></figure>
  <figure><img src="data:image/jpeg;base64,{a}"/><figcaption>换脸后</figcaption></figure></div>
  <div class="strat"><b>锁脸：</b>{strat}</div>
</div>""")

    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><title>换脸前后对比总览 · 明明知道相思苦</title>
<style>
body{{background:#10131a;color:#dfe4ee;font-family:'Microsoft YaHei',sans-serif;margin:0;padding:24px}}
h1{{font-size:22px;margin:0 0 6px}} .sub{{color:#8fa0c0;font-size:13px;margin-bottom:18px}}
.rule{{background:#1a2130;border-left:3px solid #5b8cff;padding:10px 14px;font-size:13px;color:#b9c6e0;margin-bottom:18px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(470px,1fr));gap:14px}}
.cell{{background:#181d28;border:1px solid #2a3242;border-radius:8px;padding:10px}}
.hd{{font-size:13px;color:#7fb0ff;margin-bottom:6px}}
.pair{{display:flex;gap:8px}} figure{{margin:0;flex:1}}
.cell img{{width:100%;border-radius:4px;display:block;background:#000}}
figcaption{{text-align:center;font-size:11px;color:#8fa0c0;margin-top:4px}}
.strat{{font-size:11px;color:#9fb0cc;margin-top:8px;border-top:1px solid #2a3242;padding-top:6px}}
.warn{{color:#ffc27a}}
</style></head><body>
<h1>《明明知道相思苦》· 换脸前后对比总览（inswapper 锁脸层）</h1>
<div class="sub">{len(cells)} 镜换脸 · 3 空镜跳过 · face_restore=none(C4铁律二) · ReActorFaceSwap · 生成 2026-12-10</div>
<div class="rule"><b>锁脸策略：</b>单人镜按角色 face 源；异性双人两 ReActor 性别过滤各锁 1 脸；同性双/四人只锁可见主角（台词主体），其余保留 Z-Image 原生脸。<br>
<b>说明：</b>换脸前后视觉差异小，因源脸与起始帧脸同源（身份一致性好的表现）；inswapper 作用是跨镜锁死同一张脸，不是把 A 脸变 B 脸。审核看：是否生效、有无复制人/错位/色块。</div>
<div class="grid">{"".join(cells)}</div>
{f'<div class="warn" style="margin-top:20px">缺失：{"; ".join(missing)}</div>' if missing else ""}
</body></html>"""
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"生成 {OUT_HTML}：{len(cells)} 镜，跳过 {skip} 空镜，缺失 {len(missing)}")
    if missing:
        print("缺失：", "；".join(missing))
    return 0 if not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
