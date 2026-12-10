#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""换脸画质修复前后对比总览：旧版(none)_00001 vs 新版(boost)_00002。

用 PIL 缩略图 + base64 内嵌，单文件 HTML，0 外链。
"""
from __future__ import annotations

import base64
import io
import json
from pathlib import Path

from PIL import Image, ImageDraw

PROJ = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦")
OLD = PROJ / "swap_old_none"   # 修复前（none，裸 128² 放大）
NEW = PROJ / "swap"            # 修复后（GPEN+Lanczos）
LOG = json.loads((PROJ / "13-媒体生产/出图/swap_faces_log.json").read_text(encoding="utf-8"))
AUDIT = PROJ / "13-媒体生产/资产审核"
DIAG_BEFORE = {r["sid"]: r["face_sharp_ratio"] for r in json.loads(
    (AUDIT / "换脸画质诊断_修复前.json").read_text(encoding="utf-8"))}
DIAG_AFTER = {r["sid"]: r["face_sharp_ratio"] for r in json.loads(
    (AUDIT / "换脸画质诊断.json").read_text(encoding="utf-8"))}


def thumb(path: Path, w: int = 240) -> str:
    im = Image.open(path).convert("RGB")
    h = int(im.height * w / im.width)
    im = im.resize((w, h))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=78)
    return base64.b64encode(buf.getvalue()).decode()


def main():
    cards = []
    done = 0
    for sid, e in sorted(LOG.items()):
        if e.get("skip"):
            continue
        ep = e["ep"]
        old = OLD / ep / f"{sid}.png"
        new = NEW / ep / f"{sid}.png"
        if not (old.exists() and new.exists()):
            continue
        done += 1
        rb = DIAG_BEFORE.get(sid, 0)
        ra = DIAG_AFTER.get(sid, 0)
        o = thumb(old)
        n = thumb(new)
        cards.append(
            f'<div class="card"><h3>{sid} <span class="tag">{ep}</span></h3>'
            f'<p class="meta">脸区清晰度比：修复前 {rb:.3f} → 修复后 {ra:.3f}</p>'
            f'<div class="pair"><figure><img src="data:image/jpeg;base64,{o}">'
            f'<figcaption>修复前（none，裸 128² 放大）</figcaption></figure>'
            f'<figure><img src="data:image/jpeg;base64,{n}">'
            f'<figcaption>修复后（GPEN+Lanczos）</figcaption></figure></div></div>')

    html = """<!doctype html><html lang=zh><meta charset=utf-8><title>换脸画质修复对比 · 相思苦</title>
<style>body{background:#0e1116;color:#dfe6ef;font-family:system-ui;margin:0;padding:24px}
h1{font-size:19px}.sub{color:#93a4b8;font-size:12px;margin-bottom:18px}
.card{background:#161c25;border:1px solid #2a3341;border-radius:10px;padding:14px;margin-bottom:16px}
.card h3{margin:0 0 4px;font-size:15px;color:#7ec8ff} .meta{color:#a8b6c8;font-size:11px;margin:0 0 10px}
.pair{display:flex;gap:14px}figure{margin:0;flex:1}figure img{width:100%;border-radius:6px;display:block}
figcaption{text-align:center;font-size:11px;color:#8fa0b5;margin-top:6px}</style>
<h1>换脸画质修复前后对比 · GPEN + Lanczos</h1>
<div class=sub>左=旧版（face_restore=none，裸 128² 放大）/ 右=新版（face_boost GPEN+Lanczos）· 2026-12-10</div>
""" + "".join(cards) + "</html>"

    out = PROJ / "13-媒体生产/资产审核/资产总览-换脸画质修复对比.html"
    out.write_text(html, encoding="utf-8")
    print(f"saved {out} | {done} 镜 | {len(html)} chars | "
          f"内嵌图 {html.count('data:image/jpeg;base64,')} | 外链 {html.count('http://')+html.count('https://')}")


if __name__ == "__main__":
    main()
