#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 12-视频提示词 产出的 视频提示词.md（MOTION-* 块）装配成 H3 导演台可装载的 timeline JSON。

定位：这是「生产装配器」，补上 md_to_h3_lint.py（校验视图）与真实装载格式之间的缺口。
同一条 MOTION 真值按生产路线输出两种不同方向：

- fl2v（首帧像素锁）：shots[] schema（startImage/durationSec/prompt）。
  · 音色是伪能力：refAudios 全部剥离并逐条告警，音色靠「首帧画面 + 角色命名 + 台词文本」。
  · 不写中文锁帧句（latent 已锁首帧）；场景锁必须前置进每段 prompt（--scene-bible），
    因为 fl2v 导演台 user_prompt = shot.prompt 时 global.prompt 完全不进模型。
  · startImage 必须是相对 input 根的全路径（--image-root 前缀），不认 subfolder。
  · 帧数会被导演台 snap 到 17k+5，时长不在 {4.25,4.96,...,9.21}s 网格上会告警。
- r2v（参考注入）：segments[] schema（length/refs/refAudios）。
  · refAudios 真注入音色；refs[].index 1-based、refAudios 不带 index 字段。
  · 场景圣经走 global.prompt + commonEnabled=true（--scene-bible）；
    不传则 global_prompt 留空（单段提交档）。
  · length = round(时长*24)，必须为 17 的倍数（ctx=22），否则报错并给最近合法值。

机械门（两条路线共用）：
  Σ r2v length == totalFrames；每段 ≤1 句台词（2026-12-12 口径订正：只数 detailed_description
    台词直引，豁免整体大写标识符「IMG-LOC-xxx」及 detailed/soundscape 同一句双写；
    仍拦 detailed 内塞多句不同台词，防 H3 吞字）；
  refAudios 一镜 ≤1 条；音频/图片文件在 --input-root 下真实存在（给了才查）；
  出现 <d> 标签即告警（本机导演台 Qwen3-VL 不认 API 方言）。
  --strict 时任何 gate error 以非零码退出。

用法：
  python export_h3_timeline.py 视频提示词.md --route fl2v -o timeline.json \
      [--image-root EP001/frames] [--scene-bible 场景圣经.txt] [--input-root DIR] [--strict]
  python export_h3_timeline.py 视频提示词.md --route r2v -o timeline.json \
      [--scene-bible 场景圣经.txt] [--input-root DIR] [--strict]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

MOTION_RE = re.compile(r"^##\s+MOTION-(?P<id>[\w-]+)\s*·\s*(?P<title>.+?)\s*$", re.MULTILINE)
# 兼容两种时长行（2026-12-10 F50）：
#   旧式 `- 时长：5s` / `- 时长：4.25s`
#   N12 实战产物 `- 时长：3.0 秒（生成档 73 帧 / 3.042s，网格对齐）`
# 单位 s/秒 均可，行尾允许括号尾注；权威帧数由 FRAMES_RE 单独取。
DURATION_RE = re.compile(
    r"^-\s*时长：\s*(?P<n>\d+(?:\.\d+)?)\s*(?:s|秒)(?=$|[（(])(?P<tail>.*)$", re.MULTILINE)
# 「生成档 N 帧」是 fl2v grid权威值（N%17==5）；开头展示秒数只是取整，
# 反推帧数会误报越界（3.0s→72 帧非 17k+5，而实际 73 帧合法）。优先取此值。
FRAMES_RE = re.compile(r"生成档\s*(?P<f>\d+)\s*帧")
SHOT_RE = re.compile(r"^-\s*分镜：\s*(\S+?)\s*$", re.MULTILINE)
MODE_RE = re.compile(r"^-\s*生成方式：\s*(.+?)\s*$", re.MULTILINE)
REFS_LINE_RE = re.compile(r"^-\s*输入参考图：\s*(.+?)\s*$", re.MULTILINE)
AUDIO_LINE_RE = re.compile(r"^-\s*参考音频：\s*(.+?)\s*$", re.MULTILINE)
FILE_IN_BOOK = re.compile(r"《([^》]+)》")
REF_ENTRY_RE = re.compile(
    r"(?P<plan>[A-Za-z][\w-]*)\s*（顺序：(?P<order>\d+)）\s*·\s*(?P<label>[^《（]+)")
AUDIO_PATH_RE = re.compile(r"REF-[\w-]+（顺序：\d+）\s*·\s*(?P<path>\S+?)《")
AUDIO_ORDER_RE = re.compile(r"REF-[\w-]+（顺序：(?P<n>\d+)）")
CURLY_QUOTE = "「"
PROMPT_BODY_RE = re.compile(r"^###\s*可复制提示词\s*$", re.MULTILINE)

# fl2v shots[] 路径按官方公式把帧数 snap 到 17k+5（_duration_to_minimax_frames）
# → 时长网格 (17k+5)/24 秒；segments[]（r2v）则是 17 倍数档，两者口径不同不要混用
FL2V_GRID = [round((17 * k + 5) / 24, 3) for k in range(1, 10)]


def strip_quote(text: str) -> str:
    """去掉可复制提示词每行的 '> ' 前缀标记。"""
    out = []
    for line in text.splitlines():
        out.append(re.sub(r"^>\s?", "", line))
    return "\n".join(l for l in out if l.strip()).strip()


def split_motions(md: str) -> list[dict]:
    marks = list(MOTION_RE.finditer(md))
    out = []
    for i, m in enumerate(marks):
        seg = md[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(md)]
        dur = DURATION_RE.search(seg)
        frm = FRAMES_RE.search(seg) if dur else None
        shot = SHOT_RE.search(seg)
        mode = MODE_RE.search(seg)
        refs_line = REFS_LINE_RE.search(seg)
        audio_line = AUDIO_LINE_RE.search(seg)
        pb = PROMPT_BODY_RE.search(seg)
        prompt = ""
        if pb:
            nxt = seg.find("## ", pb.end())
            prompt = strip_quote(seg[pb.end(): nxt if nxt != -1 else len(seg)])
        out.append({
            "id": "MOTION-" + m.group("id"),
            "title": m.group("title"),
            "shot": shot.group(1) if shot else "",
            # 权威帧数优先：有「生成档 N 帧」用 N/24，否则退回展示秒数（F50）
            "duration": (int(frm.group("f")) / 24 if frm else float(dur.group("n"))) if dur else None,
            "mode": mode.group(1).strip() if mode else "",
            "refs_line": refs_line.group(1).strip() if refs_line else "",
            "audio_line": audio_line.group(1).strip() if audio_line else "",
            "prompt": prompt,
        })
    return out


def parse_refs(line: str) -> list[dict]:
    """解析 输入参考图 行：PLAN-X（顺序：n）· 标签《FILE》（…）。"""
    refs = []
    if not line or line.startswith("无"):
        return refs
    for chunk in re.split(r"[；;]", line):
        chunk = chunk.strip().rstrip("。")
        if not chunk:
            continue
        fm = FILE_IN_BOOK.search(chunk)
        em = REF_ENTRY_RE.match(chunk)
        if not fm:
            continue
        refs.append({
            "plan": em.group("plan") if em else "",
            "order": int(em.group("order")) if em else len(refs) + 1,
            "label": em.group("label").strip() if em else "",
            "file": fm.group(1),
        })
    refs.sort(key=lambda r: r["order"])
    return refs


def parse_audios(line: str) -> list[dict]:
    """解析 参考音频 行（兼容 VID-27 带路径与旧式「Audio n」两种写法）。
    VID-27 行的字段内也有「；」（控制：…；不得控制：…），不能按「；」盲切——
    每条以 REF- 开头，先按 REF- 边界切块；无 REF- 的旧式整行算一条。"""
    audios = []
    if not line or line.startswith("无"):
        return audios
    if "REF-" in line:
        chunks = [c.strip().rstrip("。") for c in re.split(r"(?=REF-)", line) if c.strip()]
    else:
        chunks = [line.strip().rstrip("。")]
    for chunk in chunks:
        if not chunk:
            continue
        pm = AUDIO_PATH_RE.search(chunk)
        om = AUDIO_ORDER_RE.search(chunk)
        if pm:
            audios.append({"order": int(om.group("n")) if om else len(audios) + 1,
                           "file": pm.group("path"), "raw": chunk})
        else:
            audios.append({"order": len(audios) + 1, "file": "", "raw": chunk})
    audios.sort(key=lambda a: a["order"])
    return audios


ID_TOKEN_RE = re.compile(r"^[A-Z][A-Z0-9_-]+$")


def _dialogue_lines(text: str) -> list[str]:
    """从一段 prompt 文本里抽出真正的台词直引，排除标识符与子串重复。"""
    out: list[str] = []
    for q in re.findall(r"「([^」]*)」", text):
        s = q.strip()
        if not s or ID_TOKEN_RE.match(s):
            continue  # 「IMG-LOC-xxx」「PLAN-xxx」等标识符不是台词
        if any(s in kept or kept in s for kept in out):
            continue  # 同一句在画面/声音两处复写，或被绰号包含 → 只算一句
        out.append(s)
    return out


def check_dialogue_budget(prompt: str, errors: list[str], uid: str) -> None:
    """一段 = 一句台词。按字段语义计数，豁免合法的复写与标识符（2026-12-12 口径订正）。

    旧实现裸数整段「」字符（count>2 即 FAIL），但六段式模板合法地在
    detailed_description（画面口型）与 overall_soundscape（声音轨）各写一次同一句台词，
    再叠加地点标记「IMG-LOC-xxx」与绰号短引号，必然误杀。新口径只看台词真值字段：
    优先 detailed_description 的「」，其为空时回退 overall_soundscape / summary；
    排除全大写标识符；对同一句/子串去重。原意（防一段塞多句台词）不变。
    """
    det = ""
    snd = ""
    summ = ""
    for line in prompt.splitlines():
        if line.startswith("detailed_description:"):
            det += line.split(":", 1)[1]
        elif line.startswith("overall_soundscape:"):
            snd += line.split(":", 1)[1]
        elif line.startswith("summary:"):
            summ += line.split(":", 1)[1]
    # 台词真值取 detailed_description；空则回退声音轨，再空回退 summary（兼容旧 fixture）
    lines = _dialogue_lines(det) or _dialogue_lines(snd) or _dialogue_lines(summ)
    if len(lines) > 1:
        errors.append(f"{uid}: 一段含 {len(lines)} 句不同台词（{lines[:3]}），"
                      f"机械门要求每段 ≤1 对（≤2 个字符）——多台词须回分镜拆镜")


def check_dialect(prompt: str, warnings: list[str], uid: str) -> None:
    if re.search(r"</?d\b", prompt, re.IGNORECASE):
        warnings.append(f"{uid}: prompt 含 <d> 标签——本机导演台 Qwen3-VL 不认 API 方言，"
                        f"整句塞 <d> 会导致台词不落地（本机方言应「」直引）")


def file_ok(image_root: pathlib.Path | None, rel: str) -> bool | None:
    if image_root is None:
        return None
    return (image_root / rel).exists()


def export_fl2v(motions: list[dict], args, warnings: list[str], errors: list[str]) -> dict:
    shots = []
    for m in motions:
        uid = m["id"]
        if m["duration"] is None:
            errors.append(f"{uid}: 缺「时长」字段，无法定 durationSec")
            continue
        refs = parse_refs(m["refs_line"])
        start = refs[0] if refs else None
        if start is None:
            errors.append(f"{uid}: fl2v 必须有起始帧（输入参考图第 1 项），当前缺失")
        image_root = pathlib.Path(args.image_root) if args.image_root else None
        rel = (str(image_root / start["file"]).replace("\\", "/")
               if image_root else start["file"] if start else "")
        if start:
            ok = file_ok(pathlib.Path(args.input_root) if args.input_root else None, rel)
            if ok is False:
                errors.append(f"{uid}: startImage 不存在：{rel}（相对 input 根）")
        frames = round(m["duration"] * 24)
        if frames % 17 != 5:
            warnings.append(
                f"{uid}: 时长 {m['duration']}s = {frames} 帧，不在 17k+5 网格；"
                f"导演台会 snap（合法档 {FL2V_GRID[:4]}…{FL2V_GRID[-1]}s），字幕轴须按 snap 后重算")
        prompt = m["prompt"]
        if args.scene_bible and args.scene_bible.strip():
            prompt = args.scene_bible.strip() + "\n" + prompt
        if not prompt:
            errors.append(f"{uid}: 缺「### 可复制提示词」正文")
        check_dialogue_budget(prompt, errors, uid)
        check_dialect(prompt, warnings, uid)
        audios = parse_audios(m["audio_line"])
        for a in audios:
            warnings.append(f"{uid}: 剥离参考音频「{a['raw'][:50]}…」——fl2v 无音频输入，"
                            f"音色靠画面+命名+台词文本；逐字贴真声走 source 档 TTS 补配 + mux")
        extra = [r for r in refs[1:]]
        if extra:
            warnings.append(f"{uid}: fl2v 段 refs 被导演台剥离重建为仅 index0 首帧，"
                            f"{len(extra)} 张参考（{', '.join(r['plan'] for r in extra)}）不会进模型——"
                            f"身份由首帧画面自带，若身份不足应改走 r2v")
        if re.search(r"待续接", m["mode"] + m["refs_line"]):
            errors.append(f"{uid}: 标记为待续接（未取得上一段实际尾帧），fl2v 装载后必然漂移，不可提交")
        shots.append({
            "id": uid,
            "shot": m["shot"],
            "durationSec": m["duration"],
            "startImage": rel,
            "prompt": prompt,
        })
    return {
        "route": "fl2v",
        "note": "fl2v 首帧像素锁：refAudios 已剥离（伪能力）；场景锁已前置进每段 prompt；"
                "startImage 为相对 input 根的全路径。",
        "timeline_data": {
            "shots": shots,
            "output": {"exportMode": "segments"},
        },
    }


def export_r2v(motions: list[dict], args, warnings: list[str], errors: list[str]) -> dict:
    segments = []
    total = 0
    image_root = pathlib.Path(args.input_root) if args.input_root else None
    for m in motions:
        uid = m["id"]
        if m["duration"] is None:
            errors.append(f"{uid}: 缺「时长」字段，无法定 length")
            continue
        frames = round(m["duration"] * 24)
        if frames % 17 != 0:
            fix = round(frames / 17) * 17
            errors.append(
                f"{uid}: length {frames} 不是 17 的倍数（ctx=22 机械门）；"
                f"最近合法值 {fix} 帧 ≈ {fix/24:.2f}s，改镜长请回分镜阶段")
        total += frames
        refs = parse_refs(m["refs_line"])
        refs_out = []
        for r in refs:
            rel = r["file"]
            ok = file_ok(image_root, rel)
            if ok is False:
                errors.append(f"{uid}: refs 文件不存在：{rel}")
            refs_out.append({"index": r["order"], "imageFile": rel, "label": r["label"]})
        if not refs_out:
            warnings.append(f"{uid}: 无输入参考图（文生视频档）——r2v 音色/身份锚点全部依赖 prompt 文本")
        audios = parse_audios(m["audio_line"])
        audios_out = []
        for a in audios:
            if not a["file"]:
                errors.append(
                    f"{uid}: 参考音频「{a['raw'][:50]}…」无路径——按 VID-27 行格式回填 "
                    f"REF-<slot>（顺序：n）· <音频路径>《名称》（…），路径照抄《视觉设定.md》声音参考行")
                continue
            ok = file_ok(image_root, a["file"])
            if ok is False:
                errors.append(f"{uid}: refAudios 文件不存在：{a['file']}")
            audios_out.append({"audioFile": a["file"]})  # 机械门：refAudios 不带 index 字段
        if len(audios_out) > 1:
            errors.append(f"{uid}: refAudios {len(audios_out)} 条——机械门一镜只挂说话人那一条，"
                          f"两说话人交替应回分镜拆正反打")
        prompt = m["prompt"]
        check_dialogue_budget(prompt, errors, uid)
        check_dialect(prompt, warnings, uid)
        segments.append({
            "id": uid,
            "shot": m["shot"],
            "length": frames,
            "durationSec": m["duration"],
            "prompt": prompt,
            "refs": refs_out,
            "refAudios": audios_out,
        })
    tl: dict = {"segments": segments, "output": {"exportMode": "segments"}}
    if args.scene_bible and args.scene_bible.strip():
        tl["global"] = {"prompt": args.scene_bible.strip(), "commonEnabled": True}
        warnings.append("场景圣经档：global.prompt+commonEnabled=true（r2v 批量锁场景）；"
                        "不要与「global_prompt 留空」档混用")
    else:
        warnings.append("global_prompt 留空（单段提交档）——每段 prompt 须自带完整场景描述，"
                        "否则跨镜场景漂移")
    return {
        "route": "r2v",
        "totalFrames": total,
        "timeline_data": tl,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="MOTION md → H3 导演台 timeline JSON（fl2v/r2v 双路线）")
    ap.add_argument("md", type=pathlib.Path)
    ap.add_argument("--route", choices=("fl2v", "r2v"), required=True)
    ap.add_argument("-o", "--out", type=pathlib.Path, required=True)
    ap.add_argument("--image-root", default="",
                    help="fl2v startImage 前缀（相对 input 根的全路径目录，如 EP001/frames）")
    ap.add_argument("--scene-bible", default="",
                    help="场景圣经文本或文件路径：fl2v 前置进每段 prompt / r2v 写 global.prompt")
    ap.add_argument("--input-root", default="",
                    help="ComfyUI input 根目录；给了才做文件存在性检查")
    ap.add_argument("--strict", action="store_true", help="任何 gate error 非零退出")
    args = ap.parse_args()

    bible = args.scene_bible
    if bible and pathlib.Path(bible).exists():
        bible = pathlib.Path(bible).read_text(encoding="utf-8")
    args.scene_bible = bible

    md = args.md.read_text(encoding="utf-8")
    motions = split_motions(md)
    if not motions:
        print("FAIL: 未找到任何 ## MOTION-* 段", file=sys.stderr)
        return 1

    warnings: list[str] = []
    errors: list[str] = []
    doc = (export_fl2v if args.route == "fl2v" else export_r2v)(motions, args, warnings, errors)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"路线 {args.route}：装配 {len(motions)} 个 unit → {args.out}")
    for w in warnings:
        print("WARN:", w)
    for e in errors:
        print("GATE-FAIL:", e)
    if errors and args.strict:
        print(f"FAIL: {len(errors)} 条机械门未过（--strict）", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
