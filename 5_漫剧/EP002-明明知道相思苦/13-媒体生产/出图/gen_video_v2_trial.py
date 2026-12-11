#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V2 节奏试跑：消费导演台清单 v2 的纯 prompt（节拍词+C12-b 已处理）+ timeline v2 的起始帧/时长。

与 gen_video_c12b.py 的区别：
  - c12b 从 v1 timeline 读六段式 prompt 再现场转 C12-b（无节拍词）
  - 本脚本直接读「导演台prompt清单-v2.json」的纯 prompt（三规合一已落盘），
    只负责 fl2v API 组装 + 提交。确保试跑的 prompt 与 C12 门禁检的是同一份。

关键：导演台清单 v2 的 prompt 是纯描述（已剥六段式元描述），可直接喂 fl2v；
timeline v2 的 shots[].prompt 仍是六段式（F73 会烧 CAST sheet），本脚本不取它，
只取 timeline v2 的 durationSec 和 startImage。

输出独立前缀 <sid>-EP002-V2PACE-12step-576x1024，不覆盖 v1/C12B 任何样片。

用法：
  python gen_video_v2_trial.py --dryrun --only S106,S120
  python gen_video_v2_trial.py --only S106,S120
"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_video_trial as gvt
import render_submit as rs

PROJ = gvt.PROJ
OUT = gvt.OUT
VIDEO_OUT = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
PROMPT_V2 = OUT / "C12契约-v2" / "导演台prompt清单-v2.json"
TIMELINE_V2 = PROJ / "13-媒体生产" / "timeline_EP002_fl2v_v2.json"
PROGRESS = OUT / "V2节奏试跑进度.json"

# gen_video_trial 的常量（fl2v 首帧像素锁 + 12step 竖屏预览档）
WIDTH, HEIGHT, REF_MAX = gvt.WIDTH, gvt.HEIGHT, gvt.REF_MAX
FPS, STEPS, CFG, SEED = gvt.FPS, gvt.STEPS, gvt.CFG, gvt.SEED
SAMPLER, SCHEDULER = gvt.SAMPLER, gvt.SCHEDULER
SHIFT_VIDEO, SHIFT_AUDIO = gvt.SHIFT_VIDEO, gvt.SHIFT_AUDIO
TASK = gvt.TASK
TEMPLATE = gvt.TEMPLATE


def load_v2():
    items = json.loads(PROMPT_V2.read_text(encoding="utf-8"))
    prompt_by_sid = {x["shot"]: x for x in items}
    tl = json.loads(TIMELINE_V2.read_text(encoding="utf-8"))
    shot_by_sid = {s["shot"].replace("SHOT-", ""): s for s in tl["timeline_data"]["shots"]}
    return prompt_by_sid, shot_by_sid


def prefix(sid):
    return f"{sid}-EP002-V2PACE-12step-576x1024"


def output_exists(sid):
    if not VIDEO_OUT.exists():
        return False
    return any(f.name.startswith(prefix(sid)) and f.suffix.lower() == ".mp4"
               for f in VIDEO_OUT.iterdir())


def build_one(sid, prompt_by_sid, shot_by_sid):
    """组装单镜 fl2v API：prompt 来自导演台清单 v2，起始帧/时长来自 timeline v2。"""
    if sid not in prompt_by_sid or sid not in shot_by_sid:
        raise KeyError(f"{sid} 不在 v2 清单/timeline 中")
    p = prompt_by_sid[sid]
    shot = shot_by_sid[sid]
    prompt = p["prompt"]  # 纯 prompt，三规合一已落盘，不再二次转换

    doc = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    api = rs.gui_to_api(doc)
    dk = next(k for k, v in api.items() if v["class_type"] == "MiniMaxH3Director")
    ti = api[dk]["inputs"]
    tl = json.loads(ti["timeline_data"]) if isinstance(ti["timeline_data"], str) else ti["timeline_data"]

    # 时长用 v2（分镜 v2 已验收的权威）；导演台清单 dur 与 timeline 一致
    fc = int(round(float(shot["durationSec"]) * FPS))
    legal = [17 * k + 5 for k in range(1, 20)]
    snapped = min(legal, key=lambda x: abs(x - fc))

    seg = tl["segments"][0]
    seg.update({
        "id": p["id"], "start": 0, "length": snapped, "frameCount": snapped,
        "durationSec": round(snapped / FPS, 3), "taskType": TASK, "prompt": prompt,
    })
    start_img = shot["startImage"]
    fname = start_img.split("/")[-1]
    subfolder = "/".join(start_img.split("/")[:-1])
    imgref = {"index": 0, "imageFile": start_img, "fileName": fname,
              "type": "input", "subfolder": subfolder}
    seg["refs"] = [imgref]
    seg["genImage"] = dict(imgref)
    seg["refAudios"] = []
    seg["refVideos"] = []
    tl["segments"] = [seg]
    tl["totalFrames"] = snapped
    tl["durationSec"] = round(snapped / FPS, 3)
    tl["global"].update({"taskType": TASK, "prompt": prompt, "refs": [imgref],
                         "genImage": dict(imgref), "refAudios": []})
    tl["output"]["continuityEnabled"] = True
    tl["output"]["audioMode"] = "generate"
    gvt.apply_resolution(tl, ti, WIDTH, HEIGHT, REF_MAX)
    ti["timeline_data"] = json.dumps(tl, ensure_ascii=False)
    ti["task_type"] = TASK
    ti["global_prompt"] = prompt
    ti["total_frames"] = snapped
    ti.update({"width": WIDTH, "height": HEIGHT, "ref_max_size": REF_MAX, "steps": STEPS,
               "cfg": CFG, "seed": SEED, "frame_rate": FPS, "sampler": SAMPLER,
               "scheduler": SCHEDULER, "shift_video": SHIFT_VIDEO, "shift_audio": SHIFT_AUDIO})
    assert tl["width"] == ti["width"] == WIDTH, "resolution 不一致"
    assert tl["output"]["width"] == WIDTH and tl["output"]["height"] == HEIGHT, "output 尺寸不一致"
    sk = next(k for k, v in api.items() if v["class_type"] == "SaveVideo")
    api[sk]["inputs"]["filename_prefix"] = f"相思苦/视频试跑/{prefix(sid)}"
    return api, {"sid": sid, "kind": p["kind"], "dur": p["dur"],
                 "frames_raw": fc, "frames_snapped": snapped,
                 "startImage": start_img, "prompt_len": len(prompt)}


def load_progress():
    if PROGRESS.exists():
        try:
            return json.loads(PROGRESS.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"route": "V2PACE", "started_at": time.strftime("%Y-%m-%d %H:%M:%S"), "shots": {}}


def save_progress(p):
    p["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    PROGRESS.write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="V2 节奏试跑：导演台 v2 纯 prompt + fl2v")
    ap.add_argument("--dryrun", action="store_true")
    ap.add_argument("--only", help="逗号分隔镜号")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    sids = [x.strip() for x in a.only.split(",") if x.strip()] if a.only else []
    if not sids and not a.dryrun:
        ap.error("需 --only 或 --dryrun")
    OUT.mkdir(parents=True, exist_ok=True)
    prompt_by_sid, shot_by_sid = load_v2()

    if a.dryrun:
        for sid in sids:
            api, meta = build_one(sid, prompt_by_sid, shot_by_sid)
            dk = next(k for k, v in api.items() if v["class_type"] == "MiniMaxH3Director")
            prompt = json.loads(api[dk]["inputs"]["timeline_data"])["segments"][0]["prompt"]
            anchors = {
                "beat": "A beat of silence" in prompt or "A beat of stillness" in prompt,
                "spoken_mandarin": "speaks, in mandarin" in prompt.lower() or "voice-over is delivered in mandarin" in prompt.lower(),
                "no_onscreen": "no on-screen text" in prompt.lower(),
                "no_hexa": "subject_definitions" not in prompt and "<Picture" not in prompt,
                "no_zh_meta": "台词逐字为" not in prompt,
            }
            print(f"[dryrun] {sid} [{meta['kind']}] {meta['dur']}s 帧{meta['frames_raw']}→{meta['frames_snapped']} 锚={anchors}")
            print(f"         前缀={prefix(sid)} 首帧={meta['startImage'].split('/')[-1]}")
        print(f"[dryrun] {len(sids)} 镜，未提交", flush=True)
        return

    prog = load_progress()
    done = fail = skip = 0
    for i, sid in enumerate(sids, 1):
        st = prog["shots"].get(sid, {})
        if not a.force and (st.get("status") == "done" or output_exists(sid)):
            skip += 1
            print(f"[{i}/{len(sids)}] {sid} 跳过（已有产物/已done）", flush=True)
            continue
        try:
            api, meta = build_one(sid, prompt_by_sid, shot_by_sid)
            (OUT / f"api_V2PACE_{sid}.json").write_text(
                json.dumps(api, ensure_ascii=False, indent=2), encoding="utf-8")
            pid = rs.submit_workflow(api, client_id=f"xiangsiku-v2pace-{sid}")
            print(f"[{i}/{len(sids)}] {sid} 提交 pid={pid} 等待…", flush=True)
            rs.wait(pid, limit_min=15)
            ok = output_exists(sid)
            prog["shots"][sid] = {"status": "done", "prompt_id": pid, "kind": meta["kind"],
                                  "dur": meta["dur"], "frames": meta["frames_snapped"],
                                  "output_exists": ok}
            done += 1
            print(f"[{i}/{len(sids)}] {sid} ✅ 完成 产物存在={ok}", flush=True)
        except Exception as e:
            fail += 1
            prog["shots"][sid] = {"status": "error", "error": str(e)[:400]}
            print(f"[{i}/{len(sids)}] {sid} ❌ 失败: {str(e)[:200]}", flush=True)
        save_progress(prog)
    print(f"\n[汇总] 完成={done} 失败={fail} 跳过={skip} / 目标{len(sids)}", flush=True)


if __name__ == "__main__":
    main()
