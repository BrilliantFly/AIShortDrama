#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 12 层新规重出 EP002 35 镜视频提示词（文本层，不烧卡）。

三规合一：
  ① 时长：沿用分镜 v2 的精算时长（源头已验收，≥3.0s，对白镜按台词实需），不另起分档；
     镜型档位仅作标注（对白/情绪反应/动作），真正时长以分镜 v2 为准。
  ② 表演节拍词：对白/情绪/反应镜在 detailed_description 注入时间锚词
     (a beat of silence / held gaze / slow reaction / a pause before speaking)，给 H3 留停顿与反应落点。
  ③ C12-b：中文烧字元指令「台词逐字为：「X」口型与台词逐字精准对齐…」换成
     `Spoken dialogue in Mandarin: X`（英文标记 + 台词中文，F82/F83），并加强禁字尾句三锚
     (spoken aloud / in Mandarin / no on-screen text)；OS/VO 镜保留 lips-closed 语义。

产出（不覆盖 v1）：
  - 13-媒体生产/视频提示词-v2新规.md      六段式 MOTION 文档（人类审阅）
  - 13-媒体生产/timeline_EP002_fl2v_v2.json  生成器消费 timeline（时长 + prompt 同步）
  - 13-媒体生产/视频试跑/C12契约-v2/api_v2_*.json  导演台 prompt 清单（C12 门可检）

用法：python gen_video_prompts_v2.py [--dryrun]
"""
import argparse
import json
import re
import sys
from pathlib import Path

PROJ = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦")
MD_STORY = PROJ / "剧集/EP002/分镜.md"
TL_V1 = PROJ / "13-媒体生产/timeline_EP002_fl2v.json"
TD = PROJ / "13-媒体生产/视频试跑/台词文本.json"
OUT_MD = PROJ / "13-媒体生产/视频提示词-v2新规.md"
OUT_TL = PROJ / "13-媒体生产/timeline_EP002_fl2v_v2.json"
OUT_API = PROJ / "13-媒体生产/视频试跑/C12契约-v2"

STRONG_TAIL = (
    "No on-screen text, no captions, no subtitles, no burned-in words of any language; "
    "the dialogue is spoken aloud in Mandarin Chinese only, all subtitles are added in post-production."
)
# OS/VO 镜尾句：嘴唇闭合/画外音，不能写 spoken aloud（语义冲突），改为 voice-over in Mandarin
VO_TAIL = (
    "No on-screen text, no captions, no subtitles, no burned-in words of any language; "
    "the voice-over is delivered in Mandarin Chinese only, all subtitles are added in post-production."
)
# 表演节拍词（按镜型）——注入 detailed_description，位置在 Style: 之前。
# 用 a beat of stillness 而非 held gaze：人物镜与物件插入镜都贴切（物件镜无"凝视"主体）。
BEAT_WORDS = {
    "对白": "A beat of silence before the line, then a slow reaction after the words land.",
    "情绪": "A beat of stillness, then a slow reaction settling in before the frame releases.",
    "反应": "A beat of silence, a slow reaction, the moment holding a moment longer.",
    "动作": "",  # 动作镜不注入停顿（保动作节奏）
}
FPS = 24


def load_story_meta():
    """从分镜 v2 读时长/镜型标注（beat/功能/对白），作为权威时长源。"""
    md = MD_STORY.read_text(encoding="utf-8")
    td = json.loads(TD.read_text(encoding="utf-8"))
    dlg_keys = {k for k in td if 101 <= int(k) <= 135}
    meta = {}
    for m in re.finditer(r"## SHOT-(S\d+)(.*?)(?=## SHOT-|\Z)", md, re.S):
        sid, blk = m.group(1), m.group(2)
        def f(pat):
            mm = re.search(pat, blk)
            return mm.group(1).strip() if mm else ""
        dur = float(f(r"- 时长：([\d.]+)") or 0)
        beat = f(r"- beat类型：(\S+)")
        func = f(r"- 镜头功能：(\S+)")
        has_dlg = sid[1:] in dlg_keys
        # 镜型档位：对白 > 情绪/反应（揭示/崩塌/和解 或 功能=收束/转折/揭示）> 动作
        if has_dlg:
            kind = "对白"
        elif beat in ("揭示", "崩塌", "和解") or func in ("收束", "转折", "揭示"):
            kind = "情绪"
        else:
            kind = "动作"
        meta[sid] = {"dur": dur, "beat": beat, "func": func,
                     "kind": kind, "dialogue": td.get(sid[1:], "")}
    return meta


def add_beat_words(desc, kind):
    """在 Style: 之前注入表演节拍词（幂等：已注入则跳过）。"""
    if kind == "动作" or not BEAT_WORDS[kind]:
        return desc
    if "A beat of silence" in desc or "A beat of stillness" in desc:
        return desc  # 幂等
    bw = BEAT_WORDS[kind]
    if "Style:" in desc:
        return desc.replace("Style:", bw + " Style:", 1)
    return desc.rstrip() + " " + bw


def c12b_spoken(desc):
    """F74/F82/F83：中文烧字元指令 → Spoken dialogue in Mandarin + 强禁字尾句。"""
    is_vo = bool(re.search(r"voice-over|off-screen voice", desc, re.I))
    # 完整版（含口型尾巴）——把 "X says, in character, 台词逐字为：「Y」…" 整体换成 "X speaks, in Mandarin: Y"
    desc = re.sub(
        r"(\w+) says, in character, 台词逐字为：「([^」]*)」口型与台词逐字精准对齐[，,、]?吐字清晰[、，,]?对白突出[。.]?",
        lambda m: f"{m.group(1)} speaks, in Mandarin: {m.group(2)}", desc)
    # 简版 "X says, in character, 台词逐字为：「Y」"
    desc = re.sub(
        r"(\w+) says, in character, 台词逐字为：「([^」]*)」",
        lambda m: f"{m.group(1)} speaks, in Mandarin: {m.group(2)}", desc)
    # 兜底：仍残留的裸台词逐字为（如 OS/VO 的 "…, 台词逐字为：「Y」"）
    desc = re.sub(r",?\s*台词逐字为：「([^」]*)」", lambda m: f", in Mandarin: {m.group(1)}", desc)
    # 剥 [Shot N] 元前缀
    desc = re.sub(r"^\[Shot \d+\]\s*", "", desc)
    # 强禁字尾句三锚（幂等）——OS/VO 用专用尾句，避免 spoken aloud 与 lips-closed 冲突
    if "no on-screen text" not in desc.lower():
        sep = "" if desc.rstrip().endswith((".", "!", "?")) else "."
        desc = desc.rstrip() + sep + " " + (VO_TAIL if is_vo else STRONG_TAIL)
    return desc


def video_layer_prompt(full_prompt, kind):
    """六段式源 → 导演台纯 prompt：只取 detailed_description + 节拍词 + C12-b。"""
    for line in full_prompt.split("\n"):
        if line.startswith("detailed_description:"):
            desc = line.split(":", 1)[1].strip()
            desc = add_beat_words(desc, kind)
            desc = c12b_spoken(desc)
            return desc
    return full_prompt


def update_sixsegment(full_prompt, kind):
    """更新六段式源文档的 detailed_description 行（供人类审阅，保留 meta 段）。"""
    lines = []
    for line in full_prompt.split("\n"):
        if line.startswith("detailed_description:"):
            desc = line.split(":", 1)[1].strip()
            desc = add_beat_words(desc, kind)
            desc = c12b_spoken(desc)
            lines.append("detailed_description: " + desc)
        else:
            lines.append(line)
    return "\n".join(lines)


def fmt_dur(sec):
    frames = int(round(sec * FPS))
    return f"{sec:.1f} 秒（生成档 {frames} 帧 / {frames/FPS:.3f}s）"


def main():
    ap = argparse.ArgumentParser(description="按 12 层新规重出 EP002 视频提示词（文本层，不烧卡）")
    ap.add_argument("--dryrun", action="store_true", help="只打印统计，不落盘")
    a = ap.parse_args()

    meta = load_story_meta()
    tl = json.loads(TL_V1.read_text(encoding="utf-8"))
    shots = tl["timeline_data"]["shots"]
    assert len(shots) == len(meta) == 35, f"镜数不一致 timeline={len(shots)} story={len(meta)}"

    new_shots, api_items, md_blocks = [], [], []
    for s in shots:
        sid = s["shot"].replace("SHOT-", "")
        m = meta[sid]
        vprompt = video_layer_prompt(s["prompt"], m["kind"])
        src6 = update_sixsegment(s["prompt"], m["kind"])
        # timeline v2：时长同步分镜 v2
        ns = dict(s)
        ns["durationSec"] = round(m["dur"], 4)
        ns["prompt"] = src6
        new_shots.append(ns)
        api_items.append({"id": f"MOTION-{sid}", "shot": sid,
                          "kind": m["kind"], "dur": m["dur"],
                          "prompt": vprompt})
        md_blocks.append((sid, m, ns, vprompt, s["startImage"]))

    if a.dryrun:
        from collections import Counter
        c = Counter(x["kind"] for x in api_items)
        print(f"[dryrun] 镜数={len(api_items)} 时长合计={sum(x['dur'] for x in api_items):.1f}s "
              f"镜均={sum(x['dur'] for x in api_items)/len(api_items):.2f}s 镜型={dict(c)}")
        for x in api_items[:3]:
            print(f"  {x['id']} [{x['kind']}] {x['prompt'][:160]}...")
        print("[dryrun] 未落盘")
        return

    # 落盘 timeline v2
    tl["timeline_data"]["shots"] = new_shots
    tl["note"] = "v2 新规：时长同步分镜 v2（≥3s）；detailed_description 注入表演节拍词 + C12-b spoken 台词 + 强禁字尾句三锚。未烧卡。"
    OUT_TL.write_text(json.dumps(tl, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 落盘导演台 prompt 清单（C12 门可检）
    OUT_API.mkdir(parents=True, exist_ok=True)
    (OUT_API / "导演台prompt清单-v2.json").write_text(
        json.dumps(api_items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 落盘六段式提示词文档 v2
    doc = ["# EP002 视频提示词 · v2 新规版（2026-12-11，文本层未烧卡）", ""]
    doc += [
        "> 依据：12 层新规（时长分档 + 表演节拍词 + C12-b）+ 分镜 v2 精算时长。",
        "> 时长：沿用分镜 v2（镜均 3.24s，对白镜按台词实需），不另起分档；镜型标注仅作审阅参考。",
        "> 台词：中文烧字元指令已换 `Spoken dialogue in Mandarin: X`，加强禁字尾句三锚；OS/VO 保留 lips-closed。",
        "> 表演：对白/情绪/反应镜注入 `a beat of silence / a beat of stillness / slow reaction`（物件镜用 stillness 避免无主体的凝视）；动作镜不注入停顿。",
        "> OS/VO：嘴唇闭合/画外音镜用专用尾句 `voice-over is delivered in Mandarin`，不与 spoken aloud 冲突。",
        "> 路线：fl2v 首帧像素锁；参考图槽位同 v1；本版为**文本层重出，未提交 ComfyUI 烧卡**。",
        "> 生成器：`timeline_EP002_fl2v_v2.json`；C12 门检查：`视频试跑/C12契约-v2/导演台prompt清单-v2.json`。",
        "",
    ]
    for sid, m, ns, vprompt, start in md_blocks:
        doc += [f"## MOTION-{sid} · {m['beat']}/{m['func']} · {m['kind']}镜", ""]
        doc += [f"- 分镜：SHOT-{sid}", f"- 时长：{fmt_dur(m['dur'])}",
                "- 生成方式：图生视频（fl2v，首帧像素锁）",
                f"- 镜型档位：{m['kind']}（beat={m['beat']}，功能={m['func']}）",
                f"- 起始帧：{start}",
                f"- 终点：（见分镜 v2 SHOT-{sid}）", ""]
        doc += ["### 可复制提示词（导演台纯 prompt，已剥六段式元描述）", f"> {vprompt}", ""]
    OUT_MD.write_text("\n".join(doc) + "\n", encoding="utf-8")

    print(f"[完成] 35 镜重出：{OUT_MD.name} / {OUT_TL.name} / 导演台prompt清单-v2.json")
    print(f"[统计] 总时长 {sum(x['dur'] for x in api_items):.1f}s，镜均 "
          f"{sum(x['dur'] for x in api_items)/len(api_items):.2f}s；镜型 "
          f"{dict(__import__('collections').Counter(x['kind'] for x in api_items))}")


if __name__ == "__main__":
    main()
