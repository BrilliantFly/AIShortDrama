#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C12-b 生成：普通话对白 + 画面零字幕（verbatim 台词 + 强禁字尾句）。

三件套：
  ① video_prompt 保留 verbatim 台词（TTS 朗读稿 → 普通话语音）
  ② 强禁字尾句三锚 spoken aloud / in Mandarin / no on-screen text（压 H3 烧字概率）
  ③ 起始帧沿用已净化的 swap 图（clean_desc 已剥台词，无首帧泄漏）

输出独立前缀 <sid>-<ep>-C12B-...，不覆盖现有 70 镜。生成后必须 ASR + 逐帧复扫人工确认。

用法：
  python gen_video_c12b.py --dryrun --only S006
  python gen_video_c12b.py --only S006
  python gen_video_c12b.py --all
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_video_trial as gvt
import render_submit as rs

PROJ = gvt.PROJ
OUT = gvt.OUT
PROGRESS = OUT / "C12b重跑进度.json"
VIDEO_OUT = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")

SIDS = ["S004", "S006", "S019", "S021", "S023", "S025", "S033",
        "S106", "S114", "S115", "S118"]

STRONG_TAIL = (
    "No on-screen text, no captions, no subtitles, no burned-in words of any language; "
    "the dialogue is spoken aloud in Mandarin Chinese only, "
    "all subtitles are added in post-production."
)


def c12b_prompt(full_prompt, style="spoken"):
    """C12-b：verbatim 台词文本 + 强禁字尾句。

    F82/F83：H3 TTS 会把 prompt 里的中文元标记当朗读内容念进音轨——
      - 保留「台词逐字为：」前缀 → 念出"台詞主字為"（F83）
      - 保留「口型与台词逐字精准对齐…」尾巴 → 念出"可與台詞逐字精準對出"（F82）
    故中文元标记一律换成英文 `Spoken dialogue in Mandarin:`，只留「」内台词中文本体。
    style="spoken"（默认，推荐）：英文标记 + 台词中文；style="verbatim"：旧形态留对照。
    """
    for line in full_prompt.split("\n"):
        if line.startswith("detailed_description:"):
            desc = line.split(":", 1)[1].strip()
            desc = re.sub(r"^\[Shot \d+\]\s*", "", desc)
            if style == "spoken":
                # 整段中文元标记（前缀+尾巴）换英文表述，只留台词中文本体
                desc = re.sub(
                    r"台词逐字为：「([^」]*)」(?:口型与台词逐字精准对齐[，,、]?吐字清晰[、，,]?对白突出[。.]?)?",
                    r"Spoken dialogue in Mandarin: \1", desc)
            else:
                desc = re.sub(
                    r"台词逐字为：「([^」]*)」口型与台词逐字精准对齐[，,、]?吐字清晰[、，,]?对白突出[。.]?",
                    r"台词逐字为：「\1」", desc)
            if "spoken aloud" not in desc.lower():
                sep = "" if desc.endswith((".", "!", "?")) else "."
                desc = f"{desc}{sep} {STRONG_TAIL}"
            return desc
    return full_prompt


def _prompt_dispatch(full_prompt):
    return c12b_prompt(full_prompt, style=STYLE)


# 本进程内替换；不改 gen_video_trial.py 默认（默认仍为去 verbatim 路线）
gvt.video_prompt = _prompt_dispatch


def prefix(sid, ep):
    return f"{sid}-{ep}-C12B-12step-576x1024"


def output_exists(sid, ep):
    if not VIDEO_OUT.exists():
        return False
    return any(f.name.startswith(prefix(sid, ep)) and f.suffix.lower() == ".mp4"
               for f in VIDEO_OUT.iterdir())


STYLE = "spoken"  # 由 main() 设置；build_one 调用 gvt.video_prompt 时用闭包捕获


def load_progress():
    if PROGRESS.exists():
        try:
            return json.loads(PROGRESS.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"route": "C12-b", "started_at": time.strftime("%Y-%m-%d %H:%M:%S"), "shots": {}}


def save_progress(p):
    p["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    PROGRESS.write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="C12-b：普通话对白 + 画面零字幕")
    ap.add_argument("--dryrun", action="store_true")
    ap.add_argument("--only", help="逗号分隔镜号")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--style", choices=["spoken", "verbatim"], default="spoken",
                    help="spoken=英文标记+台词中文（默认，F82/F83 修复）；verbatim=旧中文标记留对照")
    a = ap.parse_args()
    global STYLE
    STYLE = a.style
    OUT.mkdir(parents=True, exist_ok=True)

    sids = [x.strip() for x in a.only.split(",") if x.strip()] if a.only else (SIDS if a.all or a.dryrun else [])
    if not sids:
        ap.error("需 --only / --all / --dryrun 之一")

    prog = load_progress()
    if a.dryrun:
        for sid in sids:
            api, meta = gvt.build_one(sid)
            dk = next(k for k, v in api.items() if v["class_type"] == "MiniMaxH3Director")
            prompt = json.loads(api[dk]["inputs"]["timeline_data"])["segments"][0]["prompt"]
            anchors = {"verbatim": bool(re.search(r"台词逐字为：「[^」]+」", prompt)),
                       "spoken_aloud": "spoken aloud" in prompt.lower(),
                       "in_mandarin": "in mandarin" in prompt.lower(),
                       "no_onscreen": bool(re.search(r"no on-screen text|no captions", prompt, re.I))}
            print(f"[dryrun] {sid} {meta['ep']} 帧{meta['frames_snapped']} 锚={anchors}", flush=True)
            print(f"         {prompt[:200]}...", flush=True)
        print(f"[dryrun] {len(sids)} 镜，未提交", flush=True)
        return

    done = fail = skip = 0
    for i, sid in enumerate(sids, 1):
        st = prog["shots"].get(sid, {})
        if not a.force and (st.get("status") == "done" or output_exists(sid, st.get("ep", ""))):
            skip += 1
            print(f"[{i}/{len(sids)}] {sid} 跳过", flush=True)
            continue
        try:
            api, meta = gvt.build_one(sid)
            sk = next(k for k, v in api.items() if v["class_type"] == "SaveVideo")
            api[sk]["inputs"]["filename_prefix"] = f"相思苦/视频试跑/{prefix(sid, meta['ep'])}"
            (OUT / f"api_C12b_{sid}.json").write_text(
                json.dumps(api, ensure_ascii=False, indent=2), encoding="utf-8")
            pid = rs.submit_workflow(api, client_id=f"xiangsiku-c12b-{sid}")
            print(f"[{i}/{len(sids)}] {sid} 提交 pid={pid} 等待…", flush=True)
            rs.wait(pid, limit_min=15)
            ok = output_exists(sid, meta["ep"])
            prog["shots"][sid] = {"ep": meta["ep"], "status": "done", "prompt_id": pid,
                                  "frames": meta["frames_snapped"], "output_exists": ok}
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
