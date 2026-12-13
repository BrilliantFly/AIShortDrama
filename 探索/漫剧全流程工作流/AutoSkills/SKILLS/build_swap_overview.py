#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""换脸层前后对比总览（C11 人工审核总览 · 固化自 EP002《相思苦》build_swap_overview.py）。

把逐镜的 换脸前(起始帧) | 换脸后(inswapper) 并排拼成单文件 HTML（base64 内嵌，可独立打开），
供 C11 换脸画质人工对比审核。审核要点：是否生效、有无复制人/错位/色块；换脸前后视觉差异小
属正常（源脸与起始帧脸同源，inswapper 作用是跨镜锁死同一张脸）。

用法（需带 PIL 的 Python，如 ComfyUI 自带）：
  python build_swap_overview.py --frames-dir <input/项目/frames 或 项目/frames> \
      --swap-dir "<ComfyUI output>/<项目>/swap" --log <swap_faces_log.json> \
      --out <项目/分镜/资产/资产总览-换脸前后对比.html> --title <片名> [--shots S001 S002 ...]

约定：换脸前 = <frames-dir>/<SID>.png（或 SHOT-<SID>.png）；换脸后 = <swap-dir>/<SID>_*.png 取最新。
缺省全跑台账里的镜；给 --shots 只跑指定镜。缺失清单打出且退出码 1（FAIL-closed）。
"""
from __future__ import annotations
import argparse
import base64
import io
import json
import sys
from pathlib import Path

from PIL import Image

GENDER_CN = {"male": "男脸", "female": "女脸", "no": "可见主角"}


def thumb_b64(path: Path, w: int = 220) -> str:
    with Image.open(path) as im:
        im = im.convert("RGB")
        h = round(im.height * w / im.width)
        im = im.resize((w, h), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=76)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def find_before(frames_dir: Path, sid: str) -> Path | None:
    for pat in (f"SHOT-{sid}.png", f"{sid}.png"):
        p = frames_dir / pat
        if p.exists():
            return p
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description="换脸前后对比总览（C11）")
    ap.add_argument("--frames-dir", required=True, help="换脸前起始帧目录")
    ap.add_argument("--swap-dir", required=True, help="换脸输出目录（<SID>_*.png）")
    ap.add_argument("--log", help="swap_faces_log.json（可选，供锁脸策略标注）")
    ap.add_argument("--out", required=True, help="输出 HTML 路径")
    ap.add_argument("--title", default="换脸审核", help="片名标题")
    ap.add_argument("--shots", nargs="*", help="只跑指定镜（缺省=台账全部或目录扫描）")
    a = ap.parse_args()

    frames_dir, swap_dir = Path(a.frames_dir), Path(a.swap_dir)
    entries = json.loads(Path(a.log).read_text(encoding="utf-8")) if a.log else {}
    # 默认镜号以 swap 目录实存为准（台账可能含多 EP，跨 EP 键会误报缺失）
    sids = [s[5:] if s.startswith("SHOT-") else s
            for s in (a.shots or sorted({p.stem.split("_")[0] for p in swap_dir.glob("*.png")}))]

    cells, missing, skip = [], [], 0
    for sid in sids:
        e = entries.get(sid, {})
        if e.get("skip"):
            skip += 1
            continue
        before = find_before(frames_dir, sid)
        # 兼容清洗名 S003.png / SHOT-S003.png 与 SaveImage 编号名 S003_00001_.png（取最新）
        direct = [swap_dir / n for n in (f"{sid}.png", f"SHOT-{sid}.png") if (swap_dir / n).exists()]
        numbered = sorted(swap_dir.glob(f"*{sid}_*.png"))
        cands = direct + numbered
        after = cands[-1] if cands else None
        if before is None or after is None:
            missing.append(sid)
            continue
        steps = e.get("steps", [])
        strat = "；".join(
            f"{s.get('role', s.get('face', '?'))}({GENDER_CN.get(s.get('gender', ''), s.get('gender', '?'))})"
            for s in steps) or "—"
        b, aa = thumb_b64(before), thumb_b64(after)
        cells.append(f"""<div class="cell">
  <div class="hd">SHOT-{sid}</div>
  <div class="pair"><figure><img src="data:image/jpeg;base64,{b}"/><figcaption>换脸前</figcaption></figure>
  <figure><img src="data:image/jpeg;base64,{aa}"/><figcaption>换脸后</figcaption></figure></div>
  <div class="strat"><b>锁脸：</b>{strat}</div>
</div>""")

    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><title>换脸前后对比总览 · {a.title}</title>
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
<h1>《{a.title}》· 换脸前后对比总览（inswapper 锁脸层 · C11）</h1>
<div class="sub">{len(cells)} 镜换脸 · {skip} 空镜跳过 · ReActorFaceSwap</div>
<div class="rule"><b>审核要点：</b>换脸是否生效、有无复制人/错位/色块。换脸前后差异小属正常（源脸与起始帧同源，inswapper 跨镜锁脸，不是变脸）。<br>
<b>防漏：</b>本 HTML 存在且被 check_asset_review 消费（--swap-dir 给了就必查），换脸层未审不得进视频。</div>
<div class="grid">{''.join(cells)}</div>
{f'<div class="warn" style="margin-top:20px">缺失：{"; ".join(missing)}</div>' if missing else ""}
</body></html>"""
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"生成 {out}：{len(cells)} 镜，跳过 {skip} 空镜，缺失 {len(missing)}")
    if missing:
        print("缺失：", "；".join(missing))
    return 0 if not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
