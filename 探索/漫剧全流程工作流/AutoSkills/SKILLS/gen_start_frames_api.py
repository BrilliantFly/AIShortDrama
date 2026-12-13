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
from comfy_api import DEFAULT_HOST, build_zimage_workflow, submit_and_track

NEG = ("anime, cartoon, illustration, 2d, 3d render, cgi, digital painting, sketch, "
       "concept art, stylized, doll-like, plastic skin, deformed, bad anatomy, bad proportions, "
       "extra limbs, extra fingers, blurry, low quality, watermark, signature, text, subtitles, "
       "logo, cropped feet, cut off feet, feet out of frame, no shoes, duplicate, cloned person, "
       "third person, overexposed, cluttered")

NO_FORM_TAIL = ("Leave every blackboard, sign, paper and phone screen completely free of letterforms: "
                "blank chalk dust haze, faint erased ghost marks and empty placeholder rectangles, "
                "no readable letters, no words, no numbers, no fake text, no gibberish characters.")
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
    boost = anchors.plan.get("style_boost", "")   # F132：全局摄影质感句（补提示词厚度）
    if boost:
        parts.append(boost)
    parts.append(NO_FORM_TAIL)   # 黑板/纸面无字形（F54，cfg=1.0 负向弱）
    parts.append(NO_BURN_TAIL)
    return " ".join(parts), len(roles)


def expand_shots(rows, sid):
    return [r for r in rows if r["shot_id"] == sid] if sid else rows


def main():
    ap = argparse.ArgumentParser(description="首帧出图驱动（shotlist + 锚计划 JSON，Z-Image Turbo）")
    ap.add_argument("--csv", required=True, help="shotlist.csv（shot_id/detailed_description/blocking/frame_key）")
    ap.add_argument("--plan", required=True, help="锚计划 JSON")
    ap.add_argument("--out-prefix", required=True, help="SaveImage prefix 基名（如 项目名/frames）")
    ap.add_argument("--only", help="只出指定镜号（S001）")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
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
        wf = build_zimage_workflow(prompt, NEG, plan.get("w", 768), plan.get("h", 1344), seed, prefix)
        if args.dry_run:
            print(f"[DRY] {sid} -> {fn} seed={seed} people={n} prompt={len(prompt)}ch")
            continue
        jobs[sid] = {"wf": wf, "frame": fn, "seed": seed, "people": n, "prefix": prefix}
    if args.dry_run:
        return 0
    entries, done_n, total = submit_and_track(jobs, host=args.host, log_path=str(log_path))
    print(f"结束：{done_n}/{total} 完成，台账 -> {log_path}")
    return 0 if done_n == total and total else 1


if __name__ == "__main__":
    sys.exit(main())
