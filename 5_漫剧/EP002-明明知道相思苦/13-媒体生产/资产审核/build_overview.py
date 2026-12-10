#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 C10 分层总览审核门生成人物/场景/道具三层审核总览页（单文件 HTML，base64 内嵌缩略图）。

三层顺序不可跳：人物板总览 → 场景总览 → 道具总览 →（锚定帧）→ 分镜逐镜帧总览。
上层审核未过，下层不放批。缩略图内嵌，HTML 脱离相对路径可独立打开。

用法：
  "D:/ComfyUI-aki-v3.2/python/python.exe" build_overview.py
"""
from __future__ import annotations

import base64
import io
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
PROJ = HERE.parent.parent  # .../EP002-明明知道相思苦
sys.path.insert(0, str(HERE.parent / "出图"))
import gen_assets as G  # noqa: E402

SRC = Path(r"D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦")

# 资产 ID -> 落地路径（优先项目内已落地件，回退 ComfyUI 源图）
LANDING = {
    "CAST-SHEET": "chars/IMG-CAST-SHEET.png",
    "COSTUME-PAIR": "props/IMG-COSTUME-PAIR.png",
    "SCENE-CLASSROOM": "scenes/IMG-EP1-CLASSROOM-PLATE.png",
    "SCENE-ROOFTOP": "scenes/IMG-EP1-ROOFTOP-PLATE.png",
    "SCENE-STATION": "scenes/IMG-EP1-STATION-PLATE.png",
    "SCENE-GATE": "scenes/IMG-EP1-GATE-PLATE.png",
    "SCENE-EP1-CANTEEN": "scenes/IMG-EP1-CANTEEN-PLATE.png",
    "SCENE-EP1-WALKDESK": "scenes/IMG-EP1-WALKDESK-PLATE.png",
    "SCENE-EP1-RAINPATH": "scenes/IMG-EP1-RAINPATH-PLATE.png",
    "SCENE-EP1-PHOTO": "scenes/IMG-EP1-PHOTO-PLATE.png",
    "SCENE-EP1-STATION": "scenes/IMG-EP1-STATION-PLATE.png",
    "SCENE-EP1-GATE": "scenes/IMG-EP1-GATE-PLATE.png",
    "SCENE-EP1-PLATFORM": "scenes/IMG-EP1-PLATFORM-PLATE.png",
    "SCENE-EP1-CROWD": "scenes/IMG-EP1-CROWD-PLATE.png",
    "SCENE-EP1-DORM": "scenes/IMG-EP1-DORM-PLATE.png",
    "SCENE-EP2-APT": "scenes/IMG-EP2-APT-PLATE.png",
    "SCENE-EP2-DINING": "scenes/IMG-EP2-DINING-PLATE.png",
    "SCENE-EP2-ALLEY": "scenes/IMG-EP2-ALLEY-PLATE.png",
    "SCENE-EP2-SILHOUETTE": "scenes/IMG-EP2-SILHOUETTE-PLATE.png",
    "SCENE-EP2-SNOWGATE": "scenes/IMG-EP2-SNOWGATE-PLATE.png",
    "SCENE-EP2-LAMP": "scenes/IMG-EP2-LAMP-PLATE.png",
}
ASSET_LIB = {"CAST-LYX-EP01", "CAST-LYX-EP02", "CAST-SWQ-EP01", "CAST-SWQ-EP02",
             "CAST-DAFEI", "CAST-QIAOQIAO", "PROP-TICKET", "PROP-ENVELOPE",
             "PROP-UMBRELLA", "STYLE-SUMMER", "STYLE-WINTER"}

# 分层：id -> (核对要点, 层)
CHECKS = {
    # 人物板
    "CAST-LYX-EP01": ("三视图全身入镜；脚/白鞋/地面完整不裁切；浅蓝格纹衬衫+左手腕深蓝手绳；同脸一致", "人物"),
    "CAST-LYX-EP02": ("五年后同脸；深蓝工装+工装靴+左手腕手绳；无眼镜无胡茬；全身脚鞋地面完整", "人物"),
    "CAST-SWQ-EP01": ("白裙+米色开衫+帆布鞋；无浓妆无耳饰；三视图同脸；全身脚鞋地面完整", "人物"),
    "CAST-SWQ-EP02": ("五年后同脸；驼色大衣+暗红围巾+高筒靴；无浓妆无耳饰；全身脚鞋地面完整", "人物"),
    "CAST-DAFEI": ("圆脸寸头+花衬衫；配角独立形象；全身脚鞋地面完整；无饰品", "人物"),
    "CAST-QIAOQIAO": ("高马尾+浅黄卫衣+牛仔裤；天然黑发非染；全身脚鞋地面完整；无饰品", "人物"),
    "CAST-SHEET": ("四人明显区分（2男2女）；每人全身脚鞋地面可见；无重复脸/无多肢/无裁脚", "人物"),
    "COSTUME-PAIR": ("两套服装左右并列（毕业季↔五年后）；深蓝手绳两态都出现；无文字乱码", "人物"),
    # 场景板
    "SCENE-CLASSROOM": ("2016空教室；午后斜射光+吊扇阴影；黑板粉笔字；窗外梧桐；无人物", "场景"),
    "SCENE-ROOFTOP": ("教学楼天台夜；栏杆前景横线+城市灯1/3；冷灰+远暖；无月无人物", "场景"),
    "SCENE-STATION": ("高铁站广场玻璃幕墙；正午顶光短影；高角度俯视；无可读文字", "场景"),
    "SCENE-GATE": ("母校校门初雪夜；对称构图；橘灯唯一暖源+冷蓝雪夜；无人物", "场景"),
    "SCENE-EP1-CANTEEN": ("食堂散伙饭；日光灯+窗光；圆桌转盘；仅模糊背景人影", "场景"),
    "SCENE-EP1-WALKDESK": ("图书馆长桌；斜窗光+微尘；低机位沿桌；笔在桌面；无人物", "场景"),
    "SCENE-EP1-RAINPATH": ("雨中校园通道；阴天散射+湿路反光；纵深小径；无人物", "场景"),
    "SCENE-EP1-PHOTO": ("毕业合影位；教学楼台阶正面；暖午后光；无人物", "场景"),
    "SCENE-EP1-STATION": ("车站人流晨；玻璃顶日光；高角度；指示牌无可读文字", "场景"),
    "SCENE-EP1-GATE": ("检票口一排纵深；冷色室内光；旅客模糊；无可读文字", "场景"),
    "SCENE-EP1-PLATFORM": ("空站台午后；开敞日光长影；站沿纵深；无人物", "场景"),
    "SCENE-EP1-CROWD": ("人群大远景；极远景高机位；两个小人相背而行；平板阴天", "场景"),
    "SCENE-EP1-DORM": ("宿舍夜雨打窗；手机屏唯一光源；桌床角落；无人物", "场景"),
    "SCENE-EP2-APT": ("五年后室内夜；桌角特写+手机屏微光；冷蓝+单暖；无人物", "场景"),
    "SCENE-EP2-DINING": ("同学聚餐包间；暖吊灯；大圆桌；仅模糊座椅人影", "场景"),
    "SCENE-EP2-ALLEY": ("旧教学楼夜走廊；冷廊灯深影；两头纵深；无人物", "场景"),
    "SCENE-EP2-SILHOUETTE": ("走廊剪影；单顶灯居中对称；硬光压成剪影；初雪", "场景"),
    "SCENE-EP2-SNOWGATE": ("雪夜校门；对称门柱框景；橘灯唯一暖源；中雪；无人物", "场景"),
    "SCENE-EP2-LAMP": ("路灯下同构图（呼应毕业夜）；灯居中顶部；冷蓝雪+橘灯；无人物", "场景"),
    "STYLE-SUMMER": ("毕业夏风格帧；绿罩台灯+斜窗光微尘；暖金+深蓝点缀；无人物", "场景"),
    "STYLE-WINTER": ("重逢冬风格帧；深夜路灯居中顶部；初雪；冷蓝+橘灯；理想无车无人", "场景"),
    # 道具板
    "PROP-TICKET": ("整张票完整入镜不裁切；票面无乱码/无真实车次/logo（重做版应为空白示意条）", "道具"),
    "PROP-ENVELOPE": ("白信封；磨角无邮票；封口未全封；平铺特写；无文字", "道具"),
    "PROP-UMBRELLA": ("折叠深蓝伞；发白扣带；悬挂特写；冷光灰底；无文字", "道具"),
}

LAYER_FILES = {
    "人物": "资产总览-人物板.html",
    "场景": "资产总览-场景板.html",
    "道具": "资产总览-道具板.html",
}
LAYER_SUB = {
    "人物": "人物板 → 场景 → 道具（本层为第一道闸，未过不放场景批）",
    "场景": "场景板 → 道具 → 锚定帧（人物层过审后才放行本层）",
    "道具": "道具板 → 锚定帧 → 逐镜帧（场景层过审后才放行本层）",
}
COLORS = {"人物": "#F0997B", "场景": "#9FE1CB", "道具": "#FAC775"}


def find_image(aid: str) -> Path:
    if aid in LANDING:
        p = PROJ / LANDING[aid]
        if p.exists():
            return p
    if aid in ASSET_LIB:
        p = PROJ / "13-媒体生产" / "资产库" / f"{aid}.png"
        if p.exists():
            return p
    fs = sorted(SRC.glob(f"{aid}_*.png"))
    if fs:
        return fs[-1]
    raise FileNotFoundError(f"资产图缺失: {aid}")


def thumb_b64(path: Path, max_w: int = 480) -> str:
    im = Image.open(path).convert("RGB")
    if im.width > max_w:
        h = round(im.height * max_w / im.width)
        im = im.resize((max_w, h), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=82)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def build(layer: str) -> Path:
    ids = [a["id"] for a in G.ASSETS if CHECKS.get(a["id"], (None, None))[1] == layer]
    name_of = {a["id"]: a["name"] for a in G.ASSETS}
    cards = []
    for aid in ids:
        p = find_image(aid)
        b64 = thumb_b64(p)
        check, _ = CHECKS[aid]
        cards.append(
            f'<div class="cell"><div class="imgwrap"><img src="data:image/jpeg;base64,{b64}"></div>'
            f'<div class="cap"><b>{aid} · {name_of.get(aid, aid)}</b>'
            f'<span class="ck">{check}</span>'
            f'<span class="meta">source: {p.relative_to(PROJ) if PROJ in p.parents else p.name} · seed {next((a["seed"] for a in G.ASSETS if a["id"]==aid), "?")}</span>'
            f'<span class="verdict">审核结论：☐ 通过　☐ 重 roll　☐ 改提示词</span></div></div>')
    title = f"《明明知道相思苦》· {layer}板资产审核总览"
    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><title>{title}</title>
<style>
 body{{margin:0;padding:24px;background:#10141c;color:#e8eaf0;font-family:"Microsoft YaHei",system-ui,sans-serif}}
 h1{{font-size:20px;margin:0 0 4px}}
 .sub{{font-size:13px;color:#9aa3b5;margin-bottom:6px}}
 .gate{{font-size:12px;color:{COLORS[layer]};background:#1a2130;border-left:3px solid {COLORS[layer]};padding:8px 12px;border-radius:4px;margin-bottom:20px}}
 .grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;max-width:1500px}}
 .cell{{background:#1a2130;border:1px solid #2a3245;border-radius:10px;overflow:hidden}}
 .imgwrap{{background:#0c0f16;display:flex;align-items:center;justify-content:center;min-height:220px}}
 .cell img{{width:100%;max-height:340px;object-fit:contain;display:block}}
 .cap{{padding:8px 10px 11px}}
 .cap b{{font-size:13px;display:block}}
 .ck{{font-size:11px;color:#c3c9d6;display:block;margin-top:4px;line-height:1.5}}
 .meta{{font-size:10px;color:#7d8598;display:block;margin-top:4px;word-break:break-all}}
 .verdict{{font-size:11px;color:{COLORS[layer]};display:block;margin-top:6px}}
 .foot{{margin-top:24px;font-size:12px;color:#7d8598;line-height:1.8;max-width:1500px}}
</style></head><body>
<h1>{title}（{len(ids)} 张）</h1>
<div class="sub">单文件 · 缩略图内嵌 · 可脱离相对路径独立打开 · 审核通过后才进下一层</div>
<div class="gate">C10 分层门：{LAYER_SUB[layer]}。上层未过，下层不放批。</div>
<div class="grid">{''.join(cards)}</div>
<div class="foot">
 核对要点为 C10 门人工核对项：人物板看三视图/脚鞋地面/同脸；场景板看年代季节光线/无可读文字/无人物；道具板看完整入镜/无乱码/母题特征。<br>
 审核结论写入同目录《静帧审核报告_v1.md》，逐张标通过/重 roll/改提示词；任一 FAIL 只重出问题张，不整批返工。审核报告含“未通过/FAIL/待补”字样即 FAIL-closed，不放行下一层。<br>
 已知瑕疵：STYLE-WINTER 有车辆（设定禁车，仅作色调锚可接受）；SCENE-CLASSROOM 黑板粉笔字曾为英文（首版，已以 IMG-EP1-CLASSROOM 落地版为准）；PROP-TICKET 首版乱码已换 seed 重做。
</div></body></html>"""
    out = HERE / LAYER_FILES[layer]
    out.write_text(html, encoding="utf-8")
    return out


def main() -> int:
    for layer in ("人物", "场景", "道具"):
        out = build(layer)
        print(f"生成 {out.name}  {out.stat().st_size/1024:.0f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
