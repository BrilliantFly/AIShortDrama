#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Qwen-Image-Edit 指令擦除驱动（F134）。

用途：成图里出现提示词压不住的多余元素（教室老师人影、烧字、重复人物等）时，
用 Qwen-Image-Edit 2511 做指令编辑擦除——比再 roll 稳定，比局部 inpaint 简单。

来源：F134（S004 六轮 roll 教室老师先验压不住）——"教室黑板<->老师"是 Z-Image
最强先验对，cfg=1.0 负向无效，no-duplicate/no adult 无效；指令擦除一次成功。
注意 gui_to_api 不支持 TextEncodeQwenImageEditPlus（新节点），本脚本手工构建 API 格式。

用法（ComfyUI 自带 Python）：
  qwen_edit_erase_api.py --src <output/.../xxx.png> \
      --instruction "把图中站在黑板前的成年男人完全去掉..." \
      --prefix "第二样本/edit/S004_v10" [--seed 99001] [--w 768 --h 1344] [--host ...]
产出：output/<prefix>_00001_.png；--align <目标路径> 可选直接对齐拷贝。
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comfy_api import queue_prompt, wait_history  # noqa: E402

DEFAULT_NEG = ("deformed, blurry, text, watermark, extra person, duplicate person, "
               "changed composition, changed lighting, changed face")


def build_erase_api(src_name: str, instruction: str, prefix: str, seed: int,
                    w: int, h: int, neg: str = DEFAULT_NEG) -> dict:
    """手工构建 Qwen-Image-Edit 2511 指令编辑 API 工作流（gui_to_api 不认识该节点族）。"""
    return {
        "20": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_2.5_vl_7b_fp8_scaled.safetensors", "type": "qwen_image", "device": "default"}},
        "21": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
        "22": {"class_type": "UNETLoader", "inputs": {"unet_name": "qwen_image_edit_2511_fp8mixed.safetensors", "weight_dtype": "default"}},
        "23": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["22", 0], "shift": 3.0}},
        "10": {"class_type": "LoadImage", "inputs": {"image": src_name}},
        "30": {"class_type": "TextEncodeQwenImageEditPlus", "inputs": {
            "clip": ["20", 0], "vae": ["21", 0], "image1": ["10", 0], "prompt": instruction}},
        "31": {"class_type": "TextEncodeQwenImageEdit", "inputs": {
            "clip": ["20", 0], "vae": ["21", 0], "prompt": neg}},
        "32": {"class_type": "EmptySD3LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "33": {"class_type": "KSampler", "inputs": {"model": ["23", 0], "positive": ["30", 0], "negative": ["31", 0],
               "latent_image": ["32", 0], "seed": seed, "steps": 20, "cfg": 3.0, "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
        "34": {"class_type": "VAEDecode", "inputs": {"samples": ["33", 0], "vae": ["21", 0]}},
        "35": {"class_type": "SaveImage", "inputs": {"images": ["34", 0], "filename_prefix": prefix}},
    }


def find_latest(prefix_dir: Path, stem: str) -> Path | None:
    """SaveImage 计数器 +1 陷阱（F133）：取 mtime 最新。"""
    cands = list(prefix_dir.glob(f"{stem}_*.png"))
    return max(cands, key=lambda p: p.stat().st_mtime) if cands else None


def main() -> int:
    ap = argparse.ArgumentParser(description="Qwen-Image-Edit 指令擦除驱动（F134）")
    ap.add_argument("--src", required=True, help="待编辑图绝对路径（自动拷入 ComfyUI input）")
    ap.add_argument("--instruction", required=True, help="编辑指令（中文自然句即可）")
    ap.add_argument("--prefix", required=True, help="SaveImage prefix（如 第二样本/edit/S004_v10）")
    ap.add_argument("--seed", type=int, default=99001)
    ap.add_argument("--w", type=int, default=None, help="缺省取源图宽")
    ap.add_argument("--h", type=int, default=None, help="缺省取源图高")
    ap.add_argument("--neg", default=DEFAULT_NEG)
    ap.add_argument("--align", default=None, help="产物对齐拷贝目标路径（可选）")
    ap.add_argument("--host", default="http://127.0.0.1:8188")
    a = ap.parse_args()

    try:
        from PIL import Image
    except ImportError:
        raise SystemExit("[错误] 需要 Pillow，请用 ComfyUI 自带 python 运行")

    src = Path(a.src)
    if not src.exists():
        raise SystemExit(f"[错误] 源图不存在: {src}")
    im = Image.open(src)
    w = a.w or im.width
    h = a.h or im.height

    # 源图拷入 ComfyUI input（LoadImage 只读 input 目录）
    input_root = Path(r"D:/ComfyUI-aki-v3.2/ComfyUI/input")
    rel = f"_edit_{src.stem}{src.suffix}"
    input_root.joinpath(rel).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, input_root / rel)
    print(f"编辑源 -> input/{rel}  ({w}x{h})")

    api = build_erase_api(rel.replace("\\", "/"), a.instruction, a.prefix, a.seed, w, h, a.neg)
    pid = queue_prompt(api, host=a.host)
    print("queued:", pid)
    status, _ = wait_history(pid, host=a.host, log=lambda m: print(m))
    if status != "success":
        print(f"[失败] status={status}")
        return 1

    out_dir, stem = a.prefix.rsplit("/", 1)[0], a.prefix.rsplit("/", 1)[-1]
    out_root = Path(r"D:/ComfyUI-aki-v3.2/ComfyUI/output") / out_dir
    out = find_latest(out_root, stem)
    if not out:
        print("[失败] 未找到产物（F133：按 mtime 找 prefix_*）")
        return 1
    print("产物:", out)
    if a.align:
        Path(a.align).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(out, a.align)
        print("对齐 ->", a.align)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
