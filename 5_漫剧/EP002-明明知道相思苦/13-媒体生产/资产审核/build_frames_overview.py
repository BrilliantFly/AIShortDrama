#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C10-b 逐镜站位粗审总览：把 70 张起始帧拼成单文件 HTML（base64 内嵌缩略图）。

数据来源：项目 frames/EP00X/SHOT-SXXX.png（已落地的正式候选，CSV 引用路径）
        + shotlist_EP*.csv 的 blocking（站位期望）+ shot_id（镜号顺序）。

只审四项：站位 / 景别构图 / 结构性场景元素 / 道具服装状态。
不审：细节质感、脸部（后续 inswapper 兜底）、黑板/招牌文字（Z-Image 强先验 F54，如实标注）。

生成：资产总览-逐镜站位粗审.html（脱离相对路径可独立打开）
"""
from __future__ import annotations

import base64
import csv
import io
from pathlib import Path

from PIL import Image

PROJ = Path(__file__).resolve().parent.parent.parent  # EP002-明明知道相思苦
FRAMES = PROJ / "frames"
AUDIT = PROJ / "13-媒体生产" / "资产审核"
OUT_HTML = AUDIT / "资产总览-逐镜站位粗审.html"

# 已知瑕疵（如实标注，粗审不拦截但记录在案）
KNOWN = {
    "S001": "空镜首版曾塞人，已加人数锁修正；黑板乱码为 Z-Image 强先验（F54），粗审不审文字",
    "S002": "黑板乱码同上（F54），粗审不审文字",
}


def load_rows() -> list[tuple[str, dict]]:
    out = []
    for ep in ("EP001", "EP002"):
        with open(PROJ / f"shotlist_{ep}.csv", encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh):
                out.append((ep, r))
    return out


def thumb_b64(path: Path, w: int = 300) -> str:
    with Image.open(path) as im:
        im = im.convert("RGB")
        h = round(im.height * w / im.width)
        im = im.resize((w, h), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=78)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def main() -> int:
    cells = []
    total = 0
    missing = []
    for ep, row in load_rows():
        sid = row["shot_id"]
        img = FRAMES / ep / f"SHOT-{sid}.png"
        if not img.exists():
            missing.append(f"{ep}/{sid}")
            continue
        total += 1
        b64 = thumb_b64(img)
        blk = (row.get("blocking", "") or "（空镜/无人物）").replace("<", "&lt;").replace(">", "&gt;")
        note = KNOWN.get(sid, "")
        note_html = f'<div class="warn">⚠ {note}</div>' if note else ""
        cells.append(f"""<div class="cell">
  <div class="hd"><b>{ep} · SHOT-{sid}</b></div>
  <img src="data:image/jpeg;base64,{b64}" alt="{sid}"/>
  <div class="blk"><b>站位期望：</b>{blk}</div>
  {note_html}
  <div class="chk">☐站位合格　☐景别构图　☐场景元素　☐服装道具　☐重roll</div>
</div>""")

    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><title>逐镜站位粗审总览 · 明明知道相思苦</title>
<style>
body{{background:#10131a;color:#dfe4ee;font-family:'Microsoft YaHei',sans-serif;margin:0;padding:24px}}
h1{{font-size:22px;margin:0 0 6px}} .sub{{color:#8fa0c0;font-size:13px;margin-bottom:18px}}
.rule{{background:#1a2130;border-left:3px solid #5b8cff;padding:10px 14px;font-size:13px;color:#b9c6e0;margin-bottom:18px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}}
.cell{{background:#181d28;border:1px solid #2a3242;border-radius:8px;padding:10px}}
.hd{{font-size:13px;color:#7fb0ff;margin-bottom:6px}}
.cell img{{width:100%;border-radius:4px;display:block;background:#000}}
.blk{{font-size:11px;color:#9fb0cc;margin:7px 0 5px;line-height:1.5;word-break:break-all}}
.warn{{font-size:11px;color:#ffc27a;background:#3a2c18;border-radius:4px;padding:4px 6px;margin-bottom:5px}}
.chk{{font-size:11px;color:#6f809c;border-top:1px solid #2a3242;padding-top:6px}}
</style></head><body>
<h1>《明明知道相思苦》· 逐镜站位粗审总览（C10-b）</h1>
<div class="sub">70 镜起始帧 · 9:16 竖屏 · Z-Image Turbo 8 step · 生成 {total} 张</div>
<div class="rule"><b>审核范围（只审四项）：</b>①人物站位（左右/前后/朝向）②景别与构图 ③结构性场景元素 ④道具与服装状态。<br>
<b>不审：</b>细节质感、脸部（后续 inswapper 兜底）、黑板/招牌文字（Z-Image 强先验 F54，已知瑕疵随批标注）。<br>
<b>纪律：</b>turbo 快路线粗图=正式候选，通过者同批转正，禁止出两次；不合格只重 roll 问题镜。逐张勾选，含「重roll」即该镜不放行。</div>
<div class="grid">{"".join(cells)}</div>
{f'<div class="warn" style="margin-top:20px">缺失：{"; ".join(missing)}</div>' if missing else ""}
</body></html>"""
    AUDIT.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"生成 {OUT_HTML}：{total} 镜")
    if missing:
        print("⚠ 缺失：", "；".join(missing))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
