#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""换脸 / inswapper 锁脸层（ReActorFaceSwap，per-shot，C4 铁律合规）。

来源真值：shotlist_EP*.csv 的 blocking（角色名 + 机位朝向）
        + 起始帧 frames/EP00X/SHOT-SXXX.png（C10-b 已放行）
        + CAST face 源图（按角色 + EP 分版，F63 防串装）。

策略（换脸层方案 2026-12-10 创作者拍板）：
  - 空镜（0 人）：跳过，无人可换。
  - 单人镜：按该角色 face 源换 1 次。
  - 异性双人镜：两个 ReActor 串联，detect_gender_input 男/女各锁一人（各换不同脸，非同一脸重绘）。
  - 同性双人镜 / 四人镜：按创作者兜底「只锁可见主角」——只换 blocking 里台词主体/正脸清晰者，
    其余保留 Z-Image 原生脸（不进 index 锁定，避免 faces_order 漂移换错脸）。

C4 铁律：
  - face_restore_model=none（禁 GFPGAN，避免"换脸成功"假象）—— 卡默认 GFPGAN，本脚本强制 none。
  - 同一张脸不串行换两次（每个 ReActor 节点锁不同性别/不同可见者）。
  - 验证生效须 face_restore=none（已满足），侧脸效果差属已知限制。

不改 ComfyUI 任何原版卡/权重，自行构造 API prompt。face 源图/起始帧只读拷贝到 input。

用法：
  python gen_swap_faces.py --trial                 # 试跑 4 代表镜（S027/S006/S005/S003）
  python gen_swap_faces.py --only S027             # 单镜
  python gen_swap_faces.py --all                   # 全批 70 镜（需先试跑通过）
  python gen_swap_faces.py --status                # 查队列
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import time
import urllib.request
from pathlib import Path

SERVER = "http://127.0.0.1:8188"
COMFY = Path("D:/ComfyUI-aki-v3.2/ComfyUI")
CINPUT = COMFY / "input"
COUT = COMFY / "output"
PROJ = Path(__file__).resolve().parent.parent.parent  # .../5_漫剧/EP002-明明知道相思苦
ASSETS = PROJ / "13-媒体生产" / "资产库"
FRAMES = PROJ / "frames"
OUT = PROJ / "13-媒体生产" / "出图"
LOG = OUT / "swap_faces_log.json"

FACES = {
    ("EP001", "LINXIANGYANG"): "CAST-LYX-EP01.png",
    ("EP002", "LINXIANGYANG"): "CAST-LYX-EP02.png",
    ("EP001", "SUWANQING"): "CAST-SWQ-EP01.png",
    ("EP002", "SUWANQING"): "CAST-SWQ-EP02.png",
    ("EP001", "QIAOQIAO"): "CAST-QIAOQIAO.png",
    ("EP002", "QIAOQIAO"): "CAST-QIAOQIAO.png",
    ("EP001", "DAFEI"): "CAST-DAFEI.png",
    ("EP002", "DAFEI"): "CAST-DAFEI.png",
}
MALE = {"LINXIANGYANG", "DAFEI"}
ROLE_RE = re.compile(r"\b(LINXIANGYANG|SUWANQING|QIAOQIAO|DAFEI)\b")
# 台词主体（可见主角）从 detailed_description 的 "X says, in character" 提取；
# 无台词镜回退到 blocking 第一个角色。
SPEAKER_RE = re.compile(r"\b(LINXIANGYANG|SUWANQING|QIAOQIAO|DAFEI)\s+says")
TRIAL = {"S027", "S006", "S005", "S003"}


def load_shots() -> list[dict]:
    shots = []
    for ep in ("EP001", "EP002"):
        for r in csv.DictReader(open(PROJ / f"shotlist_{ep}.csv", encoding="utf-8-sig")):
            r["_ep"] = ep
            shots.append(r)
    return shots


def plan(row: dict) -> list[dict]:
    """返回换脸步骤列表：[{face, gender, index}]，空列表=跳过。"""
    roles = list(dict.fromkeys(ROLE_RE.findall(row.get("blocking", ""))))
    if not roles:
        return []
    ep = row["_ep"]
    if len(roles) == 1:
        return [{"face": FACES[(ep, roles[0])], "gender": "no", "index": "0", "role": roles[0]}]
    # 找台词主体 = 可见主角
    speaker = SPEAKER_RE.search(row.get("detailed_description", ""))
    speaker = speaker.group(1) if speaker else roles[0]
    if len(roles) == 2 and (roles[0] in MALE) != (roles[1] in MALE):
        # 异性双：按性别各锁一张脸（两 ReActor 串联，各换不同脸）
        steps = []
        for r in roles:
            steps.append({"face": FACES[(ep, r)], "gender": "male" if r in MALE else "female",
                          "index": "0", "role": r})
        return steps
    # 同性双 / 四人：只锁可见主角（台词主体），其余保留原生脸
    return [{"face": FACES[(ep, speaker)], "gender": "no", "index": "0", "role": speaker}]


def stage_file(src: Path) -> str:
    """只读拷贝进 ComfyUI input，返回文件名。

    F80 链条教训：旧版 `if not dst.exists()` 跳过拷贝——源帧更新后 input 里
    的旧同名文件永远不被覆盖，换脸/视频读到旧画面（重跑输出 md5 与旧版
    字节相同才暴露）。同名即覆盖，拷贝开销几 MB 忽略不计。
    """
    dst = CINPUT / src.name
    shutil.copy2(src, dst)
    return src.name


def build_workflow(shot_file: str, steps: list[dict], prefix: str) -> dict:
    """起始帧 -> 串联 N 个 ReActorFaceSwap -> SaveImage。

    画质修复（2026-12-10 诊断后加）：
      - face_restore_model 仍保持 none（守 C4 铁律二验证期约束，不用 GFPGAN 制造假象）；
      - 另接 ReActorFaceBoost(GPEN-BFR-512 + Lanczos) 补回 128² 放大丢失的细节。
      A/B/C 实跑验证：GPEN+Lanczos 恢复清晰度 11~34%，GFPGAN 几乎无效。
    """
    wf: dict = {"1": {"class_type": "LoadImage", "inputs": {"image": shot_file}}}
    # 单一 boost 节点，所有 ReActor 共用（face_boost 是可复用的修复配置）
    wf["boost"] = {
        "class_type": "ReActorFaceBoost",
        "inputs": {
            "enabled": True,
            "boost_model": "GPEN-BFR-512.onnx",
            "interpolation": "Lanczos",
            "visibility": 0.8,
            "codeformer_weight": 0.5,
            "restore_with_main_after": False,
        },
    }
    prev = "1"
    for i, st in enumerate(steps, start=1):
        face_file = st["_staged"]
        nid = str(100 + i)
        wf[nid] = {
            "class_type": "ReActorFaceSwap",
            "inputs": {
                "enabled": True,
                "input_image": [prev, 0],
                "source_image": [f"f{i}", 0],
                "swap_model": "inswapper_128.onnx",
                "facedetection": "retinaface_resnet50",
                "face_restore_model": "none",   # C4 铁律二：禁 GFPGAN
                "face_restore_visibility": 1.0,
                "codeformer_weight": 0.5,
                "detect_gender_input": st["gender"],
                "detect_gender_source": "no",
                "input_faces_index": st["index"],
                "source_faces_index": "0",
                "face_boost": ["boost", 0],      # 画质修复：GPEN+Lanczos
                "console_log_level": 1,
            },
        }
        wf[f"f{i}"] = {"class_type": "LoadImage", "inputs": {"image": face_file}}
        prev = nid
    wf["900"] = {"class_type": "SaveImage", "inputs": {"images": [prev, 0], "filename_prefix": prefix}}
    return wf


def post(wf: dict) -> dict:
    req = urllib.request.Request(SERVER + "/prompt",
                                 data=json.dumps({"prompt": wf}, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def history(pid: str) -> dict:
    with urllib.request.urlopen(f"{SERVER}/history/{pid}", timeout=15) as r:
        return json.loads(r.read().decode())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trial", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--force", action="store_true", help="强制重跑已完成镜（画质修复重跑用）")
    args = ap.parse_args()

    shots = load_shots()
    if args.status:
        entries = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else {}
        done = sum(1 for v in entries.values() if v.get("done"))
        print(f"日志 {len(entries)} 项，done {done}")
        for k, v in entries.items():
            if not v.get("done") and not v.get("skip"):
                print("  pending:", k, v.get("pid"))
        return 0

    if args.trial:
        sel = [r for r in shots if r["shot_id"] in TRIAL]
    elif args.only:
        sel = [r for r in shots if r["shot_id"] == args.only]
    elif args.all:
        sel = shots
    else:
        ap.error("需 --trial / --only / --all / --status")

    entries = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else {}
    pending = set()
    for r in sel:
        sid, ep = r["shot_id"], r["_ep"]
        # 已完成镜不重复烧卡（试跑4镜全批时跳过）；--force 时强制重跑
        if entries.get(sid, {}).get("done") and not args.only and not args.force:
            print(f"跳过已完成 {sid}")
            continue
        steps = plan(r)
        if not steps:
            entries[sid] = {"ep": ep, "skip": True, "done": True, "reason": "empty shot"}
            print(f"跳过空镜 {sid}")
            continue
        shot_src = FRAMES / ep / f"SHOT-{sid}.png"
        shot_file = stage_file(shot_src)
        for st in steps:
            st["_staged"] = stage_file(ASSETS / st["face"])
        prefix = f"相思苦/swap/{ep}/SHOT-{sid}"
        wf = build_workflow(shot_file, steps, prefix)
        try:
            resp = post(wf)
        except Exception as e:
            print(f"提交失败 {sid}: {type(e).__name__} {e}")
            continue
        if "prompt_id" not in resp:
            print(f"提交失败 {sid}: {resp}")
            continue
        entries[sid] = {"ep": ep, "pid": resp["prompt_id"], "steps": [
            {k: v for k, v in s.items() if k != "_staged"} for s in steps],
            "prefix": prefix, "done": False}
        pending.add(sid)
        print(f"提交 {ep} {sid} 换脸步骤={[s['role']+(':'+s['gender'] if s['gender']!='no' else '') for s in steps]}")
    LOG.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")

    t0 = time.time()
    while pending and time.time() - t0 < 900:
        for sid in list(pending):
            h = history(entries[sid]["pid"]).get(entries[sid]["pid"], {})
            st = h.get("status", {})
            if st.get("completed"):
                entries[sid]["done"] = True
                pending.discard(sid)
                print("完成", sid)
            elif st.get("status_str") == "error":
                entries[sid]["error"] = "error"
                pending.discard(sid)
                print("失败", sid)
        if pending:
            time.sleep(4)
    LOG.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"结束 {len(sel)-len(pending)}/{len(sel)}")
    return 0 if not pending else 1


if __name__ == "__main__":
    raise SystemExit(main())
