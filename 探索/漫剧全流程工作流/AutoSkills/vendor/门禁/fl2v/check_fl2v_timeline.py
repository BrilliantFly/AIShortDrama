#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fl2v 装配产物导入契约门禁（2026-11-30 P0-4）。

装配后的工作流 JSON 在拖进 ComfyUI 之前必须通过本门禁。结构错
（timelineMode / taskType / 首帧路径 / 帧网格 / 尺寸）无法靠 prompt 或
后期兜底：导演台会直接报错、取不到首帧，或悄悄回落到 t2v。

依据：上游 ComfyUI_MiniMaxH3_Director 源码实证
  · director/fl2v_timeline.py  build_fl2v_director_plan()  段 prompt/取帧
  · director/gen_timeline.py   _fl2v_image_raw()            startImage→genImage→refs
  · director/plan.py           load_reference_tensor()      只拼 imageFile，不认 subfolder
  · lib/image_prep.py          assert_minimax_canvas()      宽高须为 32 的倍数

检查项：
  1. 定位 MiniMaxH3Director 节点并解析 timeline_data，timelineMode == 'fl2v'
  2. global / 每段 taskType 均以 'fl2v' 开头（否则段级回落 t2v/未知任务）
  3. 分辨率一致且为 32 的倍数（td.width/height、output、global.source*）
  4. 每段 length == frameCount、≤144、符合 17n / 5+17n 网格
  5. genImage.imageFile 非空、相对 input 的正斜杠路径、无盘符/越界
  6. refs ≤1 且与 genImage 同源；refAudios / refVideos 恒空
  7. 段 prompt 非空、段尾有 Audio: 行；reference 段有逐字台词（P0-2 联动）
  8. 首帧图片真实存在（给了 --input-root 或设了 COMFYUI_ROOT 时）

用法：
  python check_fl2v_timeline.py out/assembled.json
  python check_fl2v_timeline.py out/assembled.json --input-root "$COMFYUI_ROOT/input"
  python check_fl2v_timeline.py out/assembled.json --strict-assets
  python check_fl2v_timeline.py out/assembled.json --allow          # 只统计不阻断

退出码：0 = PASS（可含提醒）；1 = FAIL。
"""
from __future__ import annotations
import argparse
import json
import os
import re
import sys
from pathlib import Path

FL2V_PREFIX = "fl2v"
MAX_FRAMES = 144
AUDIO_TAG_RE = re.compile(r"(?m)^Audio:\s*(reference|none|fully_copy)\s*$")


def iter_timelines(doc: dict):
    """产出 (node_id, widget_index, timeline_dict)；兼容 widget 索引漂移。"""
    for node in doc.get("nodes", []):
        if node.get("type") != "MiniMaxH3Director":
            continue
        for i, v in enumerate(node.get("widgets_values", [])):
            if not (isinstance(v, str) and v.strip().startswith("{")):
                continue
            try:
                td = json.loads(v)
            except Exception:
                continue
            if isinstance(td, dict) and isinstance(td.get("segments"), list):
                yield node.get("id"), i, td
                break


def path_problem(p: str) -> str | None:
    """返回路径契约问题；None 表示合法（相对 input 的正斜杠路径）。"""
    if not p or not isinstance(p, str):
        return "为空"
    if re.match(r"^[A-Za-z]:", p):
        return "带盘符"
    if "\\" in p:
        return "含反斜杠"
    if p.startswith("/"):
        return "绝对路径"
    if ".." in Path(p).parts:
        return "含 .. 越界"
    return None


def frame_grid_ok(n: int) -> bool:
    return n % 17 == 0 or (n - 5) % 17 == 0


def check_td(td: dict, input_root: Path | None, strict_assets: bool,
             errors: list[str], warns: list[str], label: str) -> None:
    g = td.get("global") or {}
    out = td.get("output") or {}

    if td.get("timelineMode") != FL2V_PREFIX:
        errors.append(f"{label} timelineMode={td.get('timelineMode')!r}，应为 'fl2v'")
    gt = str(g.get("taskType") or "")
    if not gt.startswith(FL2V_PREFIX):
        errors.append(f"{label} global.taskType={gt!r} 不以 'fl2v' 开头")

    # 分辨率：td / output / global.source* 三处一致且为 32 倍数
    dims = []
    for name, w, h in (("td", td.get("width"), td.get("height")),
                       ("output", out.get("width"), out.get("height")),
                       ("global.source", g.get("sourceWidth"), g.get("sourceHeight"))):
        if w is None or h is None:
            continue
        dims.append((name, int(w), int(h)))
        if int(w) % 32 or int(h) % 32:
            errors.append(f"{label} {name} 分辨率 {w}×{h} 不是 32 的倍数"
                          "（assert_minimax_canvas 约束）")
    if dims and any((w, h) != dims[0][1:] for _, w, h in dims[1:]):
        errors.append(f"{label} 分辨率三处不一致："
                      + ", ".join(f"{n}={w}×{h}" for n, w, h in dims))

    fps = td.get("frameRate")
    if not fps or float(fps) <= 0:
        errors.append(f"{label} frameRate={fps!r} 非法")

    segs = td["segments"]
    if not segs:
        errors.append(f"{label} segments 为空")
        return
    total = 0
    for idx, s in enumerate(segs):
        sid = str(s.get("id") or f"seg#{idx + 1}")
        n = s.get("length")
        fc = s.get("frameCount")
        try:
            n = int(n)
        except (TypeError, ValueError):
            errors.append(f"{label}/{sid} length={n!r} 不是整数")
            continue
        total += n
        if fc is not None and int(fc) != n:
            errors.append(f"{label}/{sid} frameCount={fc} 与 length={n} 不一致")
        if n <= 0 or n > MAX_FRAMES:
            errors.append(f"{label}/{sid} 帧长 {n} 超出 (0, {MAX_FRAMES}]")
        elif not frame_grid_ok(n):
            errors.append(f"{label}/{sid} 帧长 {n} 不在 17n / 5+17n 网格上")

        st = str(s.get("taskType") or "")
        if not st.startswith(FL2V_PREFIX):
            errors.append(f"{label}/{sid} taskType={st!r} 不以 'fl2v' 开头（会回落 t2v）")

        gi = s.get("genImage") or {}
        img = str(gi.get("imageFile") or "")
        prob = path_problem(img)
        if prob:
            errors.append(f"{label}/{sid} genImage.imageFile {prob}：{img!r}"
                          "（fl2v 只拼 imageFile，不认 subfolder）")
        elif input_root is not None:
            p = input_root / img
            if not p.is_file():
                msg = (f"{label}/{sid} 首帧图片不存在：{p}"
                       "（导演台会报 Generation segment image could not be loaded）")
                (errors if strict_assets else warns).append(msg)

        refs = s.get("refs") or []
        if len(refs) > 1:
            errors.append(f"{label}/{sid} refs 有 {len(refs)} 个，fl2v 只允许 index0 首帧单槽")
        elif refs:
            ri = str((refs[0] or {}).get("imageFile") or "")
            if ri and ri != img:
                errors.append(f"{label}/{sid} refs[0].imageFile={ri!r} 与 genImage={img!r} 不同源")
        if s.get("refAudios"):
            errors.append(f"{label}/{sid} refAudios 非空（fl2v 不读参考音频，须清空）")
        if s.get("refVideos"):
            errors.append(f"{label}/{sid} refVideos 非空（fl2v 不读参考视频，须清空）")

        prompt = str(s.get("prompt") or "")
        if not prompt.strip():
            errors.append(f"{label}/{sid} prompt 为空")
        elif "integrated_multimodal_description:" in prompt:
            # --official-prompt 模式：官方 base-en.txt 三段式，无 Audio: 标签
            if not re.match(r"^(For the target video|How the reference pictures align)", prompt):
                errors.append(f"{label}/{sid} 官方 prompt 首行缺关键帧对齐句（I2VA/FL2VA）")
            for field in ("integrated_multimodal_description:", "overall_soundscape:",
                          "non_diegetic_music:"):
                if field not in prompt:
                    errors.append(f"{label}/{sid} 官方 prompt 缺字段 {field!r}")
        elif not AUDIO_TAG_RE.search(prompt):
            errors.append(f"{label}/{sid} prompt 段尾缺 Audio: reference/none/fully_copy 标记")
        elif "Audio: reference" in prompt:
            quoted = "".join(re.findall(r"「(.+?)」", prompt))
            if "On-screen dialogue:" not in prompt or not quoted:
                errors.append(f"{label}/{sid} Audio:reference 但无逐字台词/On-screen dialogue"
                              "（fl2v 不读 refAudios，无台词则口型无驱动）")

    if td.get("totalFrames") is not None and int(td["totalFrames"]) != total:
        errors.append(f"{label} totalFrames={td['totalFrames']} 与段长合计 {total} 不一致")


def check_shots(td: dict, input_root: Path | None, strict_assets: bool,
                errors: list[str], warns: list[str], label: str) -> None:
    """可选 shots[] schema：上游首选，startImage/endImage 双锚在此真正生效。

    legacy segments[] 不读 endImage；若 CSV 给了 end_frame_key 但未开
    --use-shots-schema，需提示用户尾帧锚不会生效。
    """
    shots = td.get("shots")
    if not shots:
        return
    print(f"[NOTE] {label} 含 shots[]（上游首选 schema，帧数已 snap 到 17k+5；"
          "请确认字幕/拼接参数已重算）")
    for i, s in enumerate(shots):
        sid = f"shot#{i + 1}"
        for key in ("startImage", "endImage"):
            ref = s.get(key)
            if not ref:
                continue
            img = str(ref.get("imageFile") or "")
            prob = path_problem(img)
            if prob:
                errors.append(f"{label}/{sid} {key}.imageFile {prob}：{img!r}")
            elif input_root is not None:
                p = input_root / img
                if not p.is_file():
                    msg = f"{label}/{sid} {key} 图片不存在：{p}"
                    (errors if strict_assets else warns).append(msg)
        if not str(s.get("prompt") or "").strip():
            errors.append(f"{label}/{sid} prompt 为空")


def main() -> int:
    ap = argparse.ArgumentParser(description="fl2v 装配产物导入契约门禁")
    ap.add_argument("workflow", help="装配后的工作流 JSON（含 MiniMaxH3Director 节点）")
    ap.add_argument("--input-root", help="ComfyUI input 根；不传则从 COMFYUI_ROOT 推导")
    ap.add_argument("--strict-assets", action="store_true", help="首帧图片缺失升为 ERROR")
    ap.add_argument("--allow", "--allow-content", dest="allow", action="store_true",
                    help="只统计不阻断")
    args = ap.parse_args()

    p = Path(args.workflow)
    if not p.is_file():
        print("FAIL: 文件不存在:", p)
        return 1
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"FAIL: JSON 解析失败：{type(e).__name__}: {e}")
        return 1

    input_root = None
    if args.input_root:
        input_root = Path(args.input_root)
    elif os.environ.get("COMFYUI_ROOT"):
        input_root = Path(os.environ["COMFYUI_ROOT"]) / "input"
    if input_root is not None and not input_root.is_dir():
        print(f"[WARN] input 根不存在，跳过图片存在性检查：{input_root}")
        input_root = None

    errors: list[str] = []
    warns: list[str] = []
    timelines = list(iter_timelines(doc))
    if not timelines:
        errors.append("未找到含 segments 的 MiniMaxH3Director / timeline_data")
    for node_id, wi, td in timelines:
        print(f"[节点 {node_id}] widget[{wi}] timelineMode={td.get('timelineMode')!r} "
              f"segments={len(td.get('segments', []))}")
        check_td(td, input_root, args.strict_assets, errors, warns, f"节点{node_id}")
        check_shots(td, input_root, args.strict_assets, errors, warns, f"节点{node_id}")

    print()
    if errors:
        print(f"=== FAIL {len(errors)} 项 ===")
        for e in errors:
            print("  -", e)
    if warns:
        print(f"=== 提醒 {len(warns)} 项 ===")
        for w in warns:
            print("  -", w)
    if not errors and not warns:
        print("=== PASS：fl2v 导入结构（模式/任务/首帧/帧网格/尺寸/槽位/台词）全部合格 ===")

    if errors and args.allow:
        print("\n（--allow：仅统计，不阻断）")
        return 0
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
