#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通用资产审核总览生成器（C10 分层总览门 / C10-b 逐镜站位粗审门的产出脚本）。

替代 EP002 写死资产清单的 build_overview.py / build_frames_overview.py：
本脚本从「出图台账 JSON」自动读资产清单，按 ID 前缀分层，不硬编码任何项目/资产 ID。
每个剧本出完图后调同一个脚本，只换路径参数 —— 消除"复制改清单"导致的遗漏。

产出（单文件 HTML，缩略图 base64 内嵌，脱离相对路径可独立打开）：
  - 资产总览-人物板.html   （IMG-CHAR-*, CAST-*）
  - 资产总览-场景板.html   （IMG-LOC-*, SCENE-*）
  - 资产总览-道具板.html   （IMG-PROP-*, PROP-*）
  - 资产总览-逐镜站位粗审.html（首帧台账 + 可选 shotlist blocking）
  - 资产总览-锚定帧.html（可选 --anchors-json：挂板流锚定帧层，晚风范式）
  - 静帧审核报告_vN.md 模板（人工勾选通过/重 roll/改提示词）

用法（用 ComfyUI 自带 Python，需 PIL）：
  D:/ComfyUI-aki-v3.2/python/python.exe build_asset_overview.py \
      --root <项目根> \
      --assets-json <出图台账.json> \
      --frames-json <首帧台账.json> \
      --src <ComfyUI output 源目录> \
      --out-dir <项目/分镜/资产> \
      [--csv <shotlist.csv>] [--title <片名>] [--ver N]

台账中每条需含 name/seed/prefix（prefix = SaveImage 前缀，如 "第二样本/IMG-CHAR-XXX"，
脚本据此拼出 <src>/<prefix>_00001_.png；也兼容 prefix 已含 output 路径的写法）。
首帧台账每条需含 frame（如 SHOT-EP001-001.png）/seed/people/prefix。
"""
from __future__ import annotations

import argparse
import base64
import csv
import io
import json
import re
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    raise SystemExit("[错误] 需要 Pillow，请用 ComfyUI 自带 python 运行")

# ID 前缀 -> 分层。可按项目扩展，未命中的进"其他"层。
LAYER_RULES = [
    ("人物", re.compile(r"^(IMG-CHAR|CAST|IMG-CAST)", re.I)),
    ("场景", re.compile(r"^(IMG-LOC|SCENE|IMG-SCENE|STYLE)", re.I)),
    ("道具", re.compile(r"^(IMG-PROP|PROP|COSTUME|IMG-COSTUME)", re.I)),
]
LAYER_FILES = {
    "人物": "资产总览-人物板.html",
    "场景": "资产总览-场景板.html",
    "道具": "资产总览-道具板.html",
    "其他": "资产总览-其他.html",
}
COLORS = {"人物": "#F0997B", "场景": "#9FE1CB", "道具": "#FAC775", "其他": "#A9B4C9"}
# 分层核对要点（通用默认，人工核对项；项目特化可在台账加 check 字段覆盖）
DEFAULT_CHECK = {
    "人物": "三视图全身入镜；脚/鞋/地面完整不裁切；同脸一致；无多肢/重复脸/乱码字",
    "场景": "年代季节光线正确；无可读文字；无人物（设定允许的背景人影除外）",
    "道具": "完整入镜不裁切；无乱码/真实 logo；母题特征正确",
    "其他": "构图/身份/光线核对",
}
LAYER_SUB = {
    "人物": "人物板 → 场景 → 道具（本层第一道闸，未过不放场景批）",
    "场景": "场景板 → 道具 → 逐镜帧（人物层过审后才放行本层）",
    "道具": "道具板 → 锚定帧 → 逐镜帧（场景层过审后才放行本层）",
    "其他": "本层供人工核对",
}


def layer_of(aid: str) -> str:
    for name, rx in LAYER_RULES:
        if rx.search(aid):
            return name
    return "其他"


def thumb_b64(path: Path, max_w: int = 480, quality: int = 82) -> str:
    im = Image.open(path).convert("RGB")
    if im.width > max_w:
        h = round(im.height * max_w / im.width)
        im = im.resize((max_w, h), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=quality)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def resolve_image(src: Path, prefix: str, explicit: str = "") -> Path | None:
    """从 SaveImage prefix 反推落盘图；返回 mtime 最新的命中（F129 变体：重跑计数器 +1，
    _00002_/_00003_ 可能比 _00001_ 新，写死 _00001_ 会拿到旧图）。"""
    cands: list[Path] = []
    if explicit:
        p = Path(explicit)
        cands.append(p if p.is_absolute() else src.parent / p)
    stem = prefix.strip("/\\").replace("\\", "/")
    leaf = stem.rsplit("/", 1)[-1]
    for base_stem in (stem, leaf):
        for n in (1, 2, 3, 4, 5):
            cands.append(src / f"{base_stem}_{n:05d}_.png")
            cands.append(src / "frames" / f"{base_stem}_{n:05d}_.png")
        cands.append(src / f"{base_stem}.png")
        cands.append(src / "frames" / f"{base_stem}.png")
    # F143: 追加全量编号扫描（glob）——多轮重跑后计数器可涨到 _00012_+，
    # 固定 1~5 会把旧编号图当最新展示（"改回去"假象的根因）。
    for base_stem in (stem, leaf):
        for d in (src, src / "frames"):
            cands.extend(d.glob(f"{base_stem}_*.png"))
    seen = set()
    hits = []
    for p in cands:
        if p in seen:
            continue
        seen.add(p)
        if p.exists():
            hits.append(p)
    return max(hits, key=lambda p: p.stat().st_mtime) if hits else None


def esc(s: str) -> str:
    return str(s).replace("&", "&lt;").replace("<", "&lt;").replace(">", "&gt;")


def build_asset_layer(layer: str, assets: dict, src: Path, title: str) -> tuple[Path | None, list[str]]:
    items = [(aid, v) for aid, v in assets.items() if layer_of(aid) == layer]
    if not items:
        return None, []
    cards, missing = [], []
    for aid, v in items:
        prefix = v.get("prefix", aid)
        p = resolve_image(src, prefix, v.get("path", ""))
        if not p:
            missing.append(aid)
            continue
        b64 = thumb_b64(p)
        name = v.get("name", aid)
        check = v.get("check", DEFAULT_CHECK[layer])
        seed = v.get("seed", "?")
        cards.append(
            f'<div class="cell"><div class="imgwrap"><img src="data:image/jpeg;base64,{b64}"></div>'
            f'<div class="cap"><b>{esc(aid)} · {esc(name)}</b>'
            f'<span class="ck">{esc(check)}</span>'
            f'<span class="meta">seed {seed} · {esc(p.name)}</span>'
            f'<span class="verdict">审核结论：☐ 通过　☐ 重 roll　☐ 改提示词</span></div></div>')
    if not cards:
        return None, missing
    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><title>{esc(title)}·{layer}板审核总览</title>
<style>
 body{{margin:0;padding:24px;background:#10141c;color:#e8eaf0;font-family:"Microsoft YaHei",system-ui,sans-serif}}
 h1{{font-size:20px;margin:0 0 4px}}
 .sub{{font-size:13px;color:#9aa3b5;margin-bottom:6px}}
 .gate{{font-size:12px;color:{COLORS[layer]};background:#1a2130;border-left:3px solid {COLORS[layer]};padding:8px 12px;border-radius:4px;margin-bottom:20px}}
 .grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;max-width:1500px}}
 .cell{{background:#1a2130;border:1px solid #2a3245;border-radius:10px;overflow:hidden}}
 .imgwrap{{background:#0c0f16;display:flex;align-items:center;justify-content:center;min-height:200px}}
 .cell img{{width:100%;max-height:320px;object-fit:contain;display:block}}
 .cap{{padding:8px 10px 11px}}
 .cap b{{font-size:13px;display:block}}
 .ck{{font-size:11px;color:#c3c9d6;display:block;margin-top:4px;line-height:1.5}}
 .meta{{font-size:10px;color:#7d8598;display:block;margin-top:4px;word-break:break-all}}
 .verdict{{font-size:11px;color:{COLORS[layer]};display:block;margin-top:6px}}
 .foot{{margin-top:24px;font-size:12px;color:#7d8598;line-height:1.8;max-width:1500px}}
</style></head><body>
<h1>{esc(title)} · {layer}板审核总览（{len(cards)} 张）</h1>
<div class="sub">单文件 · 缩略图内嵌 · 可脱离相对路径独立打开 · 审核通过后才进下一层</div>
<div class="gate">C10 分层门：{LAYER_SUB[layer]}。上层未过，下层不放批。</div>
<div class="grid">{''.join(cards)}</div>
<div class="foot">核对要点为 C10 门人工核对项；结论写入《静帧审核报告》，逐张标通过/重 roll/改提示词。含"未通过/FAIL/待补"字样即 FAIL-closed，不放行下一层。</div>
</body></html>"""
    return html, missing


def shot_number(sid: str, fn: str = "") -> str:
    """从 shot_id 或帧文件名提取镜号（如 S005 / SHOT-EP001-005.png -> 5）。"""
    m = re.search(r"(\d+)$", sid) or re.search(r"(\d+)\.\w*$", fn)
    return str(int(m.group(1))) if m else "?"


def shot_annotation(sid: str, fn: str, row: dict) -> tuple[str, str, str]:
    """从 shotlist 行提取人类可读标注：(镜号, 内容摘要, 景别与镜头内容)。

    规则（F130）：逐镜预览每张必须标注"出的哪一镜"——镜号徽标 + summary 内容摘要
    + detailed_description 的 Camera 段景别内容，供人工核实，不能只给内部 ID。
    """
    num = shot_number(sid, fn)
    summary = (row.get("summary") or "").strip()
    title = re.sub(r"^\[Shot\s*\d+\]\s*", "", summary).rstrip("．.。") or "（无摘要）"
    det = (row.get("detailed_description") or "").strip()
    camera = ""
    m = re.search(r"Camera:\s*(.+)", det)
    if m:
        camera = m.group(1).split(" facing")[0].split("．")[0].split(". ")[0].strip()
    return num, title, camera


def build_frames(frames: dict, src: Path, shotlist: dict, title: str) -> tuple[str, list[str]]:
    cells, missing = [], []
    for sid, v in frames.items():
        fn = v.get("frame", "")
        prefix = v.get("prefix", "")
        p = resolve_image(src, prefix, str(src / fn) if fn else "")
        if not p and fn:
            p = src / fn
        if not p or not p.exists():
            missing.append(sid)
            continue
        b64 = thumb_b64(p, max_w=300, quality=78)
        row = shotlist.get(sid, {})
        num, title_txt, camera = shot_annotation(sid, fn, row)
        blk = esc(row.get("blocking", "") or "（空镜/无人物）")
        people = v.get("people", "?")
        cells.append(f"""<div class="cell">
  <div class="hd"><span class="num">第 {esc(num)} 镜</span> <b>{esc(sid)} · {esc(fn)}</b> <span class="ppl">人数锁 {people}</span></div>
  <img src="data:image/jpeg;base64,{b64}" alt="{esc(sid)}"/>
  <div class="title"><b>内容：{esc(title_txt)}</b></div>
  <div class="cam">景别/镜头：{esc(camera or "（shotlist 无 Camera 段）")}</div>
  <div class="blk"><b>站位期望：</b>{blk}</div>
  <div class="chk">☐站位合格　☐景别构图　☐场景元素　☐服装道具　☐无烧字　☐重roll</div>
</div>""")
    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><title>{esc(title)}·逐镜站位粗审</title>
<style>
 body{{margin:0;padding:20px;background:#10141c;color:#e8eaf0;font-family:"Microsoft YaHei",system-ui,sans-serif}}
 h1{{font-size:20px;margin:0 0 4px}} .sub{{font-size:12px;color:#9aa3b5;margin-bottom:14px}}
 .grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;max-width:1700px}}
 .cell{{background:#1a2130;border:1px solid #2a3245;border-radius:8px;overflow:hidden}}
 .hd{{font-size:12px;padding:6px 8px;background:#222a3b}} .ppl{{color:#9FE1CB;font-size:10px}}
 .num{{display:inline-block;background:#F0997B;color:#10141c;font-weight:bold;font-size:12px;padding:1px 8px;border-radius:10px;margin-right:4px}}
 .title{{font-size:12px;color:#e8eaf0;padding:6px 8px 0}} .cam{{font-size:11px;color:#9FE1CB;padding:2px 8px 0}}
 .cell img{{width:100%;max-height:300px;object-fit:contain;display:block;background:#0c0f16}}
 .blk{{font-size:10px;color:#c3c9d6;padding:6px 8px;word-break:break-all;line-height:1.4}}
 .chk{{font-size:10px;color:#FAC775;padding:6px 8px;border-top:1px solid #2a3245;line-height:1.5}}
</style></head><body>
<h1>{esc(title)} · 逐镜站位粗审（{len(cells)} 镜）</h1>
<div class="sub">C10-b：只审站位/景别构图/场景元素/服装道具/无烧字。不审细节质感与脸（inswapper 兜底）。审核结论写入《静帧审核报告》。</div>
<div class="grid">{''.join(cells)}</div></body></html>"""
    return html, missing


def build_anchor_layer(anchors: dict, root: Path, title: str) -> tuple[str, list[str]]:
    """锚定帧层（挂板流，晚风范式）：每张锚定帧带挂板镜清单 + 核对要点勾选。"""
    cards, missing = [], []
    for aid, v in anchors.items():
        path = Path(v.get("path", ""))
        if not path.is_absolute():
            path = root / path
        b = thumb_b64(path) if path.exists() else None
        if b is None:
            missing.append(f"{aid}（{v.get('path')}）")
            continue
        checks = "".join(f"<div>☐ {esc(c)}</div>" for c in v.get("checks", []))
        cards.append(f"""<div class="cell">
  <div class="hd"><b>{esc(aid)}</b> · {esc(v.get("desc",""))}</div>
  <img src="data:image/jpeg;base64,{b}" alt="{esc(aid)}"/>
  <div class="used">挂板镜：{esc(v.get("used_by","—"))}</div>
  <div class="chk">{checks or "☐ 逐项核对"}</div>
</div>""")
    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><title>{esc(title)}·锚定帧审核</title>
<style>
 body{{margin:0;padding:20px;background:#10141c;color:#e8eaf0;font-family:"Microsoft YaHei",system-ui,sans-serif}}
 h1{{font-size:20px;margin:0 0 4px}} .sub{{font-size:12px;color:#9aa3b5;margin-bottom:14px}}
 .grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;max-width:1700px}}
 .cell{{background:#1a2130;border:1px solid #2a3245;border-radius:8px;overflow:hidden}}
 .hd{{font-size:12px;padding:6px 8px;background:#222a3b}}
 .cell img{{width:100%;object-fit:contain;display:block;background:#0c0f16}}
 .used{{font-size:11px;color:#9FE1CB;padding:6px 8px}}
 .chk{{font-size:10px;color:#FAC775;padding:6px 8px;border-top:1px solid #2a3245;line-height:1.5}}
</style></head><body>
<h1>{esc(title)} · 锚定帧审核（{len(cards)} 张）</h1>
<div class="sub">C10 锚定帧层：锚定帧是挂板出帧的构图强先验，逐项核对结构性元素（§59 第六查：母版结构性元素必须齐全）。审核结论写入《静帧审核报告》。</div>
<div class="grid">{''.join(cards)}</div></body></html>"""
    return html, missing


def load_shotlist(path: str | None) -> dict:
    if not path:
        return {}
    out = {}
    with open(path, encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            out[r.get("shot_id", "")] = r
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="通用资产审核总览生成器（C10/C10-b）")
    ap.add_argument("--root", required=True, help="项目根目录")
    ap.add_argument("--assets-json", help="资产板出图台账 JSON")
    ap.add_argument("--frames-json", help="首帧出图台账 JSON")
    ap.add_argument("--src", required=True, help="ComfyUI output 源目录（如 output/第二样本）")
    ap.add_argument("--out-dir", help="HTML 落点（默认 <root>/分镜/资产）")
    ap.add_argument("--csv", help="shotlist.csv（可选，供逐镜站位期望）")
    ap.add_argument("--title", default="资产审核", help="片名标题")
    ap.add_argument("--ver", default="1", help="审核报告版本号")
    ap.add_argument("--anchors-json", help="锚定帧计划 JSON（挂板流可选层）：{ID:{desc,path,used_by,checks[]}}")
    a = ap.parse_args()

    root = Path(a.root)
    src = Path(a.src)
    out_dir = Path(a.out_dir) if a.out_dir else root / "分镜" / "资产"
    out_dir.mkdir(parents=True, exist_ok=True)
    assets = json.loads(Path(a.assets_json).read_text(encoding="utf-8")) if a.assets_json else {}
    frames = json.loads(Path(a.frames_json).read_text(encoding="utf-8")) if a.frames_json else {}
    shotlist = load_shotlist(a.csv)

    all_missing: list[str] = []
    made: list[Path] = []
    for layer in ("人物", "场景", "道具", "其他"):
        if not any(layer_of(k) == layer for k in assets):
            continue
        html, miss = build_asset_layer(layer, assets, src, a.title)
        if html:
            p = out_dir / LAYER_FILES[layer]
            p.write_text(html, encoding="utf-8")
            made.append(p)
            print(f"生成 {p.name}  {p.stat().st_size/1024:.0f} KB")
        all_missing += [f"{layer}/{m}" for m in miss]

    anchors = json.loads(Path(a.anchors_json).read_text(encoding="utf-8")) if a.anchors_json else {}
    if anchors:
        html, miss = build_anchor_layer(anchors, root, a.title)
        p = out_dir / "资产总览-锚定帧.html"
        p.write_text(html, encoding="utf-8")
        made.append(p)
        print(f"生成 {p.name}  {p.stat().st_size/1024:.0f} KB  ({len(anchors)} 张)")
        all_missing += [f"anchors/{m}" for m in miss]

    if frames:
        html, miss = build_frames(frames, src, shotlist, a.title)
        p = out_dir / "资产总览-逐镜站位粗审.html"
        p.write_text(html, encoding="utf-8")
        made.append(p)
        print(f"生成 {p.name}  {p.stat().st_size/1024:.0f} KB  ({len(frames)} 镜)")
        all_missing += [f"frames/{m}" for m in miss]

    # 审核记录模板
    report = out_dir / f"静帧审核报告_v{a.ver}.md"
    if not report.exists():
        lines = [f"# {a.title} · 静帧审核报告 v{a.ver}", "",
                 "> C10 分层总览审核门 + C10-b 逐镜站位粗审门。逐张勾选结论；任一未通过项列返工清单。", ""]
        for layer in ("人物", "场景", "道具"):
            fn = LAYER_FILES[layer]
            if any(p.name == fn for p in made):
                lines += [f"## {layer}板", "", f"- 总览：`{fn}`", "- 审核结论：☐ 全部通过　☐ 部分重 roll", "- 重 roll 清单：无", ""]
        if any("锚定帧" in p.name for p in made):
            lines += ["## 锚定帧", "", "- 总览：`资产总览-锚定帧.html`", "- 审核结论：☐ 全部通过　☐ 部分重 roll", "- 重 roll 清单：无", ""]
        if any("逐镜站位" in p.name for p in made):
            lines += ["## 逐镜站位粗审", "", "- 总览：`资产总览-逐镜站位粗审.html`", "- 审核结论：☐ 全部通过　☐ 部分重 roll", "- 重 roll 清单：无", ""]
        lines += ["## 放行结论", "", "审核放行结论：待审", "", "> 人工逐张核对总览后，把“待审”改成“放行”才放行下一层；有未清项写“不放行”并列返工清单。", ""]
        report.write_text("\n".join(lines), encoding="utf-8")
        print(f"生成 {report.name}（审核模板，待人工填写）")

    if all_missing:
        print(f"[警告] {len(all_missing)} 项图片未找到：{', '.join(all_missing[:12])}")
    print(f"完成：{len(made)} 份总览 -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
