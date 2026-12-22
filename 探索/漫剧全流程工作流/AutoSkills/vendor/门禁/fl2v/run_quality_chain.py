#!/usr/bin/env python3
"""质量链统一编排器：把分散的门禁脚本按阶段串成一条可执行链。

设计目标（用户 2026-11-25 要求）：
1. 按步骤执行、不遗漏 —— 每个阶段要过哪些门禁，集中在这一份清单里；
2. 可扩展 —— 加一道门禁 = 往 GATES 里加一条 dict，不用改执行逻辑；
3. 跨机 —— 不硬编码盘符，路径全部由 --project-root / --repo 推导。

用法：
  # 列出全部编排项（不执行）
  python run_quality_chain.py --list

  # 按阶段跑（n2 / csv / delivery / all）
  python run_quality_chain.py --stage n2 \
      --project-root <剧集目录> --expect-shots 5 --drama-root <drama-skill 脚本目录>

  python run_quality_chain.py --stage csv \
      --project-root <项目根> --csv shotlist.csv --input-root "$COMFYUI_ROOT/input"

  python run_quality_chain.py --stage assemble \
      --workflow out/assembled.json --input-root "$COMFYUI_ROOT/input"

  python run_quality_chain.py --stage delivery \
      --seg 'out/seg_*.mp4' --archive out/整片.mp4 --expect 5 --width 1344 --height 768

阶段与节点对应：
  n2       -> N2  交 N3 前（文本层：分镜诊断 / 提示词 / H3 lint）
  csv      -> N8  装配前（CSV 层：镜号 / 拆段 / 资产体检 / 站位契约）
  frames   -> N5  出图后（出图层：站位段是否真的写进了 prompt）
  assemble -> N8  装配后（fl2v 导入契约：timeline / taskType / 首帧 / 帧网格 / 尺寸）
  delivery -> N17 交付前（媒体层：分辨率 / 段数 / 尾段误交）
  all      -> 依次跑全部（缺参数的门禁自动 SKIP 并说明，不算 FAIL）

注意：Skill 调用（导演运镜 / 跨层锁 / 成片审片）是知识型、无 CLI，
不能塞进本脚本；它们在手册 2.x「质量链统一编排」表里按节点手工调用，
本脚本只负责其中的「脚本门禁」行。
"""
from __future__ import annotations
import argparse
import glob
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent          # AutoSkills/vendor/门禁/fl2v
PLAN = HERE                                     # 门禁脚本自包含：csv_to_timeline.py 与本文件同目录


def _find_repo_root() -> Path:
    """向上找 .git 定位仓库根；找不到则退到已知层级。跨机不硬编码盘符。"""
    for p in HERE.parents:
        if (p / ".git").exists():
            return p
    return HERE.parents[3]


# 工作流自带门禁：AutoSkills 自包含引用（相对本文件推导，不依赖仓库外目录）
SKILLS = HERE.parents[2] / "SKILLS"             # AutoSkills/SKILLS

# ---------------------------------------------------------------------------
# 可扩展清单：加一道门禁，只需往这里加一条 dict。
# stage: n2 / csv / assemble / delivery
# key: 唯一标识；label: 打印名；build(ctx)->list[str] 命令；
# needed: 该门禁要求的 ctx 键，缺任一则 SKIP（不判 FAIL）。
# ---------------------------------------------------------------------------
GATES = [
    dict(stage="n2", key="check_storyboard_coverage", label="N2⑥ 跨层台词覆盖：剧本台词集⊆分镜+OS归属对账",
         needed=["script", "storyboard"],
         build=lambda c: [sys.executable, str(SKILLS / "check_storyboard_coverage.py"),
                          str(c["script"]), str(c["storyboard"])]),
    dict(stage="n2", key="storyboard_lint", label="N2① drama storyboard 本体 lint",
         needed=["drama_root", "storyboard"],
         build=lambda c: [sys.executable, str(Path(c["drama_root"]) / "storyboard_lint.py"),
                          str(c["storyboard"])] + (["--csv", str(c["storyboard_csv"])] if c.get("storyboard_csv") else [])),
    dict(stage="n2", key="check_n2_skills", label="N2② 防忘：每镜诊断段+情绪曲线",
         needed=["storyboard"],
         build=lambda c: [sys.executable, str(HERE / "check_n2_skills.py"), str(c["storyboard"]),
                          "--expect-shots", str(c.get("expect_shots", 0))]),
    dict(stage="n2", key="check_camera_landing", label="N2③a 运镜落地：诊断 vs 提示词+景别+道具尺度",
         needed=["storyboard", "prompts"],
         build=lambda c: [sys.executable, str(HERE / "check_camera_landing.py"),
                          str(c["storyboard"]), str(c["prompts"])]),
    dict(stage="n2", key="check_camera_craft", label="N2③a2 电影运镜合理性：景别/特写落点/运镜种类/焦点落地/负面运镜",
         needed=["storyboard", "prompts"],
         # 创作决策类问题（景别是否要切、有无特写落点、离场镜用推还是拉）
         # 默认只提醒不阻断，须人工裁决；
         # 焦点落地率这类**可自动判定**的仍按 ERROR 阻断。
         build=lambda c: [sys.executable, str(HERE / "check_camera_craft.py"),
                          str(c["storyboard"]), str(c["prompts"])]
                         + (["--allow-single-size", "--allow-negative-move"]
                            if c.get("camera_craft_warn_only") else [])),
    dict(stage="n2", key="check_castset_slot", label="N2③b CAST+SET/四槽/镜型分流/镜号",
         needed=["prompts"],
         build=lambda c: [sys.executable, str(HERE / "check_castset_slot.py"), str(c["prompts"]),
                          "--expect-shots", str(c.get("expect_shots", 0))]
                         + (["--storyboard", str(c["storyboard"])] if c.get("storyboard") else [])
                         + (["--solo-shots", c["solo_shots"]] if c.get("solo_shots") else [])),
    dict(stage="n2", key="md_to_h3_lint", label="N2④ H3 提示词 lint（桥接校验视图）",
         needed=["prompts", "out_dir"],
         build=lambda c: ([sys.executable, str(HERE / "md_to_h3_lint.py"), str(c["prompts"]),
                           "-o", str(Path(c["out_dir"]) / "视频提示词_lint视图.html"), "--lint"])),
    # N2⑤ 电影感字段门禁：默认 SKIP（老项目豁免）；仅 --film-fields 开启时执行。
    # needed 里的 film_fields 由 --film-fields 开关注入 ctx，不给则缺参数 → SKIP。
    dict(stage="n2", key="check_n2_film_fields", label="N2⑤ 电影感字段：表演/转场/声音/镜头功能（新项目）",
         needed=["storyboard", "film_fields"],
         build=lambda c: [sys.executable, str(HERE / "check_n2_film_fields.py"),
                          str(c["storyboard"])]
                         + (["--expect-shots", str(c["expect_shots"])] if c.get("expect_shots") else [])),
    # N08/N12 电影感质量门禁：默认 SKIP；--film-quality 开启（新项目）。
    # 读同一份分镜 - 表演/- 声音 字段，查预警链与四层声音，补 --film-fields 的"只查存在"。
    dict(stage="n2", key="check_action_budget", label="N08 动作预警/动作预算（电影感质量）",
         needed=["storyboard", "film_quality"],
         build=lambda c: [sys.executable, str(SKILLS / "check_action_budget.py"),
                          str(c["storyboard"])]
                         + (["--expect-shots", str(c["expect_shots"])] if c.get("expect_shots") else [])),
    dict(stage="n2", key="check_sound_layers", label="N12 声音四层+J/L-cut（电影感质量）",
         needed=["storyboard", "film_quality"],
         build=lambda c: [sys.executable, str(SKILLS / "check_sound_layers.py"),
                          str(c["storyboard"])]
                         + (["--expect-shots", str(c["expect_shots"])] if c.get("expect_shots") else [])),

    dict(stage="csv", key="check_prompt_content", label="CSV① 镜号/首帧锚/台词/模板体检(fl2v)",
         needed=["csv"],
         build=lambda c: [sys.executable, str(HERE / "check_prompt_content.py"), str(c["csv"]),
                          "--route", "fl2v"]
                         + (["--prompt-md", str(c["prompts"])] if c.get("prompts") else [])),
    dict(stage="csv", key="check_segment_length", label="CSV② 单段 ≤144 帧 / 17n 网格",
         needed=["csv"],
         build=lambda c: [sys.executable, str(HERE / "check_segment_length.py"), str(c["csv"])]),
    dict(stage="csv", key="csv_check_only", label="CSV③ 装配体检 --check-only",
         needed=["csv"],
         build=lambda c: [sys.executable, str(PLAN / "csv_to_timeline.py"), "--csv", str(c["csv"]),
                          "--check-only"] + (["--input-root", str(c["input_root"]), "--strict-assets"]
                                             if c.get("input_root") else [])),
    dict(stage="csv", key="check_blocking", label="CSV④ 站位契约：格式/缺项/跨镜跳变/正文打架",
         needed=["csv"],
         build=lambda c: [sys.executable, str(HERE / "check_blocking.py"), str(c["csv"]),
                          "--route", "fl2v"]),

    dict(stage="frames", key="check_blocking_prompt", label="出图 站位段是否写进 prompt",
         needed=["frames_prompt"],
         build=lambda c: [sys.executable, str(HERE / "check_blocking.py"), str(c["frames_prompt"]),
                          "--mode", "prompt"]),

    dict(stage="frames", key="check_asset_review", label="出图 资产审核防漏总闸（C0+C10+C10-b）",
         manual=True, needed=["asset_audit_dir"],
         build=lambda c: [sys.executable, str(SKILLS / "check_asset_review.py"),
                          "--audit-dir", str(c["asset_audit_dir"])]
                         + (["--assets-json", str(c["assets_json"])] if c.get("assets_json") else [])
                         + (["--frames-json", str(c["frames_json"])] if c.get("frames_json") else [])
                         + (["--expect-shots", str(c["expect_shots"])] if c.get("expect_shots") else [])
                         + (["--skip-swap"] if c.get("asset_skip_swap") else [])
                         + (["--no-c0"] if c.get("asset_no_c0") else [])),
    dict(stage="frames", key="check_frames_release_gate",
         label="出图 首帧放行硬闸（机器自检+总览人工放行+凭据；未放行禁止进视频）",
         manual=True, needed=["frames_release_dir"],
         build=lambda c: [sys.executable, str(SKILLS / "check_frames_release_gate.py"),
                          "--verify", "--frames", str(c["frames_release_frames"]),
                          "--out", str(c["frames_release_dir"])]
                         + (["--expect-shots", str(c["expect_shots"])] if c.get("expect_shots") else [])
                         + (["--asset-audit-dir", str(c["asset_audit_dir"])] if c.get("asset_audit_dir") else [])),
    dict(stage="frames", key="check_pipeline_order",
         label="出图 顺序链级锁（资产板C0+放行→首帧C9+放行，四批次闭环缺一不可）",
         manual=True, needed=["asset_audit_dir", "frames_release_dir"],
         build=lambda c: [sys.executable, str(SKILLS / "check_pipeline_order.py"),
                          "--asset-audit-dir", str(c["asset_audit_dir"]),
                          "--frames-audit-dir", str(c["frames_release_dir"])]
                         + (["--expect-shots", str(c["expect_shots"])] if c.get("expect_shots") else [])),
    dict(stage="assemble", key="check_fl2v_timeline",
         label="装配① fl2v 导入契约(timeline/taskType/首帧/帧网格/尺寸)",
         needed=["workflow"],
         build=lambda c: [sys.executable, str(HERE / "check_fl2v_timeline.py"), str(c["workflow"])]
                         + (["--input-root", str(c["input_root"])] if c.get("input_root") else [])),

    dict(stage="delivery", key="check_delivery_media", label="交付 段数/规格/尾段误交",
         needed=["segs"],
         build=lambda c: [sys.executable, str(HERE / "check_delivery_media.py")] + list(c["segs"])
                         + (["--archive", str(c["archive"])] if c.get("archive") else [])
                         + (["--expect", str(c["expect_shots"])] if c.get("expect_shots") else [])
                         + (["--width", str(c["width"])] if c.get("width") else [])
                         + (["--height", str(c["height"])] if c.get("height") else [])),
    dict(stage="delivery", key="check_review_report", label="交付 审片痕迹：各档位报告是否落盘",
         manual=True, needed=["review_dir"],
         build=lambda c: [sys.executable, str(HERE / "check_review_report.py"), str(c["review_dir"]),
                          "--expect", c.get("review_expect", "preview,final")]),
    # N13 审美门禁：默认 SKIP；需 --review-file 指向一份含审美四问的审片报告。
    # 与 check_review_report（查"报告落盘没"）正交：那是痕迹，这是内容。
    dict(stage="delivery", key="check_aesthetic", label="交付 审美门禁：报告须显式回答情绪/电影感/对白/构图",
         manual=True, needed=["review_file"],
         build=lambda c: [sys.executable, str(SKILLS / "check_aesthetic.py"), str(c["review_file"])]),
    # 生成后自检两门（F196）：语言签核 + 烧字复扫，均为强制人工关口。
    # 复用已有脚本，不另造轮子。缺对应产物在项目模式下由 manual 门升级为 FAIL。
    dict(stage="delivery", key="check_asr_language", label="交付 语言签核：ASR 非普通话/碎词判据（F196）",
         manual=True, needed=["asr_txt", "srt"],
         build=lambda c: [sys.executable, str(SKILLS / "check_asr_subtitles.py"),
                          "--srt", str(c["srt"]), "--asr-txt", str(c["asr_txt"]),
                          "--expect-language", c.get("expect_language", "zh"),
                          "--report", str(Path(c.get("out_dir", ".")) / "_语言签核.json")]),
    dict(stage="delivery", key="check_burned_subtitles", label="交付 烧字复扫：机器网格检测画面烧字（F196）",
         manual=True, needed=["seg_dir"],
         build=lambda c: [sys.executable, str(SKILLS / "detect_burned_subtitles.py"),
                          "--video-dir", str(c["seg_dir"])]
                         + (["--shots"] + [str(x) for x in c["shots"]] if c.get("shots") else [])
                         + ["--json", str(Path(c.get("out_dir", ".")) / "_烧字复扫.json")]),
]

STAGES = ["n2", "csv", "frames", "assemble", "delivery"]


def resolve_project(ctx: dict) -> None:
    """根据 --project-root 补齐分镜/提示词/shotlist 的默认位置（找不到就留空，由 SKIP 处理）。"""
    root = ctx.get("project_root")
    if not root:
        return
    root = Path(root)
    ctx.setdefault("storyboard", next((str(p) for p in
        [root / "分镜.md", root / "分镜" / "分镜.md"] if p.exists()), None))
    ctx.setdefault("prompts", next((str(p) for p in
        [root / "视频提示词.md", root / "分镜" / "视频提示词.md"] if p.exists()), None))
    ctx.setdefault("storyboard_csv", next((str(p) for p in
        [root / "分镜.csv", root / "分镜" / "分镜.csv"] if p.exists()), None))
    ctx.setdefault("csv", next((str(p) for p in
        [root / "shotlist.csv", root / "03-分镜表" / "shotlist.csv"] if p.exists()), None))
    ctx.setdefault("out_dir", str(root / "out"))
    Path(ctx["out_dir"]).mkdir(parents=True, exist_ok=True)


def run_gate(g: dict, ctx: dict) -> tuple[str, str]:
    missing = [k for k in g["needed"] if not ctx.get(k)]
    if missing:
        # F196：人工关口在"项目模式"（给了 --project-root 或显式 --strict-manual）下
        # 缺产物 = 人工复核未执行 = FAIL，不得静默 SKIP。老项目/调试（无项目根）仍 SKIP 保兼容。
        if g.get("manual") and (ctx.get("project_root") or ctx.get("strict_manual")):
            return "FAIL", ("[人工复核强制] 缺产物: " + ", ".join(missing)
                            + "——该关口必须执行并落凭据，不得跳过/事后补审")
        return "SKIP", "缺参数: " + ", ".join(missing)
    cmd = g["build"](ctx)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    except Exception as e:
        return "FAIL", f"执行异常: {type(e).__name__}: {e}"
    tail = (r.stdout + r.stderr).strip().splitlines()
    detail = " / ".join(tail[-3:])[:300] if tail else "(无输出)"
    return ("PASS" if r.returncode == 0 else "FAIL"), detail


def main() -> int:
    ap = argparse.ArgumentParser(description="质量链统一编排器（数据驱动、可扩展、跨机）")
    ap.add_argument("--stage", choices=STAGES + ["all"], default="all")
    ap.add_argument("--list", action="store_true", help="列出全部编排项后退出")
    ap.add_argument("--project-root", help="剧集/项目目录，用于自动定位分镜/提示词/CSV")
    ap.add_argument("--script", help="剧本.md 路径（跨层台词覆盖门禁用；不给则自动 SKIP）")
    ap.add_argument("--storyboard", help="分镜.md 路径（覆盖自动定位）")
    ap.add_argument("--prompts", "--prompt-md", dest="prompts", help="视频提示词.md 路径（--prompt-md 为门禁脚本同义别名）")
    ap.add_argument("--storyboard-csv", help="分镜.csv 路径（storyboard_lint 可选）")
    ap.add_argument("--csv", help="shotlist.csv 路径")
    ap.add_argument("--expect-shots", type=int, default=0, help="期望镜数")
    ap.add_argument("--drama-root", help="drama storyboard_lint.py 所在脚本目录")
    ap.add_argument("--input-root", help="ComfyUI input 根（csv --check-only / fl2v 首帧存在性用）")
    ap.add_argument("--workflow", help="装配后的工作流 JSON（assemble 阶段 fl2v 导入契约门禁用）")
    ap.add_argument("--frames-prompt", help="出图 prompt 产物（frames 阶段站位段门禁用）")
    ap.add_argument("--asset-audit-dir", help="资产审核总览产物目录（如 分镜/资产）；给了才跑 frames 阶段防漏总闸")
    ap.add_argument("--assets-json", help="资产板出图台账 JSON")
    ap.add_argument("--frames-json", help="首帧出图台账 JSON")
    ap.add_argument("--asset-skip-swap", action="store_true", help="跳过换脸层放行检查（验证样本）")
    ap.add_argument("--asset-no-c0", action="store_true", help="跳过 C0 机器自检报告检查（调试）")
    ap.add_argument("--frames-release-dir", help="首帧放行闸审核产物目录（含凭据）；给了才跑，老项目 SKIP")
    ap.add_argument("--frames-release-frames", help="首帧放行闸的静帧目录（配合 --frames-release-dir）")
    ap.add_argument("--out-dir", help="校验视图输出目录")
    ap.add_argument("--seg", action="append", default=[], help="分段 mp4，可重复或含通配符")
    ap.add_argument("--archive", help="归档整片 mp4（用于尾段误交检查）")
    ap.add_argument("--review-dir", help="审片报告目录（如 生产线/out）；给了才跑审片痕迹门禁")
    ap.add_argument("--review-expect", default="preview,final", help="需要哪些审片报告档位，逗号分隔")
    ap.add_argument("--width", type=int); ap.add_argument("--height", type=int)
    ap.add_argument("--camera-craft-warn-only", action="store_true",
                    help="电影运镜体检里「景别单一 / 负面运镜」只提醒不阻断"
                         "（创作决策项，人工裁决；焦点落地率等仍按 ERROR 阻断）")
    ap.add_argument("--film-fields", action="store_true",
                    help="启用 N2⑤ 电影感字段门禁（表演/转场/声音/镜头功能）。"
                         "不给则 SKIP——老项目自动豁免；新项目必须给。")
    ap.add_argument("--film-quality", action="store_true",
                    help="启用 N08 动作预警/预算 + N12 声音四层/J-L-cut 质量门禁（新项目）。"
                         "不给则 SKIP——老项目豁免。新项目建议与 --film-fields 同给。")
    ap.add_argument("--review-file", help="单份审片报告.md（含审美四问），用于 N13 审美门禁；"
                         "不给则 check_aesthetic SKIP（与 --review-dir 的痕迹门禁正交）")
    # 生成后自检两门（F196 强制人工关口）
    ap.add_argument("--asr-txt", help="AudioTranscribe 转写 txt（语言签核门；非普通话碎词 FAIL）")
    ap.add_argument("--srt", help="台词字幕 SRT（配 --asr-txt 做逐字/语言签核）")
    ap.add_argument("--expect-language", default="zh", help="目标语言，默认 zh；none 关闭语言门")
    ap.add_argument("--seg-dir", help="分段视频目录（烧字复扫门，detect_burned_subtitles）")
    ap.add_argument("--shots", nargs="*", help="烧字复扫的镜号列表（可选）")
    ap.add_argument("--strict-manual", action="store_true",
                    help="强制人工关口：即使不给 --project-root，缺产物也 FAIL 而非 SKIP（CI/验收用）")
    args = ap.parse_args()

    if args.list:
        for st in STAGES:
            print(f"[{st}]")
            for g in GATES:
                if g["stage"] == st:
                    print(f"  - {g['key']:<22} {g['label']}  (needs: {', '.join(g['needed'])})")
        return 0

    ctx = {k: v for k, v in vars(args).items() if v not in (None, "", [], 0)}
    # store_true 的布尔开关会被上面的过滤误伤（False == 0），显式补回
    if args.camera_craft_warn_only:
        ctx["camera_craft_warn_only"] = True
    if args.film_fields:
        ctx["film_fields"] = True
    if args.film_quality:
        ctx["film_quality"] = True
    if args.asset_skip_swap:
        ctx["asset_skip_swap"] = True
    if args.asset_no_c0:
        ctx["asset_no_c0"] = True
    if args.strict_manual:
        ctx["strict_manual"] = True
    resolve_project(ctx)
    # 展开分段通配符
    if "seg" in ctx:
        expanded = []
        for s in ctx["seg"]:
            hits = sorted(glob.glob(s))
            expanded.extend(hits if hits else [s])
        ctx["segs"] = expanded
    if args.expect_shots:
        ctx["expect_shots"] = args.expect_shots

    stages = STAGES if args.stage == "all" else [args.stage]
    results = []
    print("=" * 72)
    print(f"质量链编排  stage={args.stage}  (脚本门禁层；Skill 调用见手册 2.x 编排表)")
    print("=" * 72)
    for st in stages:
        print(f"\n── {st} ──")
        for g in GATES:
            if g["stage"] != st:
                continue
            status, detail = run_gate(g, ctx)
            results.append((st, g["key"], status))
            print(f"  [{status:4}] {g['key']:<22} {detail}")

    fail = [r for r in results if r[2] == "FAIL"]
    skip = [r for r in results if r[2] == "SKIP"]
    print("\n" + "=" * 72)
    print(f"汇总: PASS {sum(1 for r in results if r[2]=='PASS')} / "
          f"FAIL {len(fail)} / SKIP {len(skip)}  共 {len(results)} 项")
    if fail:
        print("失败项(必须处理才能过闸): " + ", ".join(f"{s}:{k}" for s, k, _ in fail))
    if skip:
        print("跳过项(缺参数，非失败): " + ", ".join(f"{s}:{k}" for s, k, _ in skip))
    return 1 if fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
