#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C10-b 逐镜站位粗图/起始帧出图（Z-Image Turbo 9:16 竖屏，纯文生图）。

来源真值：shotlist_EP*.csv 的 detailed_description（景别/构图/动作/风格，已含 9:16）
        + blocking（站位：角色名/左右/前后/朝向/机位）
        + visual 视觉设定身份锚（服装/发型/标志物，按角色名硬编码在 IDENTITY）
        + ref_scene_plate（场景语义，英文锚）。

规则（AutoSkills 05-视觉资产 C10-b + 00-路由四批看板）：
  - 起始帧层是第三批（角色板→场景道具板→起始帧→锁脸），批间人工看板；
  - turbo 快模型（8 step ≤10）：粗图 = 正式候选同批，出批→粗审→通过者转正，禁止出两次；
  - 站位粗图只审站位/景别/构图/结构元素/服装，不审脸（后续 inswapper 兜底）；
  - 人数锁正写（画面中只有 N 人），fl2v 首帧像素锁要求人数精确。

复用 gen_assets.py 已验证的 z_image API 骨架（UNET int8 + qwen_3_4b lumina2 + shift3 + 8step）。
不改动 ComfyUI 任何原版卡/权重，本脚本自行构造 API prompt。输出 768x1344（9:16 近似）。

用法：
  python gen_start_frames.py --list                    # 列出 70 镜清单
  python gen_start_frames.py --only S001               # 试跑一镜
  python gen_start_frames.py --ep EP001                # 跑一集 35 镜
  python gen_start_frames.py --all                     # 跑全部 70 镜
  python gen_start_frames.py --status                  # 查队列状态
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import time
import urllib.request
from pathlib import Path

SERVER = "http://127.0.0.1:8188"
PROJ = Path(__file__).resolve().parent.parent.parent  # .../5_漫剧/EP002-明明知道相思苦
OUT = PROJ / "13-媒体生产" / "出图"
LOG = OUT / "start_frames_log.json"
W = 768
H = 1344  # 9:16 竖屏

# 负向词：真人剧 + 防裁脚/多人/文字（沿用资产板卡成熟结构）
NEG = ("anime, cartoon, illustration, 2d, 3d render, cgi, digital painting, sketch, "
       "concept art, stylized, doll-like, plastic skin, deformed, bad anatomy, bad proportions, "
       "extra limbs, extra fingers, blurry, low quality, watermark, signature, text, subtitles, "
       "logo, cropped feet, cut off feet, feet out of frame, no shoes, duplicate, cloned person, "
       "third person, overexposed, cluttered")

# 身份锚（来自 视觉设定.md，按 blocking 角色名 + EP 版本拼）。服装是 C 侧权威，逐字进提示词。
# EP01=2016 毕业季学生装；EP02=2021 五年后（F60：首版不分 EP 导致 EP002 全穿学生装，冬夜重逢镜串装）。
IDENTITY = {
    "EP001": {
        "LINXIANGYANG": ("young Chinese man, 22 years old, short black hair, high brow ridge, lean upright build, 85mm natural skin",
                         "light blue plaid shirt, dark grey casual trousers, white sneakers, dark blue woven bracelet on LEFT wrist"),
        "SUWANQING": ("young Chinese woman, 22 years old, long straight black hair, almond eyes, 85mm natural skin",
                      "white cotton dress, beige knit cardigan, canvas shoes, ivory canvas bag with strap looped twice"),
        "QIAOQIAO": ("young Chinese woman, 22 years old, high ponytail, lively eyes, 85mm natural skin",
                     "light yellow sweatshirt"),
        "DAFEI": ("young Chinese man, 23 years old, round face, buzz cut, 85mm natural skin",
                  "floral shirt, rolled-up trousers"),
    },
    "EP002": {
        "LINXIANGYANG": ("young Chinese man, 27 years old, short black hair with neater sideburns, high brow ridge, lean upright build, 85mm natural skin",
                         "dark navy work jacket over a black T-shirt, faded cuffs, dark work boots, dark blue woven bracelet on LEFT wrist"),
        "SUWANQING": ("young Chinese woman, 27 years old, shoulder-length slightly wavy black hair, almond eyes, 85mm natural skin",
                      "camel wool overcoat, high-neck sweater, tall boots, dark red scarf"),
        "QIAOQIAO": ("young Chinese woman, 27 years old, bob haircut, lively eyes, 85mm natural skin",
                     "bright colored blouse"),
        "DAFEI": ("young Chinese man, 28 years old, round face, buzz cut, 85mm natural skin",
                  "open suit jacket"),
    },
}

# 场景锚（场景板文件名 -> 英文空间锚，来自 图片提示词.md / 场景板定义）
SCENE_ANCHOR = {
    "IMG-EP1-CLASSROOM-PLATE": "2016 Chinese high school classroom, rows of wooden desks, blackboard on the frame right, ceiling fan overhead, hot afternoon light shafts, dust motes",
    "IMG-EP1-CANTEEN-PLATE": "2016 school canteen, long shared tables, lunch crowd, warm daylight",
    "IMG-EP1-WALKDESK-PLATE": "school corridor by the teachers desk, late afternoon",
    "IMG-EP1-RAINPATH-PLATE": "school path in rain, wet pavement, overcast soft light",
    "IMG-EP1-PHOTO-PLATE": "school photo wall / graduation board, warm daylight",
    "IMG-EP1-ROOFTOP-PLATE": "school rooftop, open sky, late afternoon sun",
    "IMG-EP1-STATION-PLATE": "2016 Chinese high-speed rail station, platform, cool light",
    "IMG-EP1-GATE-PLATE": "school gate, summer trees, daylight",
    "IMG-EP1-PLATFORM-PLATE": "train platform, high-speed rail, overcast",
    "IMG-EP1-CROWD-PLATE": "crowded station concourse, many people, cool light",
    "IMG-EP1-DORM-PLATE": "school dormitory room, simple beds, warm dusk",
    "IMG-EP2-APT-PLATE": "small modern apartment desk, lamp, file folders, 2021 autumn soft light",
    "IMG-EP2-DINING-PLATE": "restaurant private dining room, round table, warm light",
    "IMG-EP2-ALLEY-PLATE": "old city alley, 2021 autumn, muted daylight",
    "IMG-EP2-SILHOUETTE-PLATE": "backlit human silhouette against warm window light",
    "IMG-EP2-SNOWGATE-PLATE": "school gate in first snow, cold blue night, orange street lamp",
    "IMG-EP2-LAMP-PLATE": "sidewalk under a street lamp at deep night, first snow, cold blue with orange lamp",
}

# blocking 解析：ROLE frame POS DEPTH facing DIR anchor OBJ angle ANG
ROLE_RE = re.compile(r"\b(LINXIANGYANG|SUWANQING|QIAOQIAO|DAFEI)\b")


def clean_desc(desc: str) -> str:
    """去掉 [Shot N] 前缀 + 剥台词（F80 根因修复）。

    F80：detailed_description 里的「台词逐字为：“X”口型与台词逐字精准对齐…」
    被 Z-Image Turbo 渲染进起始帧（S004 烧“都别动——你俩到底谁先表白？DAFEI”、
    S005 烧“喝你的。”），fl2v 首帧像素锁把起始帧上的字动画到全片——
    这才是全批烧字的根因（视频层 prompt 剥台词只治标，两次重跑字幕一字不差）。
    cfg=1.0 下正向"无字形"尾句压不住显式台词内容，必须从 prompt 里剥掉台词文本。
    修法与 gen_video_trial.video_prompt 的 F80 修复对齐：台词→"说中文"动作描述。
    """
    desc = re.sub(r"^\[Shot \d+\]\s*", "", desc.strip())
    desc = re.sub(
        r"台词逐字为：「[^」]*」口型与台词逐字精准对齐，吐字清晰、对白突出。",
        "The character speaks in Mandarin Chinese with natural conversational lip movement.",
        desc,
    )
    desc = re.sub(
        r"台词逐字为：「[^」]*」",
        "The character speaks in Mandarin Chinese.",
        desc,
    )
    # 旁白兜底（无引号的"台词逐字为："残留）
    desc = desc.replace("台词逐字为：", "The character speaks in Mandarin Chinese.")
    return desc


def parse_blocking(blocking: str) -> str:
    """把 blocking 转成自然英文站位句（正写人数 + 左右/前后/朝向）。"""
    roles = ROLE_RE.findall(blocking or "")
    if not roles:
        return ""
    # 保留原始站位 token 的英文可读性，只做轻量化改写
    b = blocking.replace("frame LEFT", "on the LEFT of frame").replace("frame RIGHT", "on the RIGHT of frame")
    b = b.replace("frame CENTER", "in the CENTER of frame").replace("facing CAMERA", "facing the camera")
    b = b.replace("facing LEFT", "facing screen-left").replace("facing RIGHT", "facing screen-right")
    b = b.replace("foreground", "foreground").replace("midground", "midground").replace("background", "background")
    # 人数锁（正写）
    n = len(set(roles))
    names = ", ".join(dict.fromkeys(roles))
    count = (f"EXACTLY ONE person in frame, {names}, no other people. " if n == 1
             else f"EXACTLY {n} people in frame: {names}, no other people, no duplicate, no third person. ")
    return count + "Blocking: " + b + "."


def build_prompt(row: dict) -> tuple[str, int]:
    desc = clean_desc(row.get("detailed_description", ""))
    blocking = parse_blocking(row.get("blocking", ""))
    scene_key = row.get("ref_scene_plate", "").split("/")[-1]
    # 归一：CSV 带 .png 后缀、字典 key 不带。首版漏归一导致 0/70 场景锚未进提示词，
    # 站台镜被脑补成教室（S027）。修：去后缀再查（F59）。
    scene = SCENE_ANCHOR.get(scene_key.removesuffix(".png"), "")
    # 身份锚：按 blocking 出现的角色 + EP 版本拼（无 blocking 的空镜不拼人）
    roles = list(dict.fromkeys(ROLE_RE.findall(row.get("blocking", ""))))
    idmap = IDENTITY.get(row.get("_ep", "EP001"), IDENTITY["EP001"])
    ids = " ".join(
        f"{idmap[r][0]}, wearing {idmap[r][1]}." for r in roles if r in idmap
    )
    parts = [
        "Photorealistic live-action short drama film still, 9:16 vertical composition, natural skin texture, cinematic lighting, 180-degree shutter feel.",
        desc,
    ]
    if scene:
        parts.append("Scene: " + scene + ".")
    if blocking:
        parts.append(blocking)
    if ids:
        parts.append("Characters: " + ids)
    # 空镜正写人数锁（起始帧五查·人物清单查）：无 blocking 无人物的镜必须正写"无人"，
    # 否则模型对"教室+黑板/站台"强先验补人（S001 实测被塞了一个黑板写字的人）。
    if len(roles) == 0:
        parts.append("NO people, NO human, nobody anywhere in frame, an empty location — no person writing, no silhouette, no reflection of a person, no hands.")
    # 黑板/票面/招牌类文字：cfg=1.0 下负向词几乎不生效，必须正向写死"无字形"（F54 复现于 S001）
    parts.append("Leave every blackboard, sign, ticket and paper completely free of letterforms: only blank chalk dust haze, faint erased ghost marks and empty placeholder rectangles, no readable letters, no words, no numbers, no fake text, no gibberish characters anywhere in the frame.")
    parts.append("Single locked-off opening frame, no motion blur streaks, no text, no watermark.")
    return " ".join(parts), len(roles)


def load_shots() -> list[dict]:
    shots = []
    for ep in ("EP001", "EP002"):
        f = PROJ / f"shotlist_{ep}.csv"
        with open(f, encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh):
                r["_ep"] = ep
                shots.append(r)
    return shots


def build_workflow(prompt: str, seed: int, prefix: str) -> dict:
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "z_image_turbo_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": 3.0}},
        "3": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_4b.safetensors", "type": "lumina2", "device": "default"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": "ae.safetensors"}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": prompt}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": NEG}},
        "7": {"class_type": "EmptySD3LatentImage", "inputs": {"width": W, "height": H, "batch_size": 1}},
        "8": {"class_type": "KSampler", "inputs": {"model": ["2", 0], "seed": seed, "steps": 8, "cfg": 1.0,
                                                    "sampler_name": "res_multistep", "scheduler": "simple", "denoise": 1.0,
                                                    "positive": ["5", 0], "negative": ["6", 0], "latent_image": ["7", 0]}},
        "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["4", 0]}},
        "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": prefix}},
    }


def post(wf: dict) -> dict:
    req = urllib.request.Request(SERVER + "/prompt",
                                 data=json.dumps({"prompt": wf}, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def history(pid: str) -> dict:
    with urllib.request.urlopen(f"{SERVER}/history/{pid}", timeout=15) as r:
        return json.loads(r.read().decode())


def seed_for(row: dict) -> int:
    sid = row["shot_id"]
    n = int(re.search(r"\d+", sid).group())
    base = 50000 if row["_ep"] == "EP001" else 60000
    # S001 试跑确定：50001 塞人+乱码、50099 无人+乱码、50123 无人+乱码；
    # 取 50123（人数锁已生效，黑板乱码为 Z-Image 强先验 F54，粗审不审文字随批标注）
    if sid == "S001":
        return 50123
    return base + n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--ep", default="")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()

    shots = load_shots()
    if args.list:
        for r in shots:
            p, n = build_prompt(r)
            print(f"{r['_ep']} {r['shot_id']:8} people={n} prompt={len(p)}ch scene={r['ref_scene_plate'].split('/')[-1]}")
        print(f"共 {len(shots)} 镜")
        return 0

    if args.status:
        entries = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else {}
        done = sum(1 for v in entries.values() if v.get("done"))
        print(f"日志 {len(entries)} 项，done {done}，pending {len(entries)-done}")
        for k, v in entries.items():
            if not v.get("done") and not v.get("error"):
                print("  pending:", k, v.get("pid"))
        return 0

    sel = []
    if args.only:
        sel = [r for r in shots if r["shot_id"] == args.only]
    elif args.ep:
        sel = [r for r in shots if r["_ep"] == args.ep]
    elif args.all:
        sel = shots
    else:
        ap.error("需 --only / --ep / --all / --list / --status")

    entries = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else {}
    pending = set()
    for r in sel:
        sid = r["shot_id"]
        prompt, n = build_prompt(r)
        prefix = f"相思苦/frames/{r['_ep']}/SHOT-{sid}"
        seed = seed_for(r)
        wf = build_workflow(prompt, seed, prefix)
        try:
            resp = post(wf)
        except Exception as e:
            print(f"提交失败 {sid}: {type(e).__name__} {e}")
            continue
        if "prompt_id" not in resp:
            print(f"提交失败 {sid}: {resp}")
            continue
        entries[sid] = {"ep": r["_ep"], "seed": seed, "people": n, "pid": resp["prompt_id"],
                        "prefix": prefix, "done": False}
        pending.add(sid)
        print(f"提交 {r['_ep']} {sid} people={n} seed={seed}")
    LOG.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")

    t0 = time.time()
    while pending and time.time() - t0 < 1800:
        for sid in list(pending):
            e = entries[sid]
            h = history(e["pid"]).get(e["pid"], {})
            st = h.get("status", {})
            if st.get("completed"):
                e["done"] = True
                pending.discard(sid)
                print("完成", sid)
            elif st.get("status_str") == "error":
                e["error"] = "error"
                pending.discard(sid)
                print("失败", sid)
        if pending:
            time.sleep(5)
    LOG.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"结束 {len(sel)-len(pending)}/{len(sel)}")
    return 0 if not pending else 1


if __name__ == "__main__":
    raise SystemExit(main())
