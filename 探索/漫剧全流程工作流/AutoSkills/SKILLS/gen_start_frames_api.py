# -*- coding: utf-8 -*-
"""首帧出图驱动（固化自 EP002/第二样本 gen_start_frames 两轮手工复制）。

提示词构造逻辑固化（剥台词防烧字 F80 / 人数正写锁 / 无字形尾句 F54 / 全身不裁脚），
但项目专属内容全部来自两份输入，不改脚本：
  1. --csv shotlist.csv（shot_id / detailed_description / blocking / frame_key）
  2. --plan 锚计划 JSON：
     {
       "w": 768, "h": 1344, "seed_base": 43500,
       "role_re": "Suwantang|Jiazhengming|...",       # blocking 里的 <角色> 正则
       "identity": {                                   # 身份锚（脸/服装，逐字进提示词）
         "Suwantang": ["a 14-year-old ...", "navy blue and white school uniform, ..."], ...
       },
       "scene_by_shot": {                              # 场景锚；支持区间键 "S001-S015"
         "S001-S015": "summer afternoon Chinese classroom, ...",
         "S020": "summer sidewalk ...",
       },
       "override_roles": {"S009": [], "S021": [], "S022": ["Suwantang"]},
       "crowd_lines": {"S009": "A classroom full of students laughing, ..."},
       "name_template": "{frame_key}"                  # 输出文件名取列模板
     }

产出台账（--log）与 build_asset_overview.py / timeline startImage 对齐。

用法：
  python gen_start_frames_api.py --csv <shotlist.csv> --plan <锚计划.json> \
      --out-prefix <项目名>/frames [--only S001] [--all] [--list] [--dry-run]
"""
import argparse
import csv
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from comfy_api import DEFAULT_HOST, ZIMAGE_DEFAULTS, build_zimage_workflow, submit_and_track

NEG = ("anime, cartoon, illustration, 2d, 3d render, cgi, digital painting, sketch, "
       "concept art, stylized, doll-like, plastic skin, deformed, bad anatomy, bad proportions, "
       "extra limbs, extra fingers, blurry, low quality, watermark, signature, text, subtitles, "
       "logo, cropped feet, cut off feet, feet out of frame, no shoes, duplicate, cloned person, "
       "third person, overexposed, cluttered")

POSE_PATCH = "Z-Image-Turbo-Fun-Controlnet-Union-2.1-2602-8steps.safetensors"

NO_FORM_TAIL = ("Leave every blackboard, sign, paper and phone screen completely free of letterforms: "
                "blank chalk dust haze, faint erased ghost marks and empty placeholder rectangles, "
                "no readable letters, no words, no numbers, no fake text, no gibberish characters.")
# F141：无字形尾句按场景分流——教室镜保留 blackboard 词（防黑板烧字），非教室镜禁提
# blackboard/chalk（cfg=1.0 否定句=概念注入，S021/S022 家玄关被画上黑板即此根因）。
NO_FORM_TAIL_GENERIC = ("Leave every sign, paper and phone screen completely free of letterforms: "
                        "no readable letters, no words, no numbers, no fake text, no gibberish characters.")
_SCENE_BOARD_WORDS = ("classroom", "blackboard", "chalk", "podium", "lecture")
NO_BURN_TAIL = ("No on-screen text, no captions, no subtitles, no burned-in words, no watermark. "
                "Single locked-off opening frame, no motion blur streaks.")
EMPTY_LOCK = ("NO people, no human, nobody anywhere in frame, an empty location — "
              "no person writing, no silhouette, no reflection of a person, no hands.")


def clean_desc(desc):
    """去 [Shot N] 前缀 + 剥台词（F80 防烧字）。中文 detailed 保留画面描述。"""
    desc = re.sub(r"^\[Shot \d+\]\s*", "", (desc or "").strip())
    desc = re.sub(r"台词逐字为：「[^」]*」[^。]*。", "人物用普通话自然说话，口型自然。", desc)
    desc = re.sub(r"「[^」]*」", "人物用普通话说话", desc)
    return desc.replace("台词逐字为：", "人物用普通话说话。")


class Anchors:
    """锚计划：role 正则 / 身份锚 / 场景锚（含区间键）/ 人数覆盖 / 群像句。"""

    def __init__(self, plan):
        self.plan = plan
        self.role_re = re.compile("<(" + plan["role_re"] + ")>") if plan.get("role_re") else None

    def _range_lookup(self, table: dict, sid: str):
        """单镜键直查；区间键（如 S001-S015）按数字段命中。"""
        if sid in table:
            return table[sid]
        n = int(re.sub(r"\D", "", sid) or 0)
        for k, v in table.items():
            m = re.match(r"^([A-Z]+)(\d+)-([A-Z]+)(\d+)$", k)
            if m and m.group(1) == m.group(3):
                if int(m.group(2)) <= n <= int(m.group(4)):
                    return v
        return ""

    def scene(self, sid):
        return self._range_lookup(self.plan.get("scene_by_shot", {}), sid)

    def backdrop(self, sid):
        """场景人群背景句（F132：教室上课镜每座位有学生 + 统一校服）。"""
        return self._range_lookup(self.plan.get("backdrop_by_shot", {}), sid)

    def camera(self, sid):
        """F142：机位世界坐标锚定句（跨镜朝向投影的统一参照）。"""
        return self._range_lookup(self.plan.get("camera_by_shot", {}), sid)

    def cast(self, sid):
        """F142：人物层逐人站位/朝向/动作（锚场景固定物，禁画面方位词）。"""
        v = self.plan.get("cast_by_shot", {}).get(sid)
        if isinstance(v, list):
            return " ".join(str(x).strip() for x in v if str(x).strip())
        return str(v).strip() if v else ""

    def roles(self, sid, blocking):
        ov = self.plan.get("override_roles", {})
        if sid in ov:
            return ov[sid]
        return list(dict.fromkeys(self.role_re.findall(blocking or ""))) if self.role_re else []

    def crowd(self, sid):
        return self.plan.get("crowd_lines", {}).get(sid)


def parse_blocking(anchors, blocking, sid):
    """人数正写锁 + 英文站位句（起始帧五查·人物清单查）。"""
    roles = anchors.roles(sid, blocking)
    if not roles:
        crowd = anchors.crowd(sid)
        if crowd:
            return crowd, []
        return EMPTY_LOCK, []
    b = (blocking or "").replace("frame LEFT", "on the LEFT of frame") \
                        .replace("frame RIGHT", "on the RIGHT of frame") \
                        .replace("frame CENTER", "in the CENTER of frame") \
                        .replace("facing LEFT", "facing screen-left") \
                        .replace("facing RIGHT", "facing screen-right") \
                        .replace("anchor SCENE_LANDMARK", "anchored to the scene landmark")
    n = len(roles)
    names = ", ".join(roles)
    count = (f"EXACTLY ONE person in frame, {names}, no other people. " if n == 1
             else f"EXACTLY {n} people in frame: {names}, no other people, no duplicate, no third person. ")
    if sid in anchors.plan.get("override_roles", {}):
        return count, roles  # 误标镜不拼原文 blocking
    return count + "Blocking: " + b + ".", roles


def build_prompt(anchors, row):
    sid = row["shot_id"]
    desc = clean_desc(row.get("detailed_description", ""))
    # F131：歧义/错误的镜头描述在计划层整段覆盖（plan.prompt_overrides[sid]），
    # 不动作者层 shotlist.csv；与 override_roles 搭配使用（跳过 generic blocking 句）。
    ov = anchors.plan.get("prompt_overrides", {})
    if sid in ov:
        desc = ov[sid]
    blocking, roles = parse_blocking(anchors, row.get("blocking", ""), sid)
    scene = anchors.scene(sid)
    cam = anchors.camera(sid)    # F142：机位锚定（先于一切人物句，统一朝向参照）
    cast = anchors.cast(sid)     # F142：cast 命中则 generic blocking 只留人数锁（避免双份站位打架）
    if cast:
        blocking = blocking.split("Blocking: ")[0].strip()
    ids = " ".join(
        f"{anchors.plan['identity'][r][0]}, wearing {anchors.plan['identity'][r][1]}."
        for r in roles if r in anchors.plan.get("identity", {}))
    parts = [
        "Photorealistic live-action short drama film still, 9:16 vertical composition, "
        "natural skin texture, cinematic lighting, 180-degree shutter feel.",
        desc,
    ]
    if scene:
        parts.append("Scene: " + scene + ".")
    if cam:
        parts.append("Camera: " + cam + ".")
    bd = anchors.backdrop(sid)   # F132：场景人群背景（满员教室+统一校服）
    if bd:
        parts.append("Backdrop: " + bd + ".")
        # F135：满员场景下解除人数锁的"无其他人"禁令——单人镜锁的是主角焦点位，
        # 背景同学必须保留（女主单镜不能孤零零一人）；多人镜只禁"第三主角"。
        blocking = blocking.replace(", no other people, no duplicate, no third person.", ".")
        blocking = blocking.replace(", no other people.", ".")
        blocking = blocking.replace("EXACTLY ONE person in frame",
                                    "EXACTLY ONE focal person in the foreground, other students only as background")
    parts.append(blocking)
    if ids:
        parts.append("Characters: " + ids)
    if cast:
        parts.append("Staging: " + cast + ".")
    boost = anchors.plan.get("style_boost", "")   # F132：全局摄影质感句（补提示词厚度）
    if boost:
        parts.append(boost)
    # F54+F141：黑板/纸面无字形尾句——场景含教室词用全版，否则用无黑板版（防概念注入）
    _ctx = (scene or "").lower()
    if any(w in _ctx for w in _SCENE_BOARD_WORDS):
        parts.append(NO_FORM_TAIL)
    else:
        parts.append(NO_FORM_TAIL_GENERIC)
    parts.append(NO_BURN_TAIL)
    return " ".join(parts), len(roles)


def _range_key(table, sid):
    """pose_by_shot 支持 "S001-S015" 区间键（同 scene_by_shot 解析）。"""
    import re as _re
    num = _re.sub(r"\D", "", sid)
    for k in table:
        m = _re.match(r"^([A-Z]+)(\d+)-([A-Z]+)(\d+)$", k)
        if m and m.group(1) == m.group(3):
            if int(m.group(2)) <= int(num or 0) <= int(m.group(4)):
                return k
    return None


def expand_shots(rows, sid):
    return [r for r in rows if r["shot_id"] == sid] if sid else rows


def build_pose_workflow(prompt, neg, w, h, seed, prefix, pose_image, strength=0.7, patch=None):
    """F138：Pose 控制版 Z-Image Turbo 工作流（ZImageFunControlnet 原生节点）。

    pose_image 为 ComfyUI input 相对路径；骨架管布局/站位/体态，
    朝向语义仍由提示词管（F138 实测：纯骨架锁不住面部朝向，双层分工）。
    """
    d = dict(ZIMAGE_DEFAULTS)
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": d["unet"], "weight_dtype": "default"}},
        "2": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": d["shift"]}},
        "3": {"class_type": "CLIPLoader", "inputs": {"clip_name": d["clip"], "type": "lumina2", "device": "default"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": d["vae"]}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": prompt}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": neg}},
        "7": {"class_type": "EmptySD3LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "11": {"class_type": "ModelPatchLoader", "inputs": {"name": patch or POSE_PATCH}},
        "12": {"class_type": "LoadImage", "inputs": {"image": pose_image}},
        "13": {"class_type": "ZImageFunControlnet", "inputs": {"model": ["2", 0], "model_patch": ["11", 0],
                                                               "vae": ["4", 0], "strength": strength,
                                                               "image": ["12", 0]}},
        "8": {"class_type": "KSampler", "inputs": {"model": ["13", 0], "seed": seed, "steps": d["steps"], "cfg": d["cfg"],
                                                   "sampler_name": d["sampler"], "scheduler": d["scheduler"], "denoise": 1.0,
                                                   "positive": ["5", 0], "negative": ["6", 0], "latent_image": ["7", 0]}},
        "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["4", 0]}},
        "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": prefix}},
    }


def auto_retry_failed(jobs, entries, host, log_path, retries=2, log=print):
    """失败镜自动重试（awesome-prompts 工具层「失败自动重试+基准工作流」约定内化，
    2026-12-13 补 F150 缺口）。

    首轮 submit_and_track 结束后，对本轮未完成（error/timeout/中断）的镜按**基准
    工作流**（同一 wf 原样）重新提交，seed 偏移 +1000×轮次 换新种子避免原样复现，
    最多 retries 轮；全败才交人工。只重试本轮 jobs 的键（台账里的历史条目不计）。
    返回 (entries, done, total)。
    """
    run_keys = set(jobs.keys())
    for attempt in range(1, retries + 1):
        failed = [k for k in run_keys if not entries.get(k, {}).get("done")]
        if not failed:
            break
        log(f"自动重试第 {attempt}/{retries} 轮：{len(failed)} 镜未完成 -> {', '.join(sorted(failed))}")
        retry_jobs = {}
        for k in failed:
            job = dict(jobs[k])
            wf = json.loads(json.dumps(job["wf"]))  # 深拷贝，改 KSampler seed
            for node in wf.values():
                if isinstance(node, dict) and node.get("class_type") == "KSampler":
                    node["inputs"]["seed"] = job["seed"] + 1000 * attempt
            job["wf"] = wf
            job["retry_attempt"] = attempt
            retry_jobs[k] = job
        new_entries, _, _ = submit_and_track(retry_jobs, host=host, log_path=log_path, log=log)
        entries.update(new_entries)  # 只合并重试键，未重试镜状态保留
    done = sum(1 for k in run_keys if entries.get(k, {}).get("done"))
    return entries, done, len(run_keys)


def main():
    ap = argparse.ArgumentParser(description="首帧出图驱动（shotlist + 锚计划 JSON，Z-Image Turbo）")
    ap.add_argument("--csv", required=True, help="shotlist.csv（shot_id/detailed_description/blocking/frame_key）")
    ap.add_argument("--plan", required=True, help="锚计划 JSON")
    ap.add_argument("--out-prefix", required=True, help="SaveImage prefix 基名（如 项目名/frames）")
    ap.add_argument("--only", help="只出指定镜号（S001）")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--auto-retry", type=int, default=2,
                    help="失败镜自动重试轮数（默认 2，按基准工作流 seed+1000×轮次；0 关闭）")
    ap.add_argument("--host", default=DEFAULT_HOST)
    ap.add_argument("--log", default=None, help="台账路径（缺省 <plan 目录>/start_frames_log.json）")
    args = ap.parse_args()

    rows = list(csv.DictReader(open(args.csv, encoding="utf-8-sig")))
    plan = json.loads(pathlib.Path(args.plan).read_text(encoding="utf-8"))
    anchors = Anchors(plan)
    log_path = args.log or (pathlib.Path(args.plan).parent / "start_frames_log.json")

    if args.list:
        for r in rows:
            p, n = build_prompt(anchors, r)
            fn = r.get("frame_key", "").split("/")[-1]
            print(f"{r['shot_id']:6} {fn:24} people={n} prompt={len(p)}ch")
        print(f"共 {len(rows)} 镜")
        return 0

    targets = expand_shots(rows, args.only)
    if not args.only and not args.all:
        print("请指定 --only <Sxxx> 或 --all（或 --list）")
        return 1
    seed_base = plan.get("seed_base", 43500)
    jobs = {}
    for r in targets:
        prompt, n = build_prompt(anchors, r)
        sid = r["shot_id"]
        seed = seed_base + int(re.sub(r"\D", "", sid) or 0)
        fn = r.get("frame_key", f"{sid}.png").split("/")[-1]
        prefix = f"{args.out_prefix}/{fn[:-4]}" if fn.endswith(".png") else f"{args.out_prefix}/{fn}"
        # F138：pose_by_shot 命中则走 ControlNet 布局锁定（骨架管几何，提示词管朝向）
        pose_img = plan.get("pose_by_shot", {}).get(sid) or plan.get("pose_by_shot", {}).get(
            _range_key(plan.get("pose_by_shot", {}), sid))
        if pose_img:
            # F142：护栏句按镜分流（pose_tail_by_shot 优先，回退全局 pose_tail）
            tail_tbl = plan.get("pose_tail_by_shot", {})
            tail = (tail_tbl.get(sid) or tail_tbl.get(_range_key(tail_tbl, sid))
                    or plan.get("pose_tail", ""))
            prompt = prompt + " " + tail
            wf = build_pose_workflow(prompt, NEG, plan.get("w", 768), plan.get("h", 1344), seed, prefix,
                                     pose_img, plan.get("pose_strength", 0.7), plan.get("pose_patch"))
        else:
            wf = build_zimage_workflow(prompt, NEG, plan.get("w", 768), plan.get("h", 1344), seed, prefix)
        if args.dry_run:
            print(f"[DRY] {sid} -> {fn} seed={seed} people={n} prompt={len(prompt)}ch")
            continue
        jobs[sid] = {"wf": wf, "frame": fn, "seed": seed, "people": n, "prefix": prefix}
    if args.dry_run:
        return 0
    entries, done_n, total = submit_and_track(jobs, host=args.host, log_path=str(log_path))
    # 失败自动重试兜底（默认 2 轮，--auto-retry 0 关闭）：全败才交人工，不再手工空跑
    if args.auto_retry > 0:
        entries, done_n, total = auto_retry_failed(
            jobs, entries, host=args.host, log_path=str(log_path),
            retries=args.auto_retry)
    print(f"结束：{done_n}/{total} 完成（含自动重试 {args.auto_retry} 轮内），台账 -> {log_path}")
    return 0 if done_n == total and total else 1


if __name__ == "__main__":
    sys.exit(main())
