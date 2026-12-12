# -*- coding: utf-8 -*-
"""资产板出图驱动（固化自 EP002 gen_assets / 第二样本 gen_assets 两轮手工复制）。

资产清单与提示词不再写死脚本——传 --plan JSON（每项目一份计划文件，不改脚本）：
  {
    "seed_base": 41000,
    "neg": "anime, cartoon, ...",          # 缺省用内置 NEG
    "assets": {
      "IMG-CHAR-SUWANTANG": {"name": "苏晚棠 角色板", "w": 1024, "h": 1024,
                              "prompt": "character reference sheet, ..."},
      "IMG-LOC-CLASSROOM": {"name": "教室 地点板", "w": 1344, "h": 768,
                             "prompt": "..."},
      "IMG-PROP-SHOE": {"name": "白运动鞋 道具板", "w": 1024, "h": 1024, "prompt": "..."}
    }
  }

产出台账（--log）与 build_asset_overview.py / check_asset_review.py 消费格式同构：
  {id: {"name": ..., "seed": ..., "prefix": ..., "done": ..., "error": ...}}

用法：
  python gen_plates_api.py --plan <资产计划.json> --out-prefix <项目名> [--only ID ...] \
      [--all] [--list] [--dry-run] [--host ...] [--log <台账.json>]
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from comfy_api import DEFAULT_HOST, build_zimage_workflow, submit_and_track

NEG = ("anime, cartoon, illustration, 2d, 3d render, cgi, digital painting, drawing, sketch, "
       "concept art, turnaround sheet, OC, cel shading, stylized, doll-like, plastic skin, "
       "airbrushed skin, deformed, bad anatomy, bad proportions, extra limbs, extra fingers, "
       "blurry, low quality, watermark, signature, text, logo, cropped feet, cut off feet, "
       "feet out of frame, no shoes, cropped legs, barefoot, duplicate, inconsistent character, "
       "different face across panels, overexposed, cluttered background")


def main():
    ap = argparse.ArgumentParser(description="资产板出图驱动（计划 JSON，Z-Image Turbo API）")
    ap.add_argument("--plan", required=True, help="资产计划 JSON（assets + seed_base + neg）")
    ap.add_argument("--out-prefix", required=True, help="SaveImage prefix 基名（如 项目名）")
    ap.add_argument("--only", nargs="*", help="只出指定资产 ID")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="只打印将提交的计划")
    ap.add_argument("--host", default=DEFAULT_HOST)
    ap.add_argument("--log", default=None, help="台账 JSON 路径（缺省 <出图目录>/gen_assets_log.json）")
    args = ap.parse_args()

    plan = json.loads(pathlib.Path(args.plan).read_text(encoding="utf-8"))
    assets = plan.get("assets", {})
    neg = plan.get("neg") or NEG
    seed_base = plan.get("seed_base", 41000)
    log_path = args.log or (pathlib.Path(args.plan).parent / "gen_assets_log.json")

    if args.list:
        for i, (aid, a) in enumerate(assets.items()):
            print(f"{aid:24} {a.get('w')}x{a.get('h')} seed={seed_base + i + 1} {a.get('name', '')}")
        print(f"共 {len(assets)} 张")
        return 0

    ids = args.only or (list(assets) if args.all else None)
    if not ids:
        print("请指定 --only <ID> 或 --all（或 --list）")
        return 1
    bad = [i for i in ids if i not in assets]
    if bad:
        print("计划里没有:", " ".join(bad))
        return 1

    jobs = {}
    for i, aid in enumerate(ids, 1):
        a = assets[aid]
        w, h = a.get("w", 1024), a.get("h", 1024)
        seed = seed_base + i
        prefix = f"{args.out_prefix}/{aid}"
        wf = build_zimage_workflow(a["prompt"], neg, w, h, seed, prefix)
        if args.dry_run:
            print(f"[DRY] {aid} {w}x{h} seed={seed} prefix={prefix}")
            continue
        jobs[aid] = {"wf": wf, "name": a.get("name", ""), "seed": seed,
                     "prefix": prefix, "w": w, "h": h}
    if args.dry_run:
        return 0
    entries, done_n, total = submit_and_track(jobs, host=args.host, log_path=str(log_path))
    print(f"结束：{done_n}/{total} 完成，台账 -> {log_path}")
    return 0 if done_n == total and total else 1


if __name__ == "__main__":
    sys.exit(main())
