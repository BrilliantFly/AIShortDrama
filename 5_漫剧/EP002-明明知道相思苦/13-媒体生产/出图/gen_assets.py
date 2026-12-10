#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从《明明知道相思苦》图片提示词.md 生成角色/场景/道具资产（Z-Image Turbo 文生图）。

复用余温项目已验证的 z_image API 骨架（UNET int8 + qwen_3_4b lumina2 + shift 3.0），
只把 latent 源从 VAEEncode 改为 EmptySD3LatentImage（纯文生图）。
不改动 ComfyUI 任何原版工作流卡/模型权重——本脚本自行构造 API prompt。

用法：
  python gen_assets.py --list                    # 列出资产清单
  python gen_assets.py --only CAST-LYX-EP01      # 只跑一个资产（试跑）
  python gen_assets.py --all                     # 跑全部
  python gen_assets.py --status                  # 查队列状态
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.request
from pathlib import Path

SERVER = "http://127.0.0.1:8188"
PROJ = Path(__file__).resolve().parent.parent.parent  # .../5_漫剧/EP002-明明知道相思苦
OUT = PROJ / "13-媒体生产" / "出图"
LOG = OUT / "gen_assets_log.json"

# 负向词硬约束：真人剧质感 + 全身入镜（脚/鞋/地面可见）+ ≤10 词纪律按用户全局规则，
# 但本卡为成熟参考板卡，其负向词是卡自带结构（防裁脚/多人物/卡通化），非 prompt 负向词字段，保留完整。
NEG = ("anime, cartoon, illustration, 2d, 3d render, cgi, digital painting, drawing, sketch, "
       "concept art, turnaround sheet, OC, cel shading, stylized, doll-like, plastic skin, "
       "airbrushed skin, deformed, bad anatomy, bad proportions, extra limbs, extra fingers, "
       "blurry, low quality, watermark, signature, text, logo, cropped feet, cut off feet, "
       "feet out of frame, no shoes, cropped legs, barefoot, duplicate, inconsistent character, "
       "different face across panels, overexposed, cluttered background")

# 角色板卡骨架：左近景特写 + 右上三视图全身（正/侧/背，脚+鞋+地面可见）+ 右下表情
BOARD_TPL = """Professional model reference board, studio comp card layout, horizontal composition, light gray seamless studio backdrop, thin clean dividing lines, photorealistic, real person, live-action photography, soft studio lighting, consistent lighting across all panels.

Left side: close-up beauty portrait of {face_desc}, natural skin texture with visible pores, 85mm lens, shallow depth of field.

Top right: three FULL BODY photographs in one row — front view, side view, back view of the same person, natural standing pose, arms relaxed at the sides. Camera pulled far back: the whole figure from the top of the head down to the SHOES is inside each panel, both shoes and both feet fully visible and not cropped, a strip of light gray floor is visible under the feet with a small soft contact shadow, clear empty space between the feet and the bottom edge of the panel. Thin gap between the three panels.

Bottom right: expression sheet, six facial expression bust shots of the same person in two rows of three — calm, smile, shy, sad, surprised, laugh — same lighting, same framing, consistent identity, same face in every cell.

Outfit: {outfit}.

{body_desc}.

Same face across every panel, consistent character appearance in all panels, sharp focus, high resolution, DSLR, commercial studio shoot.
{lock}"""

# 场景/道具/风格帧：空白环境板，无人物
PLATE_TPL = "{subject}. {variant}. {composition}. {light}. {background}. Photorealistic, live-action film still, 8K ultra-detailed, no people, no text, no watermark."

ASSETS = [
    # ---- 角色板（4 人，主角 2 人各 1 张全功能板；配角 2 人各 1 张）----
    dict(id="CAST-LYX-EP01", kind="board", seed=42001, name="林向阳·毕业季版",
         face_desc="a 22-year-old Chinese male university student, short black textured hair, slightly high brow bone, gentle but watchful eyes, reserved expression",
         outfit="light blue plaid shirt with sleeves rolled to the forearm, dark gray casual trousers, white sneakers, a dark blue woven bracelet on the left wrist",
         body_desc="tall lean young man, natural 8-head body proportions",
         lock="Identity lock: NO glasses, NO stubble, not showing teeth in a smile; the dark blue woven bracelet on the left wrist must appear in every full-body panel."),
    dict(id="CAST-LYX-EP02", kind="board", seed=42002, name="林向阳·五年后版",
         face_desc="a 27-year-old Chinese man, same face and hair logic as the student version but with neater sideburns, deeper calmer gaze",
         outfit="dark blue work jacket with whitened cuffs, black T-shirt, work boots, collar buttoned, a dark blue woven bracelet on the left wrist",
         body_desc="tall lean young man, natural 8-head body proportions",
         lock="Identity lock: same face as the student version, NO glasses, NO stubble; the dark blue woven bracelet on the left wrist must appear in every full-body panel."),
    dict(id="CAST-SWQ-EP01", kind="board", seed=42003, name="苏晚晴·毕业季版",
         face_desc="a 22-year-old Chinese female university student, long straight black hair, almond eyes, a smile that starts in the eyes then reaches the mouth",
         outfit="white cotton dress, cream knitted cardigan, canvas shoes, a cream canvas bag with the strap looped twice",
         body_desc="tall slim young woman, 9-head body proportions, long legs",
         lock="Identity lock: NO heavy makeup, NO earrings; clean background."),
    dict(id="CAST-SWQ-EP02", kind="board", seed=42004, name="苏晚晴·五年后版",
         face_desc="a 27-year-old Chinese woman, same face, shoulder-length slightly wavy black hair, calmer eyes",
         outfit="camel wool coat, turtleneck sweater, tall boots, a dark red scarf",
         body_desc="tall slim woman, 9-head body proportions",
         lock="Identity lock: same face as the student version, NO heavy makeup, NO earrings; the dark red scarf must appear."),
    dict(id="CAST-DAFEI", kind="board", seed=42005, name="大飞·配角",
         face_desc="a 23-year-old Chinese man with a round face and buzz cut, easygoing expression",
         outfit="floral shirt, rolled-up trouser legs, casual sneakers",
         body_desc="stocky young man of average height",
         lock="Identity lock: NO jewelry, NO accessories."),
    dict(id="CAST-QIAOQIAO", kind="board", seed=42006, name="乔乔·配角",
         face_desc="a 22-year-old Chinese woman with a high ponytail, bright expression",
         outfit="light yellow sweatshirt, jeans, white sneakers",
         body_desc="slim young woman of average height",
         lock="Identity lock: natural black hair, NOT dyed, NO jewelry."),
    # ---- 场景板 ----
    dict(id="SCENE-CLASSROOM", kind="plate", seed=42101, name="大学教室·2016",
         subject="Architectural location plate of an empty university classroom in 2016",
         variant="eve of graduation",
         composition="45-degree side view from the podium toward the blackboard and rows of wooden desks",
         light="afternoon harsh sunlight slanting in, ceiling fan shadow, chalk words 'one day left before leaving' in the lower right corner of the blackboard",
         background="plane trees visible outside the window",
         lock=""),
    dict(id="SCENE-ROOFTOP", kind="plate", seed=42102, name="教学楼天台·毕业夜",
         subject="Location plate of a rooftop corner of a teaching building",
         variant="clear night",
         composition="railing line as the foreground horizontal, city lights occupying the lower third",
         light="cool gray rooftop with distant warm city glow, no moon",
         background="night sky",
         lock=""),
    dict(id="SCENE-STATION", kind="plate", seed=42103, name="高铁站广场·正午",
         subject="Location plate of a high-speed rail station square with a glass curtain-wall building",
         variant="graduation day noon, light crowd",
         composition="high-angle birds-eye perspective",
         light="bright overhead noon light, short shadows",
         background="taxi lane",
         lock=""),
    dict(id="SCENE-GATE", kind="plate", seed=42104, name="母校校门口·初雪",
         subject="Location plate of a school stone nameplate and iron gate frame",
         variant="deep night, first snow, 2021",
         composition="symmetrical perspective framed by both ends of the gate",
         light="orange street lamp as the only warm source, cold blue snowy night",
         background="tree-lined campus path",
         lock=""),
    # ---- 道具板 ----
    dict(id="PROP-TICKET", kind="plate", seed=42211, name="站台票·母题",
         subject="Macro plate of a single whole high-speed rail platform ticket lying flat, the entire ticket fully visible inside the frame with clear margins on all four sides, not cropped, not cut off",
         variant="worn paper edges with a crease, blank ticket surface with only faint decorative lines and a few unreadable gray placeholder bars, absolutely no real letters no real train number no logo no gibberish characters",
         composition="flat lay at 45 degrees, extreme close-up, focused on the ticket texture and paper grain",
         light="warm light",
         background="dark tabletop",
         lock=""),
    dict(id="PROP-ENVELOPE", kind="plate", seed=42202, name="信封·母题",
         subject="Macro plate of a white paper envelope",
         variant="worn corners, no stamp, flap not fully sealed",
         composition="flat lay close-up",
         light="warm light",
         background="dark tabletop",
         lock=""),
    dict(id="PROP-UMBRELLA", kind="plate", seed=42203, name="深蓝折叠伞·母题",
         subject="Plate of a folded dark blue umbrella",
         variant="whitened strap buckle",
         composition="hanging composition, close-up",
         light="cool light",
         background="gray background",
         lock=""),
    # ---- 风格帧 ----
    dict(id="STYLE-SUMMER", kind="plate", seed=42301, name="风格帧·毕业夏",
         subject="Style frame of a corner of a library long table with a green-shaded desk lamp on",
         variant="afternoon",
         composition="slanting window light, visible dust motes",
         light="warm golden cicada light with deep blue drawing accents",
         background="blurred bookshelves",
         lock=""),
    dict(id="STYLE-WINTER", kind="plate", seed=42302, name="风格帧·重逢冬",
         subject="Style frame of a stretch of sidewalk under a street lamp at deep night",
         variant="first snow just beginning",
         composition="street lamp centered at the top of the frame",
         light="cold blue snowy night, orange street lamp as the only warm source",
         background="medium snowflake density",
         lock=""),
    # ---- CSV 实际引用的 18 个场景板（F53：图片提示词.md 只定义 4 个，此处从 N12 真值镜描述补齐）----
    dict(id="SCENE-EP1-CANTEEN", kind="plate", seed=42401, name="EP1 食堂·散伙饭",
         subject="Location plate of a noisy university canteen at lunchtime",
         variant="graduation breakup dinner, empty of the main characters",
         composition="wide view across a round table with a lazy susan at the center",
         light="bright overhead fluorescent daylight through windows",
         background="other students as blurred background figures only",
         lock=""),
    dict(id="SCENE-EP1-WALKDESK", kind="plate", seed=42402, name="EP1 图书馆长桌",
         subject="Location plate of a long wooden reading desk in a university library",
         variant="flashback afternoon",
         composition="low angle along the length of the desk, a pen on the tabletop",
         light="slanting window light, dust motes",
         background="bookshelves softly blurred",
         lock=""),
    dict(id="SCENE-EP1-RAINPATH", kind="plate", seed=42403, name="EP1 雨中通道",
         subject="Location plate of a campus path in rain",
         variant="slow-motion rainy afternoon",
         composition="path receding into depth between trees",
         light="overcast cool diffused light, wet pavement reflections",
         background="campus greenery blurred by rain",
         lock=""),
    dict(id="SCENE-EP1-PHOTO", kind="plate", seed=42404, name="EP1 毕业合影位",
         subject="Location plate of the graduation photo spot in front of the teaching building",
         variant="graduation day",
         composition="frontal view of the steps and building facade",
         light="warm afternoon sun",
         background="campus trees",
         lock=""),
    dict(id="SCENE-EP1-STATION", kind="plate", seed=42405, name="EP1 车站人流",
         subject="Location plate of a busy railway station hall",
         variant="morning crowd",
         composition="high angle over the flowing crowd",
         light="bright indoor daylight from the glass roof",
         background="departure board and gates, no readable text",
         lock=""),
    dict(id="SCENE-EP1-GATE", kind="plate", seed=42406, name="EP1 检票口",
         subject="Location plate of railway ticket gates",
         variant="crowded departure moment",
         composition="gates receding in a row",
         light="cool indoor station light",
         background="blur of travelers",
         lock=""),
    dict(id="SCENE-EP1-PLATFORM", kind="plate", seed=42407, name="EP1 站台",
         subject="Location plate of an empty railway platform after departure",
         variant="quiet afternoon",
         composition="platform edge receding into distance",
         light="open-sky daylight, long shadows",
         background="rails and far buildings",
         lock=""),
    dict(id="SCENE-EP1-CROWD", kind="plate", seed=42408, name="EP1 人群大远景",
         subject="Location plate of a vast crowd in a public square seen from far away",
         variant="two small figures walking opposite directions",
         composition="extreme wide shot, high vantage",
         light="flat overcast light",
         background="distant city silhouette",
         lock=""),
    dict(id="SCENE-EP1-DORM", kind="plate", seed=42409, name="EP1 宿舍夜",
         subject="Location plate of a dim university dorm room at night",
         variant="rain hitting the window",
         composition="corner view toward a desk and bed",
         light="single phone-screen glow as the only light source",
         background="dark window with rain streaks",
         lock=""),
    dict(id="SCENE-EP2-APT", kind="plate", seed=42410, name="EP2 车内/公寓夜",
         subject="Location plate of a dark private room at night with a desk",
         variant="five years later, quiet",
         composition="close view of a desk corner, phone screen glowing",
         light="cold blue night with a single warm phone glow",
         background="dark bedroom blur",
         lock=""),
    dict(id="SCENE-EP2-DINING", kind="plate", seed=42411, name="EP2 同学聚餐包间",
         subject="Location plate of a private dining room for a class reunion",
         variant="five years later evening",
         composition="wide view of a large round dining table with chairs",
         light="warm restaurant pendant lights",
         background="blurred seated guests only",
         lock=""),
    dict(id="SCENE-EP2-ALLEY", kind="plate", seed=42412, name="EP2 夜间走廊",
         subject="Location plate of a night corridor beside an old teaching building",
         variant="deep night",
         composition="corridor receding into depth between two ends",
         light="cold corridor lamps, deep shadows",
         background="old building wall",
         lock=""),
    dict(id="SCENE-EP2-SILHOUETTE", kind="plate", seed=42413, name="EP2 走廊剪影",
         subject="Location plate of a corridor under a single overhead lamp",
         variant="deep night, first snow",
         composition="symmetrical corridor with the lamp centered",
         light="hard lamp light flattening shapes into silhouettes",
         background="dark corridor ends",
         lock=""),
    dict(id="SCENE-EP2-SNOWGATE", kind="plate", seed=42414, name="EP2 雪夜校门",
         subject="Location plate of a campus gate at night in first snow",
         variant="reunion winter, medium snowfall",
         composition="symmetrical perspective framed by the gate posts",
         light="orange street lamp as the only warm source, cold blue snow night",
         background="campus path inside the gate",
         lock=""),
    dict(id="SCENE-EP2-LAMP", kind="plate", seed=42415, name="EP2 路灯下同构图",
         subject="Location plate of a streetlamp on a sidewalk at night in first snow",
         variant="same composition as the graduation night, five years later",
         composition="lamp centered at the top, sidewalk leading toward camera",
         light="orange lamp as the only warm source on cold blue snow",
         background="quiet residential street",
         lock=""),
    # ---- 角色总板 + 服装配对板（CSV 70 镜引用）----
    dict(id="CAST-SHEET", kind="board", seed=42501, name="四人角色总板",
         face_desc="four distinct young Chinese adults in one board: a 22-year-old male student with short black textured hair in a light blue plaid shirt, a 22-year-old female student with long straight black hair in a white dress and cream cardigan, a 23-year-old round-faced man with a buzz cut in a floral shirt, a 22-year-old woman with a high ponytail in a light yellow sweatshirt",
         outfit="each figure in their own signature outfit as described, full body from head to shoes with feet and ground visible",
         body_desc="four separate full-body figures side by side in a row, each in its own panel with thin dividing lines, natural proportions, consistent lighting",
         lock="Four different people, clearly distinguishable, no duplicated faces, no extra limbs, no cropped feet."),
    dict(id="COSTUME-PAIR", kind="plate", seed=42502, name="服装配对板",
         subject="Costume pairing plate showing two outfits side by side for continuity",
         variant="left: graduation-era light blue plaid shirt with dark gray trousers and white sneakers; right: five-years-later dark blue work jacket with black T-shirt and work boots",
         composition="flat lay of two complete outfit sets, each neatly arranged on a neutral stand, with a dark blue woven bracelet shown in both",
         light="even soft studio light",
         background="light gray seamless backdrop",
         lock=""),
]


def build_workflow(prompt: str, seed: int, prefix: str, width: int, height: int) -> dict:
    """z-image turbo 文生图 API prompt（骨架来自余温已验证配置）。"""
    return {
        "1": {"class_type": "UNETLoader",
              "inputs": {"unet_name": "z_image_turbo_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": 3.0}},
        "3": {"class_type": "CLIPLoader",
              "inputs": {"clip_name": "qwen_3_4b.safetensors", "type": "lumina2", "device": "default"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": "ae.safetensors"}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": prompt}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": NEG}},
        "7": {"class_type": "EmptySD3LatentImage",
              "inputs": {"width": width, "height": height, "batch_size": 1}},
        "8": {"class_type": "KSampler",
              "inputs": {"model": ["2", 0], "seed": seed, "steps": 8, "cfg": 1.0,
                         "sampler_name": "res_multistep", "scheduler": "simple", "denoise": 1.0,
                         "positive": ["5", 0], "negative": ["6", 0], "latent_image": ["7", 0]}},
        "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["4", 0]}},
        "10": {"class_type": "SaveImage",
               "inputs": {"images": ["9", 0], "filename_prefix": prefix}},
    }


def prompt_for(a: dict) -> tuple[str, int, int]:
    if a["kind"] == "board":
        return (BOARD_TPL.format(face_desc=a["face_desc"], outfit=a["outfit"],
                                 body_desc=a["body_desc"], lock=a["lock"]), 1024, 1024)
    body = PLATE_TPL.format(subject=a["subject"], variant=a["variant"],
                            composition=a["composition"], light=a["light"],
                            background=a["background"])
    if a["id"].startswith("SCENE"):
        return body, 1344, 768
    return body, 1024, 1024


def post(wf: dict) -> dict:
    req = urllib.request.Request(
        SERVER + "/prompt",
        data=json.dumps({"prompt": wf}, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def history(pid: str) -> dict:
    with urllib.request.urlopen(f"{SERVER}/history/{pid}", timeout=15) as r:
        return json.loads(r.read().decode())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()

    entries = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else {}
    if args.list:
        for a in ASSETS:
            print(f"{a['id']:20} {a['kind']:6} seed={a['seed']}  {a['name']}")
        return 0
    if args.status:
        done = sum(1 for v in entries.values() if v.get("done"))
        print(f"队列: {done}/{len(entries)} 完成")
        for k, v in entries.items():
            if not v.get("done"):
                print(f"  待: {k} pid={v.get('pid','?')}")
        return 0

    targets = [a for a in ASSETS if not args.only or a["id"] == args.only]
    if not args.only and not args.all:
        print("请指定 --only <ID> 或 --all（或 --list / --status）")
        return 1

    OUT.mkdir(parents=True, exist_ok=True)
    submitted = []
    for a in targets:
        prompt, w, h = prompt_for(a)
        prefix = f"相思苦/{a['id']}"
        wf = build_workflow(prompt, a["seed"], prefix, w, h)
        res = post(wf)
        if "prompt_id" not in res:
            print(f"  {a['id']} 提交失败: {res}")
            continue
        entries[a["id"]] = {"name": a["name"], "seed": a["seed"], "pid": res["prompt_id"],
                            "prefix": prefix, "done": False}
        submitted.append(a["id"])
        print(f"  提交 {a['id']} ({a['name']}) seed={a['seed']} {w}x{h} pid={res['prompt_id'][:8]}")
    LOG.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"已提交 {len(submitted)} 张")

    pending = set(submitted)
    t0 = time.time()
    while pending and time.time() - t0 < 3600:
        for key in list(pending):
            e = entries[key]
            try:
                h = history(e["pid"]).get(e["pid"], {})
            except Exception:
                continue
            if h.get("status", {}).get("completed"):
                e["done"] = True
                pending.discard(key)
                print(f"  完成 {key}")
            elif h.get("status", {}).get("status_str") == "error":
                e["error"] = str(h.get("status", {}))[:300]
                pending.discard(key)
                print(f"  失败 {key}: {e['error'][:120]}")
        if pending:
            time.sleep(5)
    LOG.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"结束：{len(submitted) - len(pending)}/{len(submitted)} 完成")
    return 0 if not pending else 1


if __name__ == "__main__":
    raise SystemExit(main())
