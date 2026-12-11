# -*- coding: utf-8 -*-
"""相思苦 EP002 视频层试跑：fl2v 竖屏 12step 预览，3 代表镜。

2026-12-10 视频生产决策（用户拍板）：fl2v 竖屏试跑 + 12step 预览试 3 镜。
复用现役 render_submit 的 gui_to_api / submit_workflow / wait，只替换：
  1) timeline 单段数据（从两集 timeline 的 shots 取，startImage 已指向 swap 换脸成品）
  2) 画幅竖屏 576x1024（来吧奶爸竖屏验证档；fl2v 首帧注入宽度=输出宽度铁律）
  3) 12step 预览画质参数

用法：
  python gen_video_trial.py --dryrun            # 只构造 3 段 API 写盘，不提交
  python gen_video_trial.py --shot S001         # 单镜提交试跑
  python gen_video_trial.py --all               # 3 代表镜提交试跑

关键铁律（身后撑伞/来吧奶爸实测）：
  - fl2v 首帧像素锁要求「首帧注入尺寸 == 输出画布宽度」，所有分辨率字段必须同步（apply_resolution）。
  - 高分辨率（1344）会破坏 conditioning 锁不住身份 → 竖屏用 576x1024 保守档。
  - refAudios 已剥离（fl2v 伪能力），无台词音色；音轨由 output.audioMode=generate。
"""
import argparse
import json
import os
import sys
from pathlib import Path

PIPE = Path("D:/AIShortDrama/1_AI漫剧全流程解决方案/1_FL2V-全流程解决方案/AI漫剧全流程自动化方案")
sys.path.insert(0, str(PIPE))
import render_submit as rs

TEMPLATE = Path("D:/AIShortDrama/2_工作流/02-漫剧/02-H3漫剧流程/01-fl2v/H3-通用00-快出预览-fl2v-12step-960x544.json")
PROJ = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦")
OUT = PROJ / "13-媒体生产" / "视频试跑"

# 竖屏参数：宽=首帧注入宽度，高=输出高度；576x1024 是来吧奶爸竖屏验证档
WIDTH, HEIGHT = 576, 1024
REF_MAX = 576
FPS = 24
STEPS, CFG, SEED = 12, 1.0, 42
SAMPLER, SCHEDULER = "res_multistep", "simple"
SHIFT_VIDEO, SHIFT_AUDIO = 12.0, 3.0
TASK = "fl2v — 首尾帧生视频(First-Last Frame)"

TRIAL = ["S001", "S101", "S006"]  # 教室学生装 / 公寓五年后装 / 食堂双人异性


def apply_resolution(tl, ti, w, h, ref):
    """所有分辨率字段同步（首帧注入宽度==输出画布宽度，否则像素锁失效）。"""
    long_edge = max(w, h)
    tl["output"].update({"mode": "fixed", "width": w, "height": h, "longEdge": long_edge})
    tl["width"], tl["height"], tl["refMaxSize"] = w, h, ref
    tl.setdefault("global", {})["sourceWidth"] = w
    tl["global"]["sourceHeight"] = h
    ti["width"], ti["height"], ti["ref_max_size"] = w, h, ref


def find_shot(sid):
    for ep in ("EP001", "EP002"):
        d = json.loads((PROJ / f"13-媒体生产/timeline_{ep}_fl2v.json").read_text(encoding="utf-8"))
        for s in d["timeline_data"]["shots"]:
            if s["shot"] == f"SHOT-{sid}":
                return ep, s
    raise KeyError(f"未找到镜号 {sid}")


def video_prompt(full_prompt):
    """N12 六段式 prompt → fl2v 视频 prompt 适配（只取 detailed_description）。

    F73：六段式里的 subject_definitions(<Picture N> is the cast reference sheet...)、
    retention_analysis(fully_preserved/locked per panel) 是给静态多图参考出图的元描述，
    fl2v 导演台会把它们当画面内容渲染——实测 S006 第28帧把整张 CAST sheet 画进画面。
    身后撑伞（fl2v 验证路线）的 prompt 是纯动作描述，无 <Picture N> 元描述段。
    故视频层只保留 detailed_description（动作/镜头/台词/风格），其余五段剥离。
    这是视频层适配，不改 N12 已 PASS 的源文档。
    """
    for line in full_prompt.split("\n"):
        if line.startswith("detailed_description:"):
            desc = line.split(":", 1)[1].strip()
            import re
            # 去掉 "[Shot N] " 前缀（元信息，非画面内容）
            desc = re.sub(r"^\[Shot \d+\]\s*", "", desc)
            # F74：中文台词元指令「台词逐字为：「X」…」被当成"要显示的文字"烧入画面。
            # F80（全批烧字复盘升级）：即使转成 Spoken dialogue + verbatim 文本，
            # H3 训练分布里 dialogue→硬字幕仍是常态先验——全批 29 对白镜约 27 镜烧入
            # 字幕且大量错字。修法：完全不喂台词文本，只写"说中文"的动作描述，
            # 口型为泛化说话动作，台词内容靠后期配音对齐（本片字幕/真声均后期加）。
            desc = re.sub(
                r"台词逐字为：「[^」]*」口型与台词逐字精准对齐，吐字清晰、对白突出。",
                "The character speaks in Mandarin Chinese with natural conversational lip movement; dialogue audio is added in post.",
                desc,
            )
            desc = re.sub(
                r"台词逐字为：「[^」]*」",
                "The character speaks in Mandarin Chinese (dialogue audio added in post).",
                desc,
            )
            # 旁白（off-screen / inner voice-over）也转英文表述，避免烧字
            desc = desc.replace("台词逐字为：", "voice-over line:")
            # 禁生成式烧字尾句（身后撑伞验证）
            if "No text" not in desc and "no text" not in desc:
                desc += " No text, no watermark, no subtitles burned into the image. Subtitles are added in post."
            # 注：S101 等"手机弹窗特写"镜，源 prompt 明确要求 screen close-up（剧情需要看到屏幕），
            # 模型自由生成韩文 UI 属 H3 文字生成弱点，不应靠"锁黑屏"破坏剧情——
            # 留待后期用真实 UI 覆层替换，视频层不强行改（F75 记录，不在此硬修）。
            return desc
    # 无六段式结构（已是纯描述）→ 原样返回
    return full_prompt


def build_one(sid):
    """构造单段竖屏 fl2v API prompt。"""
    ep, shot = find_shot(sid)
    doc = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    api = rs.gui_to_api(doc)
    dk = next(k for k, v in api.items() if v["class_type"] == "MiniMaxH3Director")
    ti = api[dk]["inputs"]
    tl = json.loads(ti["timeline_data"]) if isinstance(ti["timeline_data"], str) else ti["timeline_data"]

    fc = int(round(shot["durationSec"] * FPS))
    # fl2v 合法档 17k+5（导演台会 snap）；取最近的合法值
    legal = [17 * k + 5 for k in range(1, 20)]
    snapped = min(legal, key=lambda x: abs(x - fc))

    seg = tl["segments"][0]
    prompt = video_prompt(shot["prompt"])  # F73：剥离多图元描述，只留动作段
    seg.update({
        "id": f"MOTION-{sid}", "start": 0, "length": snapped, "frameCount": snapped,
        "durationSec": round(snapped / FPS, 3), "taskType": TASK, "prompt": prompt,
    })
    start_img = shot["startImage"]  # EP002-.../swap/EP00X/Sxxx.png 或 空镜 frames/...
    fname = start_img.split("/")[-1]
    subfolder = "/".join(start_img.split("/")[:-1])
    imgref = {"index": 0, "imageFile": start_img, "fileName": fname,
              "type": "input", "subfolder": subfolder}
    seg["refs"] = [imgref]
    seg["genImage"] = dict(imgref)
    seg["refAudios"] = []   # fl2v 伪能力，剥离
    seg["refVideos"] = []
    tl["segments"] = [seg]
    tl["totalFrames"] = snapped
    tl["durationSec"] = round(snapped / FPS, 3)
    tl["global"].update({"taskType": TASK, "prompt": prompt, "refs": [imgref],
                         "genImage": dict(imgref), "refAudios": []})
    tl["output"]["continuityEnabled"] = True
    tl["output"]["audioMode"] = "generate"
    apply_resolution(tl, ti, WIDTH, HEIGHT, REF_MAX)
    ti["timeline_data"] = json.dumps(tl, ensure_ascii=False)
    ti["task_type"] = TASK
    ti["global_prompt"] = prompt
    ti["total_frames"] = snapped
    ti.update({"width": WIDTH, "height": HEIGHT, "ref_max_size": REF_MAX, "steps": STEPS,
               "cfg": CFG, "seed": SEED, "frame_rate": FPS, "sampler": SAMPLER,
               "scheduler": SCHEDULER, "shift_video": SHIFT_VIDEO, "shift_audio": SHIFT_AUDIO})
    # 硬断言：首帧注入宽度 == 输出画布宽度（防身份漂移，身后撑伞踩过）
    assert tl["width"] == ti["width"] == WIDTH, "resolution 不一致：pipeline"
    assert tl["output"]["width"] == WIDTH and tl["output"]["height"] == HEIGHT, "output 尺寸不一致"
    sk = next(k for k, v in api.items() if v["class_type"] == "SaveVideo")
    api[sk]["inputs"]["filename_prefix"] = f"相思苦/视频试跑/{sid}-{ep}-fl2v-12step-576x1024"
    return api, {"sid": sid, "ep": ep, "frames_raw": fc, "frames_snapped": snapped,
                 "startImage": start_img, "prompt_len": len(prompt)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dryrun", action="store_true")
    ap.add_argument("--shot", help="单镜试跑镜号")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    shots = [a.shot] if a.shot else (TRIAL if a.all else [])
    if not shots and not a.dryrun:
        ap.error("需 --shot Sxxx / --all / --dryrun 之一")
    built = []
    for sid in (shots or TRIAL):
        api, meta = build_one(sid)
        built.append((sid, api, meta))
        p = OUT / f"api_{sid}.json"
        p.write_text(json.dumps(api, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[构造] {sid} {meta['ep']} 帧{meta['frames_raw']}→{meta['frames_snapped']} "
              f"首帧={meta['startImage'].split('/')[-1]} 写入 {p.name}")
    if a.dryrun:
        print("[dryrun] 未提交 ComfyUI")
        return
    results = []
    for sid, api, meta in built:
        try:
            pid = rs.submit_workflow(api, client_id=f"xiangsiku-trial-{sid}")
            print(f"[提交] {sid} prompt_id={pid}，等待完成…")
            h = rs.wait(pid, limit_min=20)
            results.append({"sid": sid, "status": "done", "prompt_id": pid,
                            "frames": meta["frames_snapped"]})
            print(f"[完成] {sid}")
        except Exception as e:
            results.append({"sid": sid, "status": "error", "error": str(e)[:300]})
            print(f"[失败] {sid}: {str(e)[:200]}")
    (OUT / "trial_results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[汇总] done={sum(1 for r in results if r['status']=='done')}/{len(results)}")


if __name__ == "__main__":
    main()
