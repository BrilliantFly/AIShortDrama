#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断验证：换脸发糊的 A/B 对照（不改全批，仅 2 镜 × 2 配置）。

配置：
  B = ReActor face_restore_model=GFPGANv1.4, visibility=0.5
  C = ReActorFaceBoost(GPEN-BFR-512, Lanczos) 接到 face_boost 输入
对照 A = 现有全批输出（face_restore=none）。

用法：/d/ComfyUI-aki-v3.2/python/python.exe verify_swap_quality.py
"""
import json
import shutil
import time
import urllib.request
from pathlib import Path

SERVER = "http://127.0.0.1:8188"
COMFY = Path("D:/ComfyUI-aki-v3.2/ComfyUI")
CINPUT = COMFY / "input"
PROJ = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦")
LOG = json.loads((PROJ / "13-媒体生产/出图/swap_faces_log.json").read_text(encoding="utf-8"))


def stage(src: Path) -> str:
    dst = CINPUT / src.name
    if not dst.exists():
        shutil.copy2(src, dst)
    return src.name


def base_swap(shot_file, face_file, gender):
    return {
        "1": {"class_type": "LoadImage", "inputs": {"image": shot_file}},
        "f1": {"class_type": "LoadImage", "inputs": {"image": face_file}},
        "100": {"class_type": "ReActorFaceSwap", "inputs": {
            "enabled": True, "input_image": ["1", 0], "source_image": ["f1", 0],
            "swap_model": "inswapper_128.onnx", "facedetection": "retinaface_resnet50",
            "face_restore_model": "none", "face_restore_visibility": 1.0,
            "codeformer_weight": 0.5, "detect_gender_input": gender,
            "detect_gender_source": "no", "input_faces_index": "0",
            "source_faces_index": "0", "console_log_level": 1,
        }},
        "900": {"class_type": "SaveImage", "inputs": {"images": ["100", 0], "filename_prefix": "x"}},
    }


def post(wf):
    req = urllib.request.Request(SERVER + "/prompt",
        data=json.dumps({"prompt": wf}).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read().decode())


def wait(pid, timeout=300):
    t0 = time.time()
    while time.time() - t0 < timeout:
        h = json.loads(urllib.request.urlopen(f"{SERVER}/history/{pid}", timeout=15).read().decode())
        st = h.get(pid, {}).get("status", {})
        if st.get("completed"):
            return True
        if st.get("status_str") == "error":
            return False
        time.sleep(3)
    return False


def main():
    targets = [("S113", "none_verifyB_"), ("S005", "none_verifyB_")]
    jobs = []
    for sid, tag in targets:
        ep = LOG[sid]["ep"]
        step = LOG[sid]["steps"][0]
        face_file = step["face"]
        gender = step["gender"]
        shot = stage(PROJ / "frames" / ep / f"SHOT-{sid}.png")
        face = stage(PROJ / "13-媒体生产/资产库" / face_file)

        # 配置 B：face_restore=GFPGAN
        wfB = base_swap(shot, face, gender)
        wfB["100"]["inputs"]["face_restore_model"] = "GFPGANv1.4.pth"
        wfB["100"]["inputs"]["face_restore_visibility"] = 0.5
        wfB["900"]["inputs"]["filename_prefix"] = f"verify/{sid}_B_GFPGAN"

        # 配置 C：face_boost GPEN+Lanczos
        wfC = base_swap(shot, face, gender)
        wfC["boost"] = {"class_type": "ReActorFaceBoost", "inputs": {
            "enabled": True, "boost_model": "GPEN-BFR-512.onnx",
            "interpolation": "Lanczos", "visibility": 0.8,
            "codeformer_weight": 0.5, "restore_with_main_after": False,
        }}
        wfC["100"]["inputs"]["face_boost"] = ["boost", 0]
        wfC["900"]["inputs"]["filename_prefix"] = f"verify/{sid}_C_GPEN"

        for cfg, wf in [("B", wfB), ("C", wfC)]:
            r = post(wf)
            pid = r.get("prompt_id")
            if pid:
                jobs.append((sid, cfg, pid))
                print(f"提交 {sid}-{cfg}: {pid}")

    results = {}
    for sid, cfg, pid in jobs:
        ok = wait(pid)
        print(f"完成 {sid}-{cfg}: {ok}")
        results[f"{sid}-{cfg}"] = ok
    print(json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
