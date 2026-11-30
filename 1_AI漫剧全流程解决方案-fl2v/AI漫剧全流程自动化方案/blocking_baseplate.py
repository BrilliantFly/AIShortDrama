#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
blocking_baseplate.py — 从站位契约生成「站位示意底图」（PNG，纯标准库）

为什么需要它（2026-11-30 排查）
------------------------------
「分镜图片人物站位经常不对」的三个结构性缺口，本脚本补其中一个：

  缺口 A：出图是纯 T2I（本机三阶段模板 LoadImage=0），没有任何图像级站位锚
  缺口 B：出图后没有任何**独立基准**能判断"首帧站位对不对"
         —— fl2v 首帧像素锁会把错误钉死并放大，而下游只能相信首帧
  缺口 C：分镜的「对位」是抽象世界坐标，人工核对时无法一眼看出谁该在画面哪侧

本脚本产出两张东西：

  1. **站位底图 PNG**（<项目>/work/BLOCK-<shot>.png）
     画的是"这一镜应该长什么样"的极简构图示意：
       · 画面左/中/右三根竖线分区（16:9 画幅，按 1/3 分）
       · 每个角色一个色块，色块所在列 = 其画面位置
       · 色块高度 = 景深（前景最大、后景最小）
       · 上下排列关系 = 前后遮挡关系
       · **v2**：色块旁箭头 = 朝向（facing）；色块下方地标条 = 场景地标（anchor）
     用途有二：
       a) **人工核对基准**：出图后与首帧并排看，一眼看出站位反没反、
          方向对不对、人还在不在原地
          （这是目前唯一不依赖模型的独立判据）
       b) **可选图像级锚**：当出图模板含 LoadImage 槽时，可把它作为
          pass1/pass2 的参考图挂进去，让编辑链"照着摆位重绘"

  2. **底图侧车 JSON**（同名 .json）：记录该底图对应的站位契约原文，
     便于程序回读、便于审片留痕。

本机现状说明（务必知悉）
------------------------
  本机 n5_zimage_single.json 是 `_single_stage=true` 的纯 T2I 模板
  （stage0/pass1/pass2 三个阶段的 LoadImage 计数均为 0），
  **挂不上参考图**。因此当前本机运行时，底图只作为**人工核对基准**存在；
  底图自动挂载逻辑已实现，等有 2511 编辑链的机器上自动生效。

无第三方依赖：PNG 用 zlib + struct 手写，不依赖 Pillow。

用法：
  python blocking_baseplate.py --csv shotlist.csv --out-dir out/work
  python blocking_baseplate.py --csv shotlist.csv --out-dir out/work --shot S002
  python blocking_baseplate.py --csv shotlist.csv --out-dir out/work --dryrun
"""

from __future__ import annotations

import argparse
import csv
import json
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blocking import (  # noqa: E402
    BLOCKING_COLUMN,
    parse_blocking,
)

# ---------------------------------------------------------------- 画布

W, H = 768, 432          # 16:9
BG = (24, 24, 28)
GRID = (58, 58, 66)
AXIS = (86, 86, 96)
LABEL_BG = (38, 38, 44)
LABEL_FG = (232, 232, 238)

# 角色配色（按出现顺序轮换）
PALETTE = [
    (206, 122, 84),    # 暖橙
    (94, 148, 196),   # 冷蓝
    (126, 178, 118),   # 青绿
    (176, 136, 196),   # 紫
    (208, 178, 96),    # 赭黄
]

# 景深 → 色块高度占比
DEPTH_H = {
    "foreground": 0.62,
    "midground": 0.42,
    "background": 0.28,
}

# 画面水平位置 → 竖线分区（比例位置）
ZONE_X = {"LEFT": 0.0, "CENTER": 0.5, "RIGHT": 1.0}

# 角色色块不贴边：往画面内侧收
INSET = 0.13            # 相对半宽的收进比例

# 标签条高度（底部）
# v2：加高一档——朝向图例放第二行，否则会画到画幅外被裁掉。
LABEL_H = 48


def _px(canvas: list[list[tuple[int, int, int]]], x: int, y: int,
        color: tuple[int, int, int]) -> None:
    if 0 <= x < W and 0 <= y < H:
        canvas[y][x] = color


def _rect(canvas, x0, y0, x1, y1, color) -> None:
    x0, x1 = max(0, int(x0)), min(W, int(x1))
    y0, y1 = max(0, int(y0)), min(H, int(y1))
    for y in range(y0, y1):
        row = canvas[y]
        for x in range(x0, x1):
            row[x] = color


def _frame_rect(canvas, x0, y0, x1, y1, color, w=2) -> None:
    _rect(canvas, x0, y0, x1, y0 + w, color)
    _rect(canvas, x0, y1 - w, x1, y1, color)
    _rect(canvas, x0, y0, x0 + w, y1, color)
    _rect(canvas, x1 - w, y0, x1, y1, color)


def _vline(canvas, x, y0, y1, color, w=1) -> None:
    _rect(canvas, x - w // 2, y0, x + w // 2 + 1, y1, color)


def write_png(path: Path, canvas: list[list[tuple[int, int, int]]]) -> None:
    """把 RGB 像素矩阵写成 PNG（真彩色 8bit，无第三方依赖）。"""
    raw = bytearray()
    for row in canvas:
        raw.append(0)                      # filter type 0 (None)
        for (r, g, b) in row:
            raw += bytes((r, g, b))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


# ---------------------------------------------------------------- 绘制

def _tiny_font(ch: str) -> list[str]:
    """3x5 点阵字模（够画 A-Z 0-9 与少数符号），用于在色块上标角色序号。"""
    FONT = {
        "A": ["010", "101", "111", "101", "101"],
        "B": ["110", "101", "110", "101", "110"],
        "C": ["011", "100", "100", "100", "011"],
        "D": ["110", "101", "101", "101", "110"],
        "E": ["111", "100", "110", "100", "111"],
        "F": ["111", "100", "110", "100", "100"],
        "G": ["011", "100", "101", "101", "011"],
        "H": ["101", "101", "111", "101", "101"],
        "I": ["111", "010", "010", "010", "111"],
        "J": ["001", "001", "001", "101", "010"],
        "K": ["101", "110", "100", "110", "101"],
        "L": ["100", "100", "100", "100", "111"],
        "M": ["101", "111", "111", "101", "101"],
        "N": ["101", "111", "111", "111", "101"],
        "O": ["010", "101", "101", "101", "010"],
        "P": ["110", "101", "110", "100", "100"],
        "Q": ["010", "101", "101", "111", "011"],
        "R": ["110", "101", "110", "110", "101"],
        "S": ["011", "100", "010", "001", "110"],
        "T": ["111", "010", "010", "010", "010"],
        "U": ["101", "101", "101", "101", "111"],
        "V": ["101", "101", "101", "101", "010"],
        "W": ["101", "101", "111", "111", "101"],
        "X": ["101", "101", "010", "101", "101"],
        "Y": ["101", "101", "010", "010", "010"],
        "Z": ["111", "001", "010", "100", "111"],
        "0": ["111", "101", "101", "101", "111"],
        "1": ["010", "110", "010", "010", "111"],
        "2": ["110", "001", "010", "100", "111"],
        "3": ["111", "001", "010", "001", "111"],
        "4": ["101", "101", "111", "001", "001"],
        "5": ["111", "100", "110", "001", "110"],
        "6": ["011", "100", "111", "101", "111"],
        "7": ["111", "001", "010", "010", "010"],
        "8": ["111", "101", "111", "101", "111"],
        "9": ["111", "101", "111", "001", "110"],
        " ": ["000", "000", "000", "000", "000"],
    }
    return FONT.get(ch.upper(), FONT[" "])


def _draw_text(canvas, x: int, y: int, text: str, color, scale: int = 4) -> None:
    """用 3x5 点阵在画布上写 ASCII 文本。"""
    cx = x
    for ch in text:
        glyph = _tiny_font(ch)
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    _rect(canvas, cx + gx * scale, y + gy * scale,
                          cx + (gx + 1) * scale, y + (gy + 1) * scale, color)
        cx += 4 * scale


def _arrow_right(canvas, x: int, y: int, length: int, color, w: int = 3) -> None:
    """朝右箭头（v2：朝向指示）。"""
    # 箭杆
    _rect(canvas, x, y - w // 2, x + length - 6, y + w // 2 + 1, color)
    # 箭头（用逐行收窄的三角）
    tip = x + length - 1
    for i in range(6):
        yy = y - 5 + i
        _rect(canvas, tip - i, yy, tip, yy + 1, color)


def _arrow_left(canvas, x: int, y: int, length: int, color, w: int = 3) -> None:
    """朝左箭头（v2：朝向指示）。"""
    _rect(canvas, x + 6, y - w // 2, x + length, y + w // 2 + 1, color)
    tip = x
    for i in range(6):
        yy = y - 5 + i
        _rect(canvas, tip, yy, tip + i, yy + 1, color)


def _arrow_up(canvas, x: int, y: int, length: int, color, w: int = 3) -> None:
    """朝上箭头 = 背对镜头走向纵深（facing AWAY）。"""
    _rect(canvas, x - w // 2, y, x + w // 2 + 1, y + length - 6, color)
    tip = y
    for i in range(6):
        xx = x - 5 + i
        _rect(canvas, xx, tip, xx + 1, tip + i, color)


def _arrow_down(canvas, x: int, y: int, length: int, color, w: int = 3) -> None:
    """朝下箭头 = 面向镜头（facing CAMERA）。"""
    _rect(canvas, x - w // 2, y - length + 6, x + w // 2 + 1, y, color)
    tip = y
    for i in range(6):
        xx = x - 5 + i
        _rect(canvas, xx, tip - i, xx + 1, tip, color)


def draw_baseplate(items: list) -> list[list[tuple[int, int, int]]]:
    """按站位契约画构图示意。items = blocking.Blocking 列表。"""
    canvas = [[BG for _ in range(W)] for _ in range(H)]
    field_h = H - LABEL_H

    # 三分线：LEFT 区中心、CENTER 区中心、RIGHT 区中心
    centers = {}
    for zone, frac in ZONE_X.items():
        x = int(frac * (W - 1))
        centers[zone] = x
        _vline(canvas, x, 0, field_h, GRID, w=1)
    # 画幅边界
    _frame_rect(canvas, 1, 1, W - 2, field_h - 2, AXIS, w=2)

    # 角色色块：按景深排前后（背景先画，前景后画 → 前景覆盖背景）
    # 编号按**契约原始顺序**（1 = 契约里第一个角色），不按景深序，
    # 否则"角色2在左"会与 JSON 里的第 2 项对不上号，核对时反而误导。
    indexed = list(enumerate(items))
    ordered = [b for _, b in sorted(indexed, key=lambda t: DEPTH_H.get(t[1].depth, 0.42))]
    for i, b in enumerate(ordered):
        orig_index = [x.name for x in items].index(b.name) + 1
        color = PALETTE[(orig_index - 1) % len(PALETTE)]
        h_ratio = DEPTH_H.get(b.depth, 0.42)
        box_h = int(field_h * h_ratio * 0.52)
        box_w = int(box_h * 0.42)
        cx = centers.get(b.horiz, W // 2)
        # 色块往画面内侧收，避免贴边被裁。
        # v2：内收量还要给「朝向箭头」留出空间——箭头画在色块外侧，
        # 若角色站在画面最左/最右，箭头会被画幅裁掉，看不出方向。
        arrow_pad = 34 if b.facing else 0
        cx = int(cx + (0 if b.horiz == "CENTER" else
                       (box_w * INSET * 2 + arrow_pad if b.horiz == "LEFT"
                        else -box_w * INSET * 2 - arrow_pad)))
        cx = max(box_w // 2 + 6, min(W - box_w // 2 - 6, cx))
        # 前景略偏下、后景略偏上，营造纵深
        baseline = int(field_h * (0.90 - 0.26 * (1 - h_ratio)))
        x0 = cx - box_w // 2
        x1 = cx + box_w // 2
        y0 = baseline - box_h
        y1 = baseline
        _rect(canvas, x0, y0, x1, y1, color)
        _frame_rect(canvas, x0, y0, x1, y1, (255, 255, 255), w=2)
        # 头顶标记
        _rect(canvas, cx - box_w // 4, y0 - 8, cx + box_w // 4, y0 - 4, color)
        # 角色序号（契约原始顺序），便于与契约 JSON 对照
        tag = str(orig_index)
        tw = len(tag) * 4 * 4
        _draw_text(canvas, cx - tw // 2, y0 + 10, tag, (255, 255, 255), scale=4)

        # ---- v2：朝向箭头 ----
        # 放在色块头顶上方，指向人物面朝的方向。
        # AWAY（背对镜头）画朝上箭头 = 走向画面纵深；
        # CAMERA（面向镜头）画朝下箭头 = 面向观众。
        if b.facing:
            ay = y0 - 26
            aw = 30
            if b.facing == "LEFT":
                _arrow_left(canvas, cx - aw - 4, ay, aw, (255, 232, 150), w=3)
            elif b.facing == "RIGHT":
                _arrow_right(canvas, cx + 4, ay, aw, (255, 232, 150), w=3)
            elif b.facing == "AWAY":
                _arrow_up(canvas, cx, ay - 14, 26, (255, 232, 150), w=3)
            elif b.facing == "CAMERA":
                _arrow_down(canvas, cx, baseline + 20, 26, (255, 232, 150), w=3)

        # ---- v2：场景地标条 ----
        # 画在色块脚下的地面上：一条横条 + 地标首字母缩写。
        # 人工核对时看"人还站在那个地标旁没有"。
        if b.anchor:
            tag2 = b.anchor.replace("_", " ")[:12].upper()
            bar_y = min(baseline + 4, field_h - 12)
            bar_w = max(18, min(120, len(tag2) * 8))
            # 地标条也留出画幅边距，避免贴边被裁（右侧角色尤其明显）
            bar_x0 = max(2, min(W - bar_w - 2, cx - bar_w // 2))
            _rect(canvas, bar_x0, bar_y, bar_x0 + bar_w, bar_y + 4, (120, 96, 60))
            _draw_text(canvas, bar_x0 + 3, bar_y + 6, tag2, (200, 176, 120), scale=2)

    # 地面线
    _vline(canvas, 0, int(field_h * 0.90), field_h, AXIS, w=1)

    # 底部标签条：左侧区/中区/右侧区 + 角色色例
    _rect(canvas, 0, field_h, W, H, LABEL_BG)
    _vline(canvas, 0, field_h, H, AXIS, w=1)
    # 色例靠左排（占用左侧区下方），分区标签只画 CENTER / RIGHT，避免重叠
    lx = 8
    for i, b in enumerate(items):
        color = PALETTE[i % len(PALETTE)]
        _rect(canvas, lx, field_h + 9, lx + 12, field_h + 25, color)
        _frame_rect(canvas, lx, field_h + 9, lx + 12, field_h + 25, LABEL_FG, w=1)
        _draw_text(canvas, lx + 16, field_h + 10, str(i + 1), LABEL_FG, scale=3)
        lx += 34
    # 左侧区标签放在色例右侧
    _draw_text(canvas, lx + 6, field_h + 12, "FRAME LEFT", LABEL_FG, scale=3)
    # 中区标签居中于画面中线
    mid_txt = "FRAME CENTER"
    mid_w = len(mid_txt) * 4 * 3
    _draw_text(canvas, max(4, min(W - mid_w - 4, W // 2 - mid_w // 2)),
               field_h + 12, mid_txt, LABEL_FG, scale=3)
    # 右侧区标签靠右对齐（避开朝向图例）
    right_txt = "FRAME RIGHT"
    right_w = len(right_txt) * 4 * 3
    _draw_text(canvas, max(4, W - right_w - 6), field_h + 2, right_txt, LABEL_FG, scale=3)

    # ---- v2：朝向图例（第二行，靠右排，避开左上角色色例） ----
    # 底图是人工核对基准，箭头含义必须自解释，否则看图的人不知道该期待什么。
    legend_y = field_h + 26
    lx2 = 8
    _draw_text(canvas, lx2, legend_y, "FACING", (255, 232, 150), scale=2)
    lx2 += 40
    _arrow_left(canvas, lx2, legend_y + 6, 14, (255, 232, 150), w=2)
    lx2 += 18
    _draw_text(canvas, lx2, legend_y + 2, "L", LABEL_FG, scale=2)
    lx2 += 12
    _arrow_right(canvas, lx2, legend_y + 6, 14, (255, 232, 150), w=2)
    lx2 += 18
    _draw_text(canvas, lx2, legend_y + 2, "R", LABEL_FG, scale=2)
    lx2 += 12
    _arrow_down(canvas, lx2 + 6, legend_y + 14, 12, (255, 232, 150), w=2)
    lx2 += 20
    _draw_text(canvas, lx2, legend_y + 2, "CAM", LABEL_FG, scale=2)
    lx2 += 26
    _arrow_up(canvas, lx2 + 6, legend_y + 2, 12, (255, 232, 150), w=2)
    lx2 += 20
    _draw_text(canvas, lx2, legend_y + 2, "AWY", LABEL_FG, scale=2)
    return canvas


# ---------------------------------------------------------------- 主流程

def load_rows(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = [dict(r) for r in reader]
    return [{k: (v or "").strip() for k, v in r.items()} for r in rows]


def project_of(row: dict) -> str:
    for col in ("frame_key", "ref_role_sheet", "ref_scene_plate"):
        v = (row.get(col) or "").replace("\\", "/")
        if v:
            return v.split("/")[0]
    return "PROJECT"


def main() -> int:
    ap = argparse.ArgumentParser(description="从站位契约生成站位示意底图（PNG）")
    ap.add_argument("--csv", required=True, help="shotlist.csv 路径")
    ap.add_argument("--out-dir", required=True, help="底图输出目录（建议 <项目>/work）")
    ap.add_argument("--shot", default="", help="只生成指定镜号（逗号分隔）")
    ap.add_argument("--dryrun", action="store_true", help="只打印计划，不写文件")
    args = ap.parse_args()

    csv_path = Path(args.csv)
    if not csv_path.is_file():
        print(f"[ERROR] 分镜表不存在：{csv_path}", file=sys.stderr)
        return 2

    rows = load_rows(csv_path)
    only = {s.strip() for s in args.shot.split(",") if s.strip()}
    out_root = Path(args.out_dir)

    made = 0
    skipped = 0
    for r in rows:
        sid = (r.get("shot_id") or "").strip()
        if only and sid not in only:
            continue
        raw = (r.get(BLOCKING_COLUMN) or "").strip()
        items = parse_blocking(raw)
        if not items:
            skipped += 1
            print(f"[SKIP] {sid}: 无站位契约（{BLOCKING_COLUMN} 为空或无法解析）——无从画底图")
            continue
        proj = project_of(r)
        safe = sid.replace("/", "_")
        png_path = out_root / proj / f"BLOCK-{safe}.png"
        json_path = png_path.with_suffix(".json")
        if args.dryrun:
            print(f"[DRY] {sid} -> {png_path}")
            print(f"       契约: {raw}")
            continue
        canvas = draw_baseplate(items)
        write_png(png_path, canvas)
        json_path.write_text(json.dumps({
            "shot_id": sid,
            "blocking": raw,
            "items": [{"name": b.name, "horiz": b.horiz, "depth": b.depth,
                       "facing": b.facing, "anchor": b.anchor} for b in items],
            "canvas": [W, H],
            "note": "站位示意底图：人工核对基准；模板含 LoadImage 时可作 pass1/pass2 参考图。"
                    "v2：色块上方箭头=朝向(facing)，脚下地标条=场景地标(anchor)。",
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        made += 1
        print(f"[OK] {sid} -> {png_path}")
        print(f"     契约: {raw}")

    print()
    print(f"已生成 {made} 张底图，跳过 {skipped} 镜（无站位契约）")
    if not args.dryrun:
        print("用法：出图后与首帧并排比对——色块所在列 = 该角色应在的画面侧")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
