# -*- coding: utf-8 -*-
"""ReActor 换脸驱动（固化自 晚风经过跑道 swap_faces / EP002 gen_swap_faces）。

性别过滤双 pass：双人镜先 female 过滤换女、再 male 过滤换男（链式，前一 pass
输出拷回 input 作为后一 pass 输入）；单人镜一 pass 不过滤。

换脸计划不再写死在脚本里——传 --plan JSON（每项目一份计划文件，不改脚本）：
  {
    "S001": [],                                        # 空镜无脸，跳过
    "S002": [["ref/FEMALE.jpg", "no", "F"]],           # [参考图, 输入性别过滤, tag]
    "S003": [["ref/FEMALE.jpg", "female", "F"],
             ["ref/MALE.jpg",  "male",   "M"]]         # 双人镜两 pass 链式
  }
路径相对 --input-root（如 input/<项目名>/）。

用法：
  python swap_faces_driver.py --plan <换脸计划.json> --input-root <ComfyUI/input/<项目>> \
      --out-prefix <项目名>/faces [--only S003 S009] [--dry-run] [--host ...]

产物：output/<out-prefix>/<SHOT>_<tag>_*.png，并拷回 input/<项目>/faces/ 链式续用。
"""
import argparse
import json
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from comfy_api import DEFAULT_HOST, DEFAULT_ROOT, find_output, queue_prompt, wait_history

SWAP_MODEL = "inswapper_128.onnx"
DETECT = "retinaface_resnet50"
RESTORE = "GFPGANv1.4.pth"


def api_swap(target, ref, gender, out_prefix, idx="0"):
    return {
        "1": {"class_type": "LoadImage", "inputs": {"image": target}},
        "2": {"class_type": "LoadImage", "inputs": {"image": ref}},
        "3": {"class_type": "ReActorFaceSwap", "inputs": {
            "enabled": True,
            "input_image": ["1", 0],
            "source_image": ["2", 0],
            "swap_model": SWAP_MODEL,
            "facedetection": DETECT,
            "face_restore_model": RESTORE,
            "face_restore_visibility": 0.4,
            "codeformer_weight": 0.25,
            "detect_gender_input": gender,
            "detect_gender_source": "no",
            "input_faces_index": idx,
            "source_faces_index": "0",
            "console_log_level": 1}},
        "5": {"class_type": "SaveImage", "inputs": {"images": ["3", 0], "filename_prefix": out_prefix}},
    }


def run_shot(sid, passes, input_root, out_prefix, host, root, dry=False):
    """链式跑一个镜的所有 pass。passes: [(ref_rel, gender, tag)] 或 [(ref_rel, gender, tag, idx)]。

    idx = ReActor input_faces_index（多人镜指定换第几张脸，缺省 "0"；
    性别过滤已能区分时用 "0" 即可，同性多人镜才需要显式 index）。
    """
    cur = f"{input_root}/{sid}.png"
    for pas in passes:
        ref_rel, gender, tag = pas[0], pas[1], pas[2]
        idx = str(pas[3]) if len(pas) > 3 else "0"
        prefix = f"{out_prefix}/{sid}_{tag}"
        if dry:
            print(f"  [DRY] {sid}/{tag}: {ref_rel} gender={gender} idx={idx}")
            continue
        api = api_swap(cur, ref_rel, gender, prefix, idx=idx)
        pid = queue_prompt(api, host=host, client_id="autoskills-swap")
        st, hist = wait_history(pid, host=host, poll=3)
        if st != "success":
            print(f"  [FAIL] {sid}/{tag}: {st}")
            return False
        # 取输出拷回 input，供下一 pass 链式输入
        for _k, v in (hist.get("outputs") or {}).items():
            for im in v.get("images", []):
                src = pathlib.Path(root) / "output" / im.get("subfolder", "") / im["filename"]
                rel = f"{out_prefix}/{im['filename']}"
                dst = pathlib.Path(root) / "input" / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(src, dst)
                cur = rel
        print(f"  [OK] {sid}/{tag} -> {cur}")
    return True


def main():
    ap = argparse.ArgumentParser(description="ReActor 换脸驱动（计划 JSON 驱动，性别过滤双 pass）")
    ap.add_argument("--plan", required=True, help="换脸计划 JSON：SHOT -> [[ref, gender, tag], ...]")
    ap.add_argument("--input-root", required=True, help="input 下项目目录名（如 项目名），源图 <input-root>/<SHOT>.png")
    ap.add_argument("--out-prefix", required=True, help="SaveImage prefix 基名（如 项目名/faces）")
    ap.add_argument("--only", nargs="*", help="只跑指定镜（缺省全跑）")
    ap.add_argument("--host", default=DEFAULT_HOST)
    ap.add_argument("--root", default=str(DEFAULT_ROOT))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    plan = json.loads(pathlib.Path(args.plan).read_text(encoding="utf-8"))
    shots = args.only or list(plan.keys())
    fail = []
    for sid in shots:
        passes = plan.get(sid)
        if passes is None:
            print(f"[SKIP] {sid}: 计划里没有")
            continue
        if not passes:
            print(f"[SKIP] {sid}: 空镜无脸")
            continue
        print(f"[SHOT] {sid} ({len(passes)} pass)")
        if not run_shot(sid, passes, args.input_root, args.out_prefix, args.host, args.root, args.dry_run):
            fail.append(sid)
    if fail:
        print("[FAILED]", " ".join(fail))
        return 1
    print("[DONE]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
