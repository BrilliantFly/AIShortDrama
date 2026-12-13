# -*- coding: utf-8 -*-
"""S009 A/B 实测（F138）：同 seed 同提示词，纯提示词 vs Pose 控制对照。

A 组 = 现有产物 SHOT-EP001-009_00005_（seed 43509，纯提示词）。
B 组 = 同 prompt 同 seed + ZImageFunControlnet(pose, strength 可调)。

用法：
  python test_s009_pose_ab.py --project-root "<验证样本项目根，含 小说/ 与 分镜/>" --strength 0.7
例如：
  python test_s009_pose_ab.py --project-root "<第二样本项目根绝对路径>" --strength 0.7
产物落 ComfyUI output/第二样本/ab_test/，便于并排对比。
路径纪律：`--project-root` 必传（F10.8 禁硬编码盘符）；SK 由 __file__ 反推。
"""
import argparse
import csv
import json
import pathlib
import sys

SK = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SK))

from comfy_api import ZIMAGE_DEFAULTS, submit_and_track, DEFAULT_HOST  # noqa
from gen_start_frames_api import Anchors, build_prompt  # noqa


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project-root", required=True, help="验证样本项目根（含 小说/shotlist.csv 与 分镜/出图/start_frames_plan.json）")
    ap.add_argument("--strength", type=float, default=0.7)
    ap.add_argument("--seed", type=int, default=43509)
    ap.add_argument("--host", default=DEFAULT_HOST)
    ap.add_argument("--append", default="")
    args = ap.parse_args()

    proj = pathlib.Path(args.project_root)
    plan = json.loads((proj / "分镜/出图/start_frames_plan.json").read_text(encoding="utf-8"))
    anchors = Anchors(plan)
    rows = list(csv.DictReader(open(proj / "小说/shotlist.csv", encoding="utf-8-sig")))
    row = next(r for r in rows if r["shot_id"] == "S009")
    prompt, n_people = build_prompt(anchors, row)
    if args.append:
        prompt = prompt + " " + args.append
    print("S009 prompt 人数锁 =", n_people, "| 长度 =", len(prompt))

    d = ZIMAGE_DEFAULTS
    pose_name = "第二样本_原创同人/pose/S009_pose.png"
    prefix = "第二样本/ab_test/S009_pose"
    wf = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": d["unet"], "weight_dtype": "default"}},
        "2": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": d["shift"]}},
        "3": {"class_type": "CLIPLoader", "inputs": {"clip_name": d["clip"], "type": "lumina2", "device": "default"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": d["vae"]}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": prompt}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": ""}},
        "7": {"class_type": "EmptySD3LatentImage", "inputs": {"width": 768, "height": 1344, "batch_size": 1}},
        "11": {"class_type": "ModelPatchLoader", "inputs": {"name": "Z-Image-Turbo-Fun-Controlnet-Union-2.1-2602-8steps.safetensors"}},
        "12": {"class_type": "LoadImage", "inputs": {"image": pose_name}},
        "13": {"class_type": "ZImageFunControlnet", "inputs": {"model": ["2", 0], "model_patch": ["11", 0],
                                                               "vae": ["4", 0], "strength": args.strength,
                                                               "image": ["12", 0]}},
        "8": {"class_type": "KSampler", "inputs": {"model": ["13", 0], "seed": args.seed, "steps": d["steps"],
                                                   "cfg": d["cfg"], "sampler_name": d["sampler"],
                                                   "scheduler": d["scheduler"], "denoise": 1.0,
                                                   "positive": ["5", 0], "negative": ["6", 0], "latent_image": ["7", 0]}},
        "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["4", 0]}},
        "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": prefix}},
    }
    jobs = {f"S009_pose_s{args.strength}": {"wf": wf, "seed": args.seed, "people": n_people, "prefix": prefix}}
    res = submit_and_track(jobs, host=args.host, log_path=None)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
