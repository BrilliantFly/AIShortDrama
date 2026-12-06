#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
csv_to_timeline.py
把分镜表 (shotlist CSV) 机械装配成 H3 导演台的 timeline_data。

路线：novelist + drama + vibe + H3 导演台（默认 fl2v 首帧像素锚；r2v 亦支持）
由底座 workflow 的 taskType 自动切换：含 fl2v 走首帧单槽契约，否则走 r2v 四槽语义。

设计原则
--------
1. 不改工作流拓扑：只替换 MiniMaxH3Director 节点 widgets_values 里的
   timeline_data 字符串，以及随之变化的 totalFrames / seed。
   不增删节点、不碰连线、不动 UNET / 采样器 / 分辨率。
   另外做两处「底座残留规范化」：把 timeline_data 里 video/sourceWidth 等
   尺寸同步成 output 的分辨率（通用02 母版残留 960x544），以及按输出副本
   重设 SaveVideo 前缀。二者都可用 --save-prefix 覆盖。
2. 不覆盖权威原件：--out 必须是一个新路径，脚本强制检查。
3. <Picture N> 槽位固定语义、绝不重排（缺图就留空槽，不把后面的号往前挪）：
     1 = 每镜关键帧（vibe 漫画格，每镜换）
     2 = 角色定妆板（全片固定）
     3 = 场景板（同场景固定）
     4 = 服装配对板（全片固定；只锁服装细节，**不含站位**——站位见 blocking 列）
   Audio 1..3 = 角色参考音色（generate 双声线档可挂多条，见 ref_voice_2/3）。
4. 同 continuity_group 一次提交：一个组生成一份工作流，
   否则 22 帧 latent 接力失效、场景乱跳。
   （实跑 A 方案「每镜独立出片 + ffmpeg xfade」请用 --per-shot，见下。）
5. 脚本只做机械翻译 + 体检，不隐式改写画风词。
   画风冲突以 WARN 形式报出，由人在 CSV 里改（避免"改了不知道改了啥"）。

实跑回灌（2026-11-30 更新：fl2v 与 r2v 规则**不互通**，勿照抄；来源 <资料库根>/7_经验库/）
---------------------------------------------------------------------------
* refs 引用：
  - r2v：导演台 **0 基**（<Picture 1>=index 0），imageFile 只写文件名、目录进
    subfolder；换导演台版本用 --ref-base 1 切回，并用已知身份板单镜实测。
  - fl2v：**只有 index0 首帧槽**，genImage.imageFile 写**相对 ComfyUI input 的
    全路径**（如 EP001/frames/SHOT-004.png）。上游 load_reference_tensor() 只拼
    imageFile、不认 subfolder；只写文件名会报「Generation segment image could
    not be loaded」。
  ⚠️ refAudios 恒 0 基，不随 --ref-base 改；fl2v 下恒空。
* 场景锁定：
  - r2v generate 档：global.prompt + global.commonEnabled=True 才把场景圣经拼进
    每镜（prompt_batch 强制 editMode=segment，留空 = 无锁定），用 --scene-bible 注入。
  - fl2v：**没有 commonEnabled 合并动作**。段有 prompt 时 global.prompt 完全不进
    模型（build_fl2v_director_plan 里 `user_prompt = shot.prompt or fallback`）。
    本脚本把 --scene-bible **逐字前置到每段 prompt**（公共前缀），否则静默失效。
* refAudioStamp：r2v 同名替换音频会命中缓存造成 8 秒「假完成」，按音频
  md5[:10]+size 生成指纹戳写入 timeline 顶层破缓存、不进提示词；fl2v 下
  refAudios 恒空，不生成此字段。
* 双声线：r2v generate 档双人镜挂双板 + 双 <Audio>，CSV 用 ref_voice /
  ref_voice_2 / ref_voice_3 声明，按声明顺序进 refAudios（0 基）。fl2v 下
  refAudios 恒空、音色靠段 prompt 的台词句 + Audio 标签驱动，ref_voice 仅作上游记录。
* 对白节奏：两档都生效（--dialogue-pace，默认开）。r2v 挂音色时注入首句起点 +
  0.3~0.5s 接话；fl2v 在 audio_tag=reference 时把「逐字台词」提为 On-screen
  dialogue 行再注入节奏（2026-11-30 前 fl2v 走早退，此参数曾是死参数）。
* seed 列生效：--seed 优先；不传则取本组第一行 seed 列；再无则沿用底座值。

用法
----
  # 只体检，不写文件（出片前的门禁）
  python csv_to_timeline.py --check-only

  # 常规装配（默认 0 基引用 + 自动场景锁建议）
  python csv_to_timeline.py --csv shotlist.csv --out out/H3-vibe-G01.json \
      --scene-bible scene_bible.txt --input-root "$COMFYUI_ROOT/input"

  # 每镜独立出片（实跑 A 方案：每镜一份单段 workflow，供 render_submit 逐镜提交 + xfade 拼接）
  python csv_to_timeline.py --csv shotlist.csv --out out/shots/G.json --per-shot \
      --scene-bible scene_bible.txt

  # 换导演台版本切回 1 基引用（务必先单镜实测）
  python csv_to_timeline.py --csv shotlist.csv --out out/x.json --ref-base 1

  # A1：同一份 CSV 装配 01 预览 + 02 出片两份副本，并自动校验 segments 与拓扑一致
  python csv_to_timeline.py --csv shotlist.csv --dual --out out/H3-vibe-G01.json

  # A1：事后独立复验两份副本（N11 审片结论对 02 是否有效）
  python csv_to_timeline.py --compare out/x_preview.json out/x_final.json
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from paths import default_input_root  # 跨电脑可移植：env COMFYUI_ROOT > 探测 > 回退
from blocking import (  # noqa: E402
    blocking_phrase,
    blocking_syntax_errors,
    cross_shot_jumps,
    cut_inheritance_errors,
    extract_dialogue,
    needs_blocking,
    parse_blocking,
    sides_conflict,
    solo_missing_anchor,
)

# ---------------------------------------------------------------- 常量配置

BASE = Path(__file__).resolve().parent

DEFAULT_CSV = BASE / "shotlist_vibe_template.csv"
# fl2v 唯一底座 = 通用00（首帧像素锁 · 960×544 / 12step）——与手册「0. 当前实际路径总表」
# 的「出片底座（N9 默认 --workflow）」一致。r2v 的通用01/02/03/04 属另一条路线，
# 本方案不用（双版本规则不互通）。2026-11-30 目录重组时顺带修正此处历史不一致。
#
# 【2026-11-30 底座切换 · 实测依据】
# 通用00 底座的 timelineMode='fl2v'、global.taskType='fl2v — 首尾帧生视频'。
# 导演台源码（ComfyUI_MiniMaxH3_Director/director/）对 fl2v 段的取帧路径与 r2v 完全不同：
#   · gen_timeline._fl2v_image_raw(seg,0)：优先 startImage → genImage.imageFile → refs[0]
#   · plan.load_reference_tensor()：只用 imageFile 拼 input 目录，**不认 subfolder**
#   · plan.segment_refs_for_context()：fl2v 的多槽 refs 会被剥离重建，4 槽语义在 fl2v 无效
# 所以脚本按底座 taskType 自动切换段契约（见 build_segment / build_prompt 的 fl2v 分支）。
DEFAULT_WORKFLOW = BASE / "工作流底座" / "01-fl2v" / "H3-通用00-快出预览-fl2v-12step-960x544.json"
DEFAULT_INPUT_ROOT = default_input_root()

# --dual 的 01 预览底座（2026-12-03 切换）。
# 预览档 = PikaTurbo 4step（LoRA pika_h3_flex_turbo_4step_ref2va_lite_r32），
#   依据：v39 余温全片 17 段 4step 实测通过，身份/构图/口型无漂移，46 分钟出全片。
# 出片档 = DEFAULT_WORKFLOW 的 12step 全量去噪，保持不动。
# 两档 timeline 语义一致（字段顺序相同，仅 steps 与 LoRA 节点不同），
#   --dual 的 compare_topology 差异属渲染档预期（脚本已按 NOTE 处理），
#   compare_timelines 仍逐字段校验 segments 一致。
DEFAULT_PREVIEW_WORKFLOW = BASE / "工作流底座" / "01-fl2v" / "H3-通用00-快出预览-fl2v-PikaTurbo-4step-960x544.json"

# fl2v 段级 taskType。导演台 resolve_task_key() 以「 — 」前的词为准，
# 取 'fl2v' 才会走 _fl2v_image_raw / build_fl2v_director_plan 的首尾帧取帧路径。
FL2V_TASK_TYPE = "fl2v — 首尾帧生视频(First-Last Frame)"

# 路径契约（A2 定线）：shotlist.csv 里一律写相对 input/ 根的
# <项目>/<类别>/<文件名>。类别与列一一对应，杜绝 frames_v4/ 与裸文件名。
# 校验为 ERROR 级：照旧命名填表会静默通过体检、直到 ComfyUI 加载才暴露。
PATH_CONTRACT = {
    "frame_key":        ("frames",  {".png", ".jpg", ".jpeg", ".webp"}),
    "ref_role_sheet":   ("chars",   {".png", ".jpg", ".jpeg", ".webp"}),
    "ref_scene_plate":  ("scenes",  {".png", ".jpg", ".jpeg", ".webp"}),
    "ref_costume_pair": ("props",   {".png", ".jpg", ".jpeg", ".webp"}),
    "ref_voice":        ("voices",  {".wav", ".mp3", ".flac", ".m4a"}),
    "ref_voice_2":      ("voices",  {".wav", ".mp3", ".flac", ".m4a"}),
    "ref_voice_3":      ("voices",  {".wav", ".mp3", ".flac", ".m4a"}),
}

# 官方 Ref2VA 六段式，段尾 Audio 标签。顺序不可改。
PROMPT_SECTIONS = [
    "subject_definitions",
    "summary",
    "retention_analysis",
    "detailed_description",
    "overall_soundscape",
    "non_diegetic_music",
]

# 固定槽位：(Picture 序号 1..4, CSV 列名, 职责说明)。序号即 prompt 里的 <Picture N>，
# 真正的 refs[].index 由 --ref-base 换算（默认 0 基 = 序号-1）。绝不重排、缺图留空槽。
REF_SLOTS = [
    (1, "frame_key",         "每镜关键帧 / vibe 漫画格"),
    (2, "ref_role_sheet",    "角色定妆板"),
    (3, "ref_scene_plate",   "场景板"),
    (4, "ref_costume_pair",  "服装配对板（服装细节；不含站位）"),
]

# 声线槽：按声明顺序进 refAudios，恒 0 基（与图片基数无关）。
VOICE_COLUMNS = ("ref_voice", "ref_voice_2", "ref_voice_3")

# 站位契约列（2026-11-30 新增，可选列）。
# 格式：'<角色名> frame LEFT foreground; <角色名> frame RIGHT midground'
# 语义是**绝对画面坐标**（观众视角），不是"甲在乙左边"这类相对关系——
# 相对关系在模型重绘时会被重新解算，绝对坐标才能逐镜核对。
# 为什么进 CSV：分镜.md 的「对位」是抽象的世界坐标描述，19 字段契约里原本
# **没有任何列能承接它**，于是站位信息在进入出图前就整段丢失（"站位经常不对"的根因）。
BLOCKING_COLUMN = "blocking"

REQUIRED_COLUMNS = (
    ["shot_id", "continuity_group", "length_frames", "frame_key", "audio_tag"]
    + PROMPT_SECTIONS
    + [c for _, c, _ in REF_SLOTS]
    + ["ref_voice", "negative_prompt"]
)

# widgets_values 索引（经 6 个 EP001 出片工作流实证）
W_SEED = 4
W_FRAMERATE = 6
W_TOTALFRAMES = 10
W_TIMELINE = 11   # timeline_data JSON 字符串

# 对白节奏（generate 档；实跑 v4 定版：删掉音节读满与句末留白，避免字级碎片与 2s 空档）
PACE_GLOBAL = (
    "dialogue_direction: Natural connected conversational speech, smooth and low; "
    "words flow continuously within each line with only brief pauses between phrases; "
    "replies follow closely without long silent gaps. Do not rush, do not clip the words."
)

# 画风冲突词（中英双语，覆盖英文模板）
COMIC_NEG_BAD = ("卡通", "动画感", "cartoon", "anime", "animated", "animation")
LIVE_PROMPT_BAD = ("真人实拍", "film grain", "photoreal", "photographic", "live action", "realistic photo")


# ---------------------------------------------------------------- 工具函数

def out(msg: str) -> None:
    print(msg, flush=True)


def die(msg: str) -> None:
    print(f"[ERROR] {msg}", file=sys.stderr, flush=True)
    sys.exit(2)


def split_input_path(rel: str) -> tuple[str, str]:
    """<项目>/<类别>/<文件名> → (subfolder, imageFile)。实机引用分开两字段。"""
    p = (rel or "").replace("\\", "/").strip()
    if not p:
        return "", ""
    if "/" in p:
        sub, name = p.rsplit("/", 1)
        return sub, name
    return "", p


def ref_obj(slot: int, rel_path: str, base: int) -> dict:
    """slot=<Picture N> 的 N；base=0 → index=N-1，base=1 → index=N。"""
    sub, name = split_input_path(rel_path)
    return {
        "index": slot - 1 + base,
        "imageFile": name,
        "fileName": name,
        "type": "input",
        "subfolder": sub,
    }


def voice_obj(rel_path: str, index: int) -> dict:
    """声线槽恒 0 基；index 为声明顺序 0,1,2。"""
    sub, name = split_input_path(rel_path)
    return {
        "index": index,
        "audioFile": name,
        "fileName": name,
        "type": "input",
        "subfolder": sub,
    }


def ref_audio_stamp(audios: list[dict], input_root: Path | None) -> str:
    """同名替换参考音频时破缓存：每条 md5[:10]-size，| 拼接，不进提示词。"""
    if not input_root or not audios:
        return ""
    parts: list[str] = []
    for a in audios:
        p = input_root / a.get("subfolder", "") / a.get("audioFile", "")
        if not p.is_file():
            continue
        h = hashlib.md5(p.read_bytes()).hexdigest()[:10]
        parts.append(f"{a['index']}:{h}-{p.stat().st_size}")
    return "|".join(parts)


def check_path_contract(row: dict, errors: list[str]) -> None:
    """A2：资产路径必须是相对 input/ 根的 <项目>/<类别>/<文件名>。"""
    sid = row["shot_id"] or "(空 shot_id)"
    for col, (folder, exts) in PATH_CONTRACT.items():
        v = (row.get(col) or "").strip()
        if not v:
            continue
        p = v.replace("\\", "/")
        bad_abs = p.startswith("/") or p.startswith("./") or bool(re.match(r"^[A-Za-z]:", p))
        bad_dotdot = ".." in p.split("/")
        if bad_abs or bad_dotdot:
            errors.append(
                f"{sid}: {col}={v!r} 不是相对 input/ 根的路径（禁绝对路径/盘符/./..）"
            )
            continue
        parts = p.split("/")
        if len(parts) != 3 or parts[1] != folder:
            got = parts[1] if len(parts) > 1 else "?"
            errors.append(
                f"{sid}: {col}={v!r} 应为 <项目>/{folder}/<文件名>（3 段），"
                f"实得 {len(parts)} 段 / 目录 {got!r}"
            )
            continue
        if Path(parts[2]).suffix.lower() not in exts:
            errors.append(
                f"{sid}: {col}={v!r} 扩展名应为 {'/'.join(sorted(exts))}"
            )


def load_rows(csv_path: Path) -> list[dict]:
    if not csv_path.is_file():
        die(f"分镜表不存在：{csv_path}")
    # utf-8-sig 吃掉 Excel 存出来的 BOM
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = [dict(r) for r in reader if any((v or "").strip() for v in r.values())]
        fieldnames = list(reader.fieldnames or [])
    if not rows:
        die("分镜表没有数据行")
    missing = [c for c in REQUIRED_COLUMNS if c not in fieldnames]
    if missing:
        die("分镜表缺列：" + ", ".join(missing))
    optional_missing = [c for c in VOICE_COLUMNS[1:] if c not in fieldnames]
    if optional_missing:
        out(f"[NOTE] 分镜表无可选列 {', '.join(optional_missing)}，按单声线处理"
            "（双声线档请加 ref_voice_2/ref_voice_3 列）")
    if BLOCKING_COLUMN not in fieldnames:
        out(f"[NOTE] 分镜表无 {BLOCKING_COLUMN} 列——双人镜将因缺站位契约被体检阻断"
            "（站位是画面坐标，缺了模型会逐镜自由决定左右）")
    return [{k: (v or "").strip() for k, v in r.items()} for r in rows]


def find_director(doc: dict) -> tuple[dict, list]:
    for node in doc.get("nodes", []):
        if node.get("type") == "MiniMaxH3Director":
            return node, node.get("widgets_values", [])
    die("工作流里找不到 MiniMaxH3Director 节点——请确认选的是 H3 导演台工作流")


def find_timeline(widgets: list) -> tuple[int, dict]:
    """稳健定位 timeline_data：找能解析且含 segments 键的 JSON 字符串。"""
    for i, x in enumerate(widgets):
        if isinstance(x, str) and x.strip().startswith("{") and "segments" in x:
            try:
                td = json.loads(x)
            except json.JSONDecodeError:
                continue
            if isinstance(td, dict) and "segments" in td:
                return i, td
    die("widgets_values 里找不到 timeline_data JSON")


def read_fps(workflow: Path, fallback: float) -> float:
    """帧率以底座工作流的 timeline_data.frameRate 为准，避免手填错。"""
    if not workflow.is_file():
        return fallback
    try:
        doc = json.loads(workflow.read_text(encoding="utf-8"))
        _, widgets = find_director(doc)
        _, td = find_timeline(widgets)
        return float(td.get("frameRate") or widgets[W_FRAMERATE] or fallback)
    except Exception:
        return fallback


def read_base_fl2v(workflow: Path) -> bool:
    """按底座工作流判定路线（与 assemble 内的 is_fl2v_base 同源）。

    底座文件不存在时返回 False（按 r2v 口径走体检），
    「底座不存在」的致命报错仍由 main 后段的显式检查负责，避免重复报错。
    """
    if not workflow.is_file():
        return False
    try:
        doc = json.loads(workflow.read_text(encoding="utf-8"))
        _, widgets = find_director(doc)
        _, td = find_timeline(widgets)
        return is_fl2v_base(td)
    except Exception:
        return False


def inject_dialogue_timing(prompt: str, has_voice: bool) -> str:
    """generate 档：首句注入起点，后续句 0.3~0.5s 短停顿跟随；无音色则不注入。"""
    if not has_voice:
        return prompt
    first = (" (starts at about one second into the shot, natural connected "
             "conversational pace, softly and low)")
    follow = (" (the reply follows after a brief beat of 0.3 to 0.5 seconds at "
              "the same natural connected pace, no long silent gap; phrases inside "
              "the line flow with only brief pauses)")
    counter = {"n": 0}

    def _sub(m):
        counter["n"] += 1
        return m.group(1) + (first if counter["n"] == 1 else follow)

    new, total = re.subn(r"(On-screen dialogue:[^\n]*?」)", _sub, prompt)
    if total == 0:
        return prompt + "\n" + PACE_GLOBAL
    return new + "\n" + PACE_GLOBAL


def official_prompt_text(row: dict, fl2v: bool = True) -> str:
    """严格官方 base-en.txt 格式：首行关键帧对齐句 + 空行 + 三段核心字段。

    仅 --official-prompt 时使用；默认生产走本地导演台方言（锁帧句 + Ambience +
    Audio: 标签），因为上游 fl2v 分支不解析官方三段式，强塞会误导且与经验库
    28.13 的「r2v 语义指令诱发复制人」风险相冲突。
    有 end_frame_key 时用 FL2VA 双图对齐句，否则用 I2VA 单图对齐句。
    """
    sid = str(row.get("shot_id") or "")
    m = re.search(r"(\d+)\s*$", sid)
    n = int(m.group(1)) if m else 1
    try:
        dur = float(row.get("duration_sec") or (int(row.get("length_frames")) / 24.0))
    except (TypeError, ValueError):
        dur = 5.0
    end_key = (row.get("end_frame_key") or "").strip()
    if fl2v and end_key:
        head = ("How the reference pictures align with the target video — "
                f"Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; "
                f"Picture 2 (from Shot {n}) aligns with the {dur:.2f}-second mark of the target video.")
    else:
        head = ("For the target video, at 0.00 seconds into the target video, "
                f"<Picture 1> (from [Shot {n}]) is fully referenced.")
    body = (row.get("detailed_description") or "").strip()
    # CSV 的 detailed_description 通常已自带 [Shot N]，不要重复加镜次前缀
    integrated = body if re.match(r"^\[Shot\s+\d+\]", body, re.I) else f"[Shot {n}] {body}"
    sound = (row.get("overall_soundscape") or "").strip() or "N/A"
    music = (row.get("non_diegetic_music") or "").strip() or "N/A"
    return (f"{head}\n\n"
            f"integrated_multimodal_description: {integrated}\n\n"
            f"overall_soundscape: {sound}\n\n"
            f"non_diegetic_music: {music}")


def build_prompt(row: dict, dialogue_pace: bool = True, fl2v: bool = False,
                 common_prefix: str = "", official_prompt: bool = False) -> str:
    """装配段提示词。

    fl2v=True 时走 fl2v 契约：**不拼官方六段式**（官方 reinforce_fl2v_prompt()
    已不注入锁帧句，关键帧由 latent 硬锁），只写用户描述 + 音频标签行。
    依据：fl2v 手册 N9「fl2v 专属：prompt 写用户描述即可，不拼六段式」；
    经验库 28.13「fl2v 复制人三诱因 = refs 带身份板 + r2v 语义指令 + 弱负面词」
    ——r2v 六段式里的 <Picture N> 语义指令在 fl2v 下会诱发复制人。

    common_prefix：fl2v 下的**公共前缀**（底座 global.prompt 的首帧像素锁引导句
    + 场景圣经），前置到每段 prompt 之前。

    为什么要自己前置（源码实证，见 director/fl2v_timeline.py）：
      · fl2v_timeline.build_fl2v_director_plan() 里
        `user_prompt = (shot.get("prompt") or "").strip() or fallback_prompt`
        —— global.prompt **只在段 prompt 为空时**才被当 fallback 用，
        段有 prompt 时它**完全不进模型**；
      · r2v 路径由 gen_timeline 做 `concat_common_segment_prompt(global, seg)`
        （commonEnabled=True 时），fl2v 路径**没有**这个合并动作。
      若只把场景圣经写进 global.prompt，fl2v 下 `--scene-bible` 会**静默失效**。
      EP001 实跑脚本（2_工作流/.../01-fl2v/fl2v正式出片-构造与提交.py）的
      `prompt_for()` 也是把锁帧引导句拼在**段 prompt** 里的，与本实现同构。
    """
    if official_prompt:
        return official_prompt_text(row, fl2v)
    tag = row.get("audio_tag", "none")
    if fl2v:
        desc = (row.get("detailed_description") or "").strip()
        parts = [p for p in ((common_prefix or "").strip(), desc) if p]
        # 声音列必须进 fl2v prompt（2026-11-30 P0-2：旧实现只取 detailed_description，
        # overall_soundscape / non_diegetic_music 在 fl2v 下完全静默丢失）。
        # 追加为**本地方言的自然语言句子**，不是官方三段式标签，也不含 <Picture N>
        # 身份指令（经验库 28.13：r2v 语义指令在 fl2v 下会诱发复制人）。
        ambience = [
            s for s in ((row.get("overall_soundscape") or "").strip(),
                        (row.get("non_diegetic_music") or "").strip())
            if s and s.lower() not in ("n/a", "na", "none")
        ]
        if ambience:
            parts.append("Ambience: " + "; ".join(ambience) + ".")
        # 台词节奏：fl2v 下 refAudios 恒空，台词只能靠 prompt 里逐字文本驱动口型。
        # audio_tag=reference 时把 detailed_description 里的「...」提为 On-screen
        # dialogue 行，再复用 inject_dialogue_timing 注入首句起点 + 0.3~0.5s 接话节奏。
        # 旧实现 inject_dialogue_timing 只在 r2v 分支执行，fl2v 的 --dialogue-pace
        # 是死参数（P0-2）。
        if dialogue_pace and tag == "reference":
            # v4：台词提取走真源 blocking.extract_dialogue，
            # 同时认「」与 <d>[Chinese]…</d> 两种实测格式
            # （旧实现只认前者 → 官方格式 CSV 的台词在 fl2v 下静默丢失，
            #   口型无驱动）。
            quoted = extract_dialogue(desc)
            if quoted:
                dlg_line = "On-screen dialogue:" + "".join(f"「{q}」" for q in quoted)
                parts.append(dlg_line)
                parts = [inject_dialogue_timing("\n".join(parts), has_voice=True)]
        # 站位契约（2026-11-30 新增）：fl2v 下**不复述**具体左右。
        # 原因：fl2v 首帧是唯一像素锚，段 prompt 里写死 "A stands LEFT" 一旦
        # 与首帧实际像素不一致，就是经验库 §28.12 的「语义与像素打架」——
        # 男主被重画成第二个人。正确做法是让出图阶段把站位钉进首帧像素，
        # H3 段只声明「保持首帧站位、不得交换」，由像素说了算。
        # 站位真正的落点在**出图**（frames_common.compose_prompt 注入 [2 站位]）。
        body = "\n\n".join(parts)
        return f"{body}\nAudio: {tag}" if body else f"Audio: {tag}"
    lines = [f"{k}: {row.get(k, '')}" for k in PROMPT_SECTIONS]
    # r2v：refs 带角色板/服装板，语义与像素双约束。把 blocking 的画面坐标写进
    # prompt，让语义侧与像素侧**同源**，避免"文字说左、画面在右"（§28.12 同类问题）。
    b_items = parse_blocking(row.get(BLOCKING_COLUMN))
    if b_items:
        lines.append(f"blocking: {blocking_phrase(b_items)}")
    lines.append(f"Audio: {tag}")
    prompt = "\n".join(lines)
    voices = [v for c in VOICE_COLUMNS if (v := (row.get(c) or "").strip())]
    # source 档（配音流水线逐句精控）不注入 generate 档的对话节奏：
    # 停顿/抢话已在 assemble 阶段处理，且必须保证 Audio: fully_copy 留在段尾供 H3 读取。
    if dialogue_pace and voices and tag != "fully_copy":
        prompt = inject_dialogue_timing(prompt, has_voice=True)
    return prompt


def build_segment(row: dict, seq: int, start: int, fps: float,
                  base: int, dialogue_pace: bool = True,
                  fl2v: bool = False, common_prefix: str = "",
                  official_prompt: bool = False) -> dict:
    try:
        n = int(row["length_frames"])
    except ValueError:
        die(f"{row['shot_id']} 的 length_frames 不是整数：{row['length_frames']!r}")
    if n <= 0:
        die(f"{row['shot_id']} 的 length_frames 必须 > 0")

    voices = [v.strip() for c in VOICE_COLUMNS if (v := (row.get(c) or ""))]
    audios = [voice_obj(v, i) for i, v in enumerate(voices)]
    prompt = build_prompt(row, dialogue_pace, fl2v, common_prefix, official_prompt)

    if fl2v:
        # fl2v 段契约（导演台源码实证，见 fl2v_timeline._normalize_keyframes /
        # gen_timeline._fl2v_image_raw / plan.load_reference_tensor）：
        #   · 首帧只认 segments[].genImage.imageFile，且必须是**相对 input 根的全路径**
        #     （load_reference_tensor 只拼 imageFile，不认 subfolder）——只写文件名会报
        #     「Generation segment image could not be loaded」；
        #   · refs 数组在 fl2v 下会被 segment_refs_for_context 剥离重建，
        #     4 槽 r2v 语义（身份板/场景板/服装板）在 fl2v 无效，且会诱发复制人
        #     （经验库 28.13）；这里只保留 index0 = 首帧，与 genImage 同源；
        #   · taskType 必须写 fl2v 任务名，否则段级回落 t2v/未知任务。
        #   · refAudios 恒空：fl2v 分支 `ref_audios` 恒 None，导演台根本不读参考音频
        #     （A/B 实测挂/不挂音轨 md5 相同，见经验库 fl2v §1.3/28.x）。写进去是
        #     无效冗余且易误导，2026-11-30 起清空。台词/音色靠段 prompt 的台词句 +
        #     `Audio: reference/none` 标签 + 首帧画面引导，不靠音频样本。
        #     （refAudioStamp 随之无输入，自然不生成；底座本就无此字段。）
        sub, name = split_input_path(row.get("frame_key", ""))
        first_ref = {
            "index": 0,
            "imageFile": row.get("frame_key", ""),
            "fileName": name,
            "type": "input",
            "subfolder": sub,
        }
        return {
            "id": f"seg_{seq:03d}",
            "start": start,
            "length": n,
            "frameCount": n,
            "durationSec": round(n / fps, 3),
            "prompt": prompt,
            "negativePrompt": row.get("negative_prompt", ""),
            "taskType": FL2V_TASK_TYPE,
            "refs": [first_ref],
            "refAudios": [],
            "refVideos": [],
            "genImage": dict(first_ref),
        }

    refs = [ref_obj(slot, row.get(col, ""), base) for slot, col, _ in REF_SLOTS]
    return {
        "id": f"seg_{seq:03d}",
        "start": start,
        "length": n,
        "frameCount": n,
        "durationSec": round(n / fps, 3),
        "prompt": prompt,
        "negativePrompt": row.get("negative_prompt", ""),
        "taskType": "",
        "refs": refs,
        "refAudios": audios,
        "refVideos": [],
        "genImage": {"imageFile": "", "fileName": ""},
    }


# ---------------------------------------------------------------- 体检门禁

def safe_shot_key(sid: str) -> str:
    """镜号安全化：数字补 3 位 + 保留字母后缀（S006B / S006-B -> 006B）。

    旧实现 re.sub(r"\\D", "", shot_id) 会把 S006B 与 S006 都压成 006，
    per-shot 文件互相覆盖（2026-11-30 P1-6）。render_submit 的
    shot_key_from_name() 按同规则解析，两侧必须保持一致。
    """
    s = re.sub(r"[^A-Za-z0-9]", "", (sid or "").strip()).upper()
    s = re.sub(r"^SHOT", "", s)
    s = re.sub(r"^S", "", s)
    m = re.match(r"^(\d+)([A-Z]*)$", s)
    return (m.group(1).zfill(3) + m.group(2)) if m else (s or "UNKNOWN")


def preflight(rows: list[dict], input_root: Path | None, fps: float,
              style_mode: str, strict_assets: bool = False,
              ref_base: int = 0, fl2v: bool = False) -> tuple[list[str], list[str]]:
    """体检。fl2v=True 时按 fl2v 契约判定（首帧像素锚），fl2v=False 走 r2v 四槽口径。

    fl2v 与 r2v 的差异点（两条路线规则不互通）：
    · r2v：refs 四槽（<Picture 1..4>），角色板 <Picture 2> 全片唯一是防跨镜身份漂移的关键；
    · fl2v：身份由**首帧像素**继承，refs 只留 index0 首帧，不写角色板/场景板/服装板，
      所以「角色板是否唯一」在 fl2v 下无意义（照抄会误导去改无关列），
      而「frame_key 为空」在 fl2v 下是**致命项**（首帧锚缺失，导演台会报
      「Generation segment image could not be loaded」）。
    """
    errors: list[str] = []
    warns: list[str] = []

    seen_ids: set[str] = set()
    seen_keys: set[str] = set()
    prompts: dict[str, str] = {}
    role_sheets: set[str] = set()
    frame_keys: list[str] = []
    assets: set[str] = set()
    groups: list[str] = []

    for r in rows:
        sid = r["shot_id"] or "(空 shot_id)"
        if sid in seen_ids:
            errors.append(f"{sid}: shot_id 重复")
        seen_ids.add(sid)
        key = safe_shot_key(r["shot_id"])
        if key in seen_keys:
            errors.append(f"{sid}: 安全化镜号 {key} 与前面镜重复"
                          "（如 S006B 与 S006-B 会生成同一 per-shot 文件，请统一写法）")
        seen_keys.add(key)

        # A2：路径契约硬校验（不合规直接阻断，不再静默跳过）
        check_path_contract(r, errors)

        if r["continuity_group"] not in groups:
            groups.append(r["continuity_group"])

        # 帧数网格：EP001 实测用 17 的倍数 (102/136)，README 允许 5+17n (124)
        try:
            n = int(r["length_frames"])
        except (ValueError, TypeError):
            errors.append(f"{sid}: length_frames 不是整数：{r['length_frames']!r}")
            continue
        if n <= 0:
            errors.append(f"{sid}: length_frames 必须 > 0（实为 {n}）")
            continue

        # B5：duration_sec / qc_status 不再是死列
        ds = r.get("duration_sec", "")
        if ds:
            try:
                if abs(float(ds) - n / fps) > 0.011:
                    errors.append(
                        f"{sid}: duration_sec={ds} 与 length_frames/fps="
                        f"{n / fps:.3f} 不符（填错原本无任何提示，现直接阻断）"
                    )
            except ValueError:
                errors.append(f"{sid}: duration_sec={ds!r} 不是数字")
        qc = r.get("qc_status", "")
        if qc and qc not in ("通过", "已审", "pass", "ok", "PASS"):
            warns.append(f"{sid}: qc_status={qc!r}，N10 试错前请确认起始帧已验收")

        if n % 17 != 0 and (n - 5) % 17 != 0:
            warns.append(f"{sid}: {n} 帧不在 17n / 5+17n 网格上（H3 token 网格），建议 102/124/136")

        # 段长 vs 台词朗读时长：只数「」内中文（旧版数整段 detailed_description，英文模板永不告警）
        quoted = "".join(extract_dialogue(r["detailed_description"]))
        dialogue = "".join(re.findall(r"[\u4e00-\u9fff]", quoted))
        need = len(dialogue) / 4.0
        dur = n / fps
        if need > dur:
            warns.append(f"{sid}: 段长 {dur:.2f}s < 台词粗估 {need:.2f}s，音轨可能被截断")

        # prompt 完全一致会触发整图缓存。fl2v 下实际写入的是「描述 + Audio 标签」，
        # 必须按同一口径比对，否则拿六段式判重会误判/漏判。
        p = build_prompt(r, fl2v=fl2v)
        if p in prompts:
            warns.append(f"{sid}: 与 {prompts[p]} 的 prompt 完全一致，会触发整图缓存（改几个字破缓存）")
        else:
            prompts[p] = sid

        # 音频标签与音色文件配套（fl2v / r2v 规则不互通）
        tag = r["audio_tag"]
        voices = [v.strip() for c in VOICE_COLUMNS if (v := (r.get(c) or "").strip())]
        if tag not in ("reference", "none", "fully_copy"):
            errors.append(f"{sid}: audio_tag 只能是 reference / none / fully_copy，实为 {tag!r}")
        if fl2v:
            # fl2v 下 refAudios 恒空、导演台不读参考音色：audio_tag=reference 必须
            # 靠 detailed_description 里的「逐字台词」+ Audio 标签驱动口型。
            # 旧实现照抄 r2v 的「reference 必须有 ref_voice」会误杀合法 fl2v CSV（P0-2/P0-3）。
            if tag == "reference" and not quoted:
                errors.append(f"{sid}: audio_tag=reference 但 detailed_description 无「逐字台词」"
                              f"（fl2v 不读 refAudios，无台词则口型无驱动）")
            if tag == "none" and quoted:
                warns.append(f"{sid}: audio_tag=none 但 detailed_description 含「台词」，"
                             f"fl2v 按静音处理，请确认是否有意为之")
        else:
            if tag in ("reference", "fully_copy") and not voices:
                errors.append(f"{sid}: audio_tag={tag} 但没有 ref_voice"
                              f"（source 档需挂配音流水线切段音轨）")
            if tag == "none" and voices:
                warns.append(f"{sid}: audio_tag=none 却挂了 ref_voice（静默段保留 ref 写 'no speech' 也可，但要清楚选了哪种）")
        if len(voices) > 3:
            errors.append(f"{sid}: 声线最多 3 条（ref_voice/2/3），实得 {len(voices)}")

        # 画质/画风冲突（中英双语）
        neg = r["negative_prompt"]
        neg_l = neg.lower()
        if style_mode == "comic" and any(k in neg or k.lower() in neg_l for k in COMIC_NEG_BAD):
            warns.append(f"{sid}: vibe 是漫画格，但 negative_prompt 仍禁卡通/动画感（cartoon/anime）→ 参考图与提示词打架，必须删掉")
        if any(k in p or k.lower() in p.lower() for k in LIVE_PROMPT_BAD):
            warns.append(f"{sid}: prompt 里仍有真人实拍类画风词，vibe 漫画格需同步改成漫画向")

        # ---- 站位契约体检（2026-11-30 新增）----
        # 双人镜必须有画面坐标站位，否则出图端无从写死谁左谁右
        # → 模型每镜自由决定 → 跨镜左右跳变（"站位经常不对"的直接成因）。
        b_raw = (r.get(BLOCKING_COLUMN) or "").strip()
        if b_raw:
            errors.extend(blocking_syntax_errors(b_raw, sid))
            b_items = parse_blocking(b_raw)
            errors.extend(sides_conflict(b_items, r.get("detailed_description")))
        elif needs_blocking(r):
            from blocking import shot_roster
            if len(shot_roster(r)) >= 2:
                errors.append(
                    f"{sid}: 双人镜缺 {BLOCKING_COLUMN} 站位契约——"
                    "出图端无法写死谁在画面左/右，模型会逐镜自由决定，导致跨镜左右跳变"
                    f"（格式：'<角色名> frame LEFT foreground; <角色名> frame RIGHT midground'）"
                )
            else:
                errors.append(
                    f"{sid}: 单人物镜缺 {BLOCKING_COLUMN} 站位契约——"
                    "切到单人物镜时若不写死朝向(facing)与场景地标(anchor)，"
                    "人物相对场景的位置与方向都会变"
                    f"（格式：'<角色名> frame CENTER foreground facing CAMERA anchor <地标>'）"
                )

        # 槽位固定性
        role_sheets.add(r["ref_role_sheet"])
        frame_keys.append(r["frame_key"])
        for _, col, _ in REF_SLOTS:
            if r.get(col):
                assets.add(r[col])
        for v in voices:
            assets.add(v)

    # 跨镜站位跳变（2026-11-30）：同组内同一角色的画面左右位置忽然互换，
    # 是"站位经常不对"最常见的可见症状。有意越轴也走这条路径——换 LEFT/RIGHT 即可，
    # 但会在体检里被点名，人工确认一次。
    errors.extend(cross_shot_jumps(rows))

    # 多→单切镜继承一致性（2026-11-30 v2）：「切换到单人物场景，人物相对场景的
    # 位置、方向也会变」的直接判据。切到单人物镜时必须承接前一镜的 facing/anchor。
    errors.extend(cut_inheritance_errors(rows))
    # 单人物镜缺场景地标 → 人物相对场景的位置永远无从约束
    errors.extend(solo_missing_anchor(rows))

    # fl2v 契约硬校验：frame_key 就是首帧锚，缺了导演台直接报
    # 「Generation segment image could not be loaded」（load_reference_tensor 只认 imageFile）。
    if fl2v:
        for r in rows:
            if not (r.get("frame_key") or "").strip():
                errors.append(
                    f"{r['shot_id'] or '(空 shot_id)'}: fl2v 底座下 frame_key 是首帧像素锚，"
                    "不能为空（缺失会报 Generation segment image could not be loaded）"
                )

    # 单声线档：角色定妆板应全片唯一；双声线档：双人镜本就应挂双板，不告警
    # fl2v 例外：refs 只留 index0 首帧，角色板/场景板/服装板根本不进 timeline，
    # 「<Picture 2> 是否唯一」在 fl2v 下无意义（照抄 r2v 口径会误导去改无关列）。
    has_duo = any(len([1 for c in VOICE_COLUMNS if (r.get(c) or "").strip()]) > 1 for r in rows)
    if not fl2v and not has_duo and len(role_sheets) > 1:
        warns.append("角色定妆板 <Picture 2> 全片不唯一 → 跨镜身份漂移风险：" + " / ".join(sorted(role_sheets)))
    if len(set(frame_keys)) < len(frame_keys):
        warns.append("多个镜头共用同一张 frame_key（<Picture 1> 每镜应各一张 vibe 格），确认是有意的空镜复用")

    # refs 基数提醒（不阻断）
    if ref_base == 1:
        warns.append("refs 使用 1 基（--ref-base 1）——本项目实跑验证为 0 基，换回前务必单镜实测确认无错位")

    # 资产存在性。默认只警告（vibe 图可能还没生成），--strict-assets 升级为 ERROR；
    if input_root and input_root.is_dir():
        miss = sorted(a for a in assets if not (input_root / a).is_file())
        if miss:
            msg = f"input/ 下缺失 {len(miss)} 个资产（若尚未出帧可忽略）：\n        " + "\n        ".join(miss)
            (errors if strict_assets else warns).append(msg)
    elif input_root:
        # 换电脑未设 COMFYUI_ROOT 时 paths.py 回退到历史 D 盘 → 资产检查被跳过。
        # 这里必须给明确 HOWTO，不能静默跳过掩盖素材缺失（2026-11-30 排查 L1）。
        from paths import describe as _paths_describe
        msg = (f"[资产存在性检查未执行] input 根目录不存在：{input_root}。"
               "这通常因未设 COMFYUI_ROOT 而回退到历史盘符所致——请按下列任一方式修正后重跑："
               "① 设环境变量 COMFYUI_ROOT 指向 ComfyUI 安装根；"
               "② 或本命令加 --input-root <实际 input 目录>；"
               "③ --strict-assets 可把本条升为 ERROR 强制拦截。\n"
               "        当前路径解析：" + _paths_describe().replace("\n", " | "))
        (errors if strict_assets else warns).append(msg)

    return errors, warns


# ---------------------------------------------------------------- 主流程

def fl2v_common_text(base_prompt: str, scene_bible: str = "") -> str:
    """fl2v 公共文本 = 底座 global.prompt 的首帧像素锁引导句 + 场景圣经。

    为什么必须自己前置到段 prompt（导演台源码实证，director/fl2v_timeline.py）：
      build_fl2v_director_plan() 里
        `user_prompt = (shot.get("prompt") or "").strip() or fallback_prompt`
      —— global.prompt **只在段 prompt 为空时**才被当 fallback 用，
      段有 prompt 时它**完全不进模型**；
      而 r2v 路径由 gen_timeline.concat_common_segment_prompt(global, seg)
      在 commonEnabled=True 时做合并，fl2v 路径**没有**这个合并动作。
    若只把场景圣经写进 global.prompt，fl2v 下 `--scene-bible` 会**静默失效**。

    底座 global.prompt 原文（通用00-快出预览-fl2v-12step-960x544）：
      'The provided first frame is the exact pixel starting point — preserve every
       face, hairstyle, costume, position and camera framing from it; animate
       forward naturally from this still. Fixed camera, no re-render of identity.
       No text, no watermark.'
    EP001 实跑脚本（2_工作流/.../01-fl2v/fl2v正式出片-构造与提交.py）的 prompt_for()
    也是把锁帧引导句拼在**段 prompt** 里，与本实现同构。
    """
    parts = [p for p in ((base_prompt or "").strip(), (scene_bible or "").strip()) if p]
    return "\n\n".join(parts)


def apply_scene_lock(td: dict, scene_bible: str, fl2v: bool = False) -> None:
    """generate 档场景锁：global.prompt + commonEnabled=True。source/TTS 档勿用。

    fl2v 底座的 global.prompt 是**首帧像素锁引导句**（"The provided first frame is the
    exact pixel starting point…"），是 fl2v 身份锁定的来源之一，不能被场景圣经覆盖。
    fl2v 下改为**追加**：场景圣经接在像素锁引导句之后，两者都保留，
    且用 fl2v_common_text() 与真正进模型的段前缀保持**逐字一致**。
    """
    g = td.get("global")
    if not isinstance(g, dict):
        return
    if fl2v:
        g["prompt"] = fl2v_common_text(str(g.get("prompt") or ""), scene_bible)
    else:
        g["prompt"] = scene_bible
    g["commonEnabled"] = True


def is_fl2v_base(td: dict) -> bool:
    """按底座 timeline 的 taskType 判定路线。

    依据导演台 resolve_task_key()：以「 — 」前的词为准。
    · global.taskType='fl2v — 首尾帧生视频(First-Last Frame)' → fl2v 路线
    · global.taskType='r2v — 参考主体生视频(Reference to Video)' → r2v 路线
    """
    g = td.get("global")
    tt = (g or {}).get("taskType", "") if isinstance(g, dict) else ""
    return str(tt).split("—")[0].strip().lower() == "fl2v"


def minimax_frames(n: int, fps: float) -> int:
    """官方 _duration_to_minimax_frames：max(5, round(a*fps)) 后 snap 到 17k+5。"""
    rate = max(1.0, float(fps))
    v = max(5, int(round(max(0.1, float(n) / rate) * rate)))
    return v + (5 - (v % 17)) % 17


def shots_from_segments(segments: list[dict], rows: list[dict], fps: float) -> list[dict]:
    """可选 shots[] schema：上游首选，支持 startImage + endImage 双锚。

    代价：上游会按官方公式把帧数 snap 到 17k+5，字幕时间轴与拼接参数必须重算。
    legacy segments[] 不读 endImage，故尾帧锚定只在 shots[] 下真正生效。
    """
    shots = []
    for seg, row in zip(segments, rows):
        n = minimax_frames(int(seg.get("length") or 5), fps)
        shot = {
            "startImage": {"imageFile": (seg.get("genImage") or {}).get("imageFile", "")},
            "durationSec": round(n / fps, 3),
            "prompt": seg.get("prompt", ""),
            "negativePrompt": seg.get("negativePrompt", ""),
        }
        end_key = (row.get("end_frame_key") or "").strip()
        if end_key:
            shot["endImage"] = {"imageFile": end_key}
        shots.append(shot)
    return shots


def assemble(rows: list[dict], workflow: Path, out_path: Path,
             fps: float, seed: int | None, save_prefix: str = "",
             scene_bible: str = "", dialogue_pace: bool = True,
             ref_base: int = 0, input_root: Path | None = None,
             use_shots_schema: bool = False, official_prompt: bool = False) -> None:
    doc = json.loads(workflow.read_text(encoding="utf-8"))
    node, widgets = find_director(doc)
    ti, td = find_timeline(widgets)
    if ti != W_TIMELINE:
        out(f"[NOTE] timeline_data 实际在 widgets[{ti}]（预设 {W_TIMELINE}），已按实际索引写回")

    # 路线自适应：fl2v 底座走首帧像素锚段契约，r2v 底座走四槽 refs + 六段式。
    fl2v = is_fl2v_base(td)
    if fl2v:
        out(f"[fl2v] 底座 {workflow.name}：走首帧像素锚契约"
            "（refs 只留 index0 首帧 / genImage.imageFile 写全路径 / taskType=fl2v）")

    segments, start = [], 0
    # fl2v 公共前缀：底座 global.prompt 的首帧像素锁引导句 + 场景圣经。
    # 必须前置进每段 prompt —— fl2v 路径导演台不做 concat_common_segment_prompt，
    # global.prompt 在段有 prompt 时不进模型（详见 fl2v_common_text 的源码依据）。
    common_prefix = ""
    if fl2v:
        common_prefix = fl2v_common_text(
            str((td.get("global") or {}).get("prompt") or ""), scene_bible)
        if common_prefix:
            out(f"[fl2v] 公共前缀已前置到每段 prompt（{len(common_prefix)} 字）"
                "= 首帧像素锁引导句 + 场景圣经")
    for i, r in enumerate(rows, 1):
        segments.append(build_segment(r, i, start, fps, ref_base,
                                      dialogue_pace, fl2v, common_prefix, official_prompt))
        start += int(r["length_frames"])

    total = start
    td["segments"] = segments
    td["totalFrames"] = total
    td["durationSec"] = round(total / fps, 3)

    # P2-10：可选 shots[] schema（上游首选）。只有它消费 endImage 尾帧锚；
    # legacy segments[] 不读 endImage，故默认不开。开则帧数 snap 到 17k+5。
    if use_shots_schema and fl2v:
        td["shots"] = shots_from_segments(segments, rows, fps)
        snapped = sum(minimax_frames(int(r["length_frames"]), fps) for r in rows)
        td["totalFrames"] = snapped
        td["durationSec"] = round(snapped / fps, 3)
        out(f"[fl2v] 已生成 shots[]（{len(td['shots'])} 段，含 startImage/endImage）；"
            f"帧数按官方 17k+5 snap：{total} → {snapped}，字幕与拼接参数必须重算")

    # 场景锁（generate 档）：global.prompt + commonEnabled=True
    if scene_bible:
        apply_scene_lock(td, scene_bible, fl2v)

    # 底座残留规范化 1：通用02 母版的 video/sourceWidth 是 960x544（快出预览尺寸），
    # 与 output 的 1344x768 不符；统一同步，避免残留尺寸带进正式副本。
    ow = td.get("output", {}).get("width")
    oh = td.get("output", {}).get("height")
    if ow and oh:
        video = td.get("video")
        if isinstance(video, dict):
            for k in ("width", "storageWidth", "height", "storageHeight"):
                if k in video:
                    video[k] = ow if k in ("width", "storageWidth") else oh
        g = td.get("global")
        if isinstance(g, dict):
            g["sourceWidth"] = ow
            g["sourceHeight"] = oh

    # refAudioStamp：同名替换音频时破缓存（不进提示词）
    all_audios = [a for s in segments for a in s["refAudios"]]
    stamp = ref_audio_stamp(all_audios, input_root)
    if stamp:
        td["refAudioStamp"] = stamp

    widgets[ti] = json.dumps(td, ensure_ascii=False)
    widgets[W_TOTALFRAMES] = total
    # seed 列生效：--seed 优先 → 本组第一行 seed 列 → 沿用底座
    effective_seed = seed
    if effective_seed is None:
        for r in rows:
            sv = (r.get("seed") or "").strip()
            if sv:
                try:
                    effective_seed = int(sv)
                except ValueError:
                    out(f"[NOTE] {r['shot_id']} 的 seed={sv!r} 非整数，忽略")
                break
    if effective_seed is not None:
        widgets[W_SEED] = int(effective_seed)
    node["widgets_values"] = widgets

    # 底座残留规范化 2：SaveVideo 前缀。EP001 实例自带 video/EP001_004，
    # 通用02 自带 video/通用_高清；多组装配时若沿用会互相覆盖，改为按副本命名。
    for n in doc["nodes"]:
        if n.get("type") == "SaveVideo":
            wv = n.get("widgets_values")
            if wv:
                wv[0] = save_prefix or f"video/{out_path.stem}"
            break

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")


def assemble_per_shot(rows: list[dict], workflow: Path, out_dir: Path,
                      fps: float, seed: int | None, scene_bible: str,
                      dialogue_pace: bool, ref_base: int,
                      input_root: Path | None) -> None:
    """实跑 A 方案：每镜一份单段 workflow，供 render_submit 逐镜提交 + xfade 拼接。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    for r in rows:
        # P1-6：保留字母后缀，S006 / S006B / S006-B 生成不同文件，互不覆盖
        key = safe_shot_key(r["shot_id"])
        target = out_dir / f"SHOT-{key}.json"
        assemble([r], workflow, target, fps, seed, f"video/SHOT-{key}",
                 scene_bible, dialogue_pace, ref_base, input_root)
        out(f"  [OK] 单镜 {r['shot_id']} -> {target}")


# ---------------------------------------------------------------- 01/02 一致性校验（A1）

SEGMENT_FIELDS = (
    "id", "start", "length", "frameCount", "durationSec", "prompt",
    "negativePrompt", "taskType", "refs", "refAudios", "refVideos", "genImage",
)
TIMELINE_SCALARS = ("frameRate", "totalFrames", "durationSec")
# 场景锁字段也要一致，否则 01 审的场景在 02 变了
GLOBAL_FIELDS = ("prompt", "commonEnabled")
OUTPUT_SCALARS = (
    "continuityEnabled", "continuityOverlapFrames", "exportMode",
    "audioMode", "aspectRatio",
)


def load_doc(path: Path) -> dict:
    if not path.is_file():
        die(f"副本不存在：{path}")
    return json.loads(path.read_text(encoding="utf-8"))


def extract_timeline(path: Path) -> dict:
    _, widgets = find_director(load_doc(path))
    _, td = find_timeline(widgets)
    return td


def _short(v, limit: int = 90) -> str:
    s = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
    return s if len(s) <= limit else s[:limit] + "…"


def topology_of(doc: dict) -> dict:
    """拓扑指纹：节点数/连线数/是否有 LoRA/UNET 类型。--dual 承诺「拓扑一致」。"""
    return {
        "nodes": len(doc.get("nodes", [])),
        "links": len(doc.get("links", [])),
        "lora": sum(1 for n in doc.get("nodes", []) if n.get("type") == "LoraLoaderModelOnly"),
        "unet": next((json.dumps(n.get("widgets_values", [])[:1], ensure_ascii=False)
                      for n in doc.get("nodes", []) if n.get("type") == "UNETLoader"), ""),
    }


def compare_timelines(td_a: dict, td_b: dict, name_a: str, name_b: str) -> list[str]:
    diffs: list[str] = []
    for k in TIMELINE_SCALARS:
        if td_a.get(k) != td_b.get(k):
            diffs.append(f"{k}: {name_a}={td_a.get(k)!r} / {name_b}={td_b.get(k)!r}")
    ga, gb = td_a.get("global", {}), td_b.get("global", {})
    for k in GLOBAL_FIELDS:
        if ga.get(k) != gb.get(k):
            diffs.append(f"global.{k}: {name_a}={_short(ga.get(k))} / {name_b}={_short(gb.get(k))}")
    oa, ob = td_a.get("output", {}), td_b.get("output", {})
    for k in OUTPUT_SCALARS:
        if oa.get(k) != ob.get(k):
            diffs.append(f"output.{k}: {name_a}={oa.get(k)!r} / {name_b}={ob.get(k)!r}")
    sa, sb = td_a.get("segments", []), td_b.get("segments", [])
    if len(sa) != len(sb):
        diffs.append(f"segments 段数：{name_a}={len(sa)} / {name_b}={len(sb)}")
    for i, (x, y) in enumerate(zip(sa, sb), 1):
        for k in SEGMENT_FIELDS:
            if x.get(k) != y.get(k):
                diffs.append(
                    f"segments[{i}].{k}: {name_a}={_short(x.get(k))} / "
                    f"{name_b}={_short(y.get(k))}"
                )
    return diffs


def compare_topology(doc_a: dict, doc_b: dict, name_a: str, name_b: str) -> list[str]:
    ta, tb = topology_of(doc_a), topology_of(doc_b)
    return [f"拓扑.{k}: {name_a}={ta[k]!r} / {name_b}={tb[k]!r}"
            for k in ta if ta[k] != tb[k]]


def cmd_compare(paths: list[Path]) -> int:
    a, b = paths
    out("===== 01 预览 / 02 出片 副本一致性校验 =====")
    out(f"  A: {a}")
    out(f"  B: {b}")
    da, db = load_doc(a), load_doc(b)
    diffs = compare_timelines(extract_timeline(a), extract_timeline(b), a.name, b.name)
    topo = compare_topology(da, db, a.name, b.name)
    if topo:
        out("  [NOTE] 拓扑差异（属渲染档预期：01 含 4step LoRA / 02 全量去噪，不影响 timeline 语义）：")
        for d in topo:
            out(f"    {d}")
    if diffs:
        for d in diffs:
            out(f"  [DIFF] {d}")
        out(f"结论：时间线不一致（{len(diffs)} 处）—— N11 审片结论对 02 无效，须重新装配")
        return 1
    if topo:
        out(f"结论：时间线/场景锁完全一致 ✅；拓扑 {len(topo)} 处差异属 01/02 渲染档预期，"
            "N11 的 01 审片结论（构图/动作/台词）可直接用于 02 出片")
    else:
        out("结论：segments / totalFrames / frameRate / 场景锁 / 拓扑全部一致，"
            "N11 的 01 审片结论可直接用于 02 出片")
    return 0


def run_dual(args, rows: list[dict], fps: float, groups: list[str],
             scene_bible: str) -> int:
    """A1：同一份 CSV 分别装配 01 预览 + 02 出片，并自动校验一致性。"""
    pw, fw = args.preview_workflow, args.workflow
    for wf in (pw, fw):
        if not wf.is_file():
            die(f"底座工作流不存在：{wf}")
    pf, ff = read_fps(pw, fps), read_fps(fw, fps)
    if pf != ff:
        die(f"两份底座 frameRate 不一致（01={pf} / 02={ff}），segments 无法对齐")
    fps = ff
    out(f"\n双份装配：01 预览底座 {pw.name}  /  02 出片底座 {fw.name}  fps={fps}")
    if args.save_prefix:
        die("--dual 下 --save-prefix 会静默忽略，已拒绝；两份副本各自按文件名派生前缀，避免误解")

    targets = [args.group] if args.group else groups
    all_ok = True
    for g in targets:
        grp_rows = [r for r in rows if r["continuity_group"] == g]
        stem = args.out.stem + (f"_{g}" if len(targets) > 1 else "")
        p_out = args.out.with_name(f"{stem}_preview.json")
        f_out = args.out.with_name(f"{stem}_final.json")
        for out_path, wf in ((p_out, pw), (f_out, fw)):
            if out_path.resolve() == wf.resolve():
                die(f"--out 不能等于底座工作流，禁止覆盖权威原件：{out_path}")
        for out_path, wf in ((p_out, pw), (f_out, fw)):
            assemble(grp_rows, wf, out_path, fps, args.seed, "",
                     scene_bible, not args.no_dialogue_pace, args.ref_base, args.input_root,
                     args.use_shots_schema, args.official_prompt)
        total = sum(int(r["length_frames"]) for r in grp_rows)
        out(f"\n[OK] {g}: {len(grp_rows)} 段 / {total} 帧 / {total / fps:.3f}s")
        out(f"       01 预览 -> {p_out}")
        out(f"       02 出片 -> {f_out}")
        diffs = compare_timelines(extract_timeline(p_out), extract_timeline(f_out),
                                  p_out.name, f_out.name)
        topo = compare_topology(load_doc(p_out), load_doc(f_out), p_out.name, f_out.name)
        if diffs:
            all_ok = False
            for d in diffs:
                out(f"  [DIFF] {d}")
            out(f"  [FAIL] {g}: 时间线不一致，禁止拿 01 审片结论去跑 02")
        else:
            out(f"  [PASS] {g}: segments / 场景锁 / 时间线完全一致"
                + (f"（拓扑 {len(topo)} 处差异属渲染档预期，已注明）" if topo else ""))
            for d in topo:
                out(f"  [NOTE] {d}")
    return 0 if all_ok else 1


def main() -> None:
    ap = argparse.ArgumentParser(description="分镜表 CSV → H3 导演台 timeline_data 装配器")
    ap.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="分镜表 CSV")
    ap.add_argument("--workflow", type=Path, default=DEFAULT_WORKFLOW, help="底座工作流 JSON")
    ap.add_argument("--out", type=Path, default=BASE / "out" / "H3-vibe-assembled.json",
                    help="输出副本路径（必须不同于底座，禁止覆盖权威原件）")
    ap.add_argument("--group", default="", help="只装配指定 continuity_group；不填则每组各出一份")
    ap.add_argument("--seed", type=int, default=None, help="统一 seed（不传则用 CSV seed 列首行/底座值）")
    ap.add_argument("--save-prefix", default="",
                    help="SaveVideo 输出前缀；不填则自动用 video/<输出文件名>，避免多组共用底座前缀互相覆盖")
    ap.add_argument("--fps", type=float, default=24.0, help="帧率，默认 24（与底座 frameRate 保持一致）")
    ap.add_argument("--style", choices=["comic", "live"], default="comic",
                    help="画风模式，仅影响体检告警，不改写内容。vibe 漫画格选 comic")
    ap.add_argument("--input-root", type=Path, default=DEFAULT_INPUT_ROOT,
                    help="ComfyUI input 目录，用于资产检查与 refAudioStamp 指纹")
    ap.add_argument("--check-only", action="store_true", help="只跑体检门禁，不写任何文件")
    ap.add_argument("--dual", action="store_true",
                    help="同一份 CSV 装配 01 预览 + 02 出片两份副本，并自动校验 segments+拓扑一致")
    ap.add_argument("--preview-workflow", type=Path, default=DEFAULT_PREVIEW_WORKFLOW,
                    help="--dual 时的 01 快出预览底座（默认 PikaTurbo 4step；12step 为正式出片档）")
    ap.add_argument("--compare", type=Path, nargs=2, metavar=("预览副本", "出片副本"),
                    help="不装配，只独立校验两份工作流副本的 segments+拓扑是否一致")
    ap.add_argument("--strict-assets", action="store_true",
                    help="资产缺失或 input 根不存在时升级为 ERROR（出片前建议开启）")
    ap.add_argument("--scene-bible", type=Path, default=None,
                    help="场景圣经文本文件 → global.prompt + commonEnabled=True（generate 档必须；source/TTS 档勿用）")
    ap.add_argument("--no-dialogue-pace", action="store_true",
                    help="关闭对白节奏注入（默认开启，仅对挂音色的镜生效）")
    ap.add_argument("--ref-base", type=int, choices=[0, 1], default=0,
                    help="refs[].index 基数：0=本项目实跑验证（默认），1=旧版/部分导演台；audio 恒 0 基")
    ap.add_argument("--per-shot", action="store_true",
                    help="每镜单独装配成一份单段 workflow（实跑 A 方案：逐镜提交 + xfade 拼接）")
    ap.add_argument("--use-shots-schema", action="store_true",
                    help="fl2v 可选：同时生成 shots[]（上游首选，支持 end_frame_key 尾帧锚）；"
                         "帧数会 snap 到 17k+5，字幕/拼接需重算。默认关闭，保持 legacy segments[]")
    ap.add_argument("--official-prompt", action="store_true",
                    help="可选：按官方 base-en.txt 生成首行对齐句 + 三段式 prompt（严格验收用）。"
                         "默认关闭：本地 fl2v 导演台不解析官方三段式，生产请用本地方言")
    args = ap.parse_args()

    if args.compare:
        sys.exit(cmd_compare(args.compare))

    if args.dual and args.per_shot:
        die("--dual 与 --per-shot 互斥：前者是组装配 01/02 双副本，后者是逐镜单段")

    rows = load_rows(args.csv)
    fps = read_fps(args.workflow, args.fps)
    out(f"分镜表：{args.csv}  ({len(rows)} 行)   帧率：{fps}   refs 基数：{args.ref_base}")

    groups: list[str] = []
    for r in rows:
        if r["continuity_group"] not in groups:
            groups.append(r["continuity_group"])
    out(f"连续组：{', '.join(groups)}  —— 每组必须一次提交，不能分多次跑（--per-shot 除外）")

    if args.group and args.group not in groups:
        die(f"指定的 --group {args.group} 不存在，可选：{', '.join(groups)}")

    selected = [r for r in rows if not args.group or r["continuity_group"] == args.group]

    scene_bible = ""
    if args.scene_bible:
        if not args.scene_bible.is_file():
            die(f"场景圣经文件不存在：{args.scene_bible}")
        scene_bible = args.scene_bible.read_text(encoding="utf-8").strip()
        out(f"场景锁：已载入 {args.scene_bible}（{len(scene_bible)} 字）→ global.prompt + commonEnabled=True")
    else:
        out("[NOTE] 未给 --scene-bible：generate 档会场景漂移，source/TTS 档则可留空。"
            "本项目实跑需注入场景圣经")

    # 路线自适应：fl2v 底座（首帧像素锚）与 r2v 底座（四槽 refs + 六段式）
    # 的体检口径不同，须在体检前按底座判定，否则会用错口径报错/漏报。
    fl2v_base = read_base_fl2v(args.workflow)
    if args.dual:
        fl2v_base = fl2v_base or read_base_fl2v(args.preview_workflow)
    if fl2v_base:
        out("[fl2v] 底座走首帧像素锚契约"
            "（体检按 fl2v 口径：跳过 <Picture 2> 唯一性检查，改为校验 frame_key 首帧锚）")

    errors, warns = preflight(selected, args.input_root, fps, args.style,
                              args.strict_assets, args.ref_base, fl2v_base)
    out("")
    out(f"===== 体检：{len(errors)} 个错误 / {len(warns)} 条提醒 =====")
    for e in errors:
        out(f"  [ERROR] {e}")
    for w in warns:
        out(f"  [WARN ] {w}")
    if not errors and not warns:
        out("  全部通过")

    if args.check_only:
        out("\n--check-only：未写任何文件")
        sys.exit(1 if errors else 0)
    if errors:
        die("体检有错误，先修分镜表再装配（加 --check-only 可反复自检）")

    if not args.workflow.is_file():
        die(f"底座工作流不存在：{args.workflow}")

    if args.dual:
        sys.exit(run_dual(args, rows, fps, groups, scene_bible))

    if args.per_shot:
        out("\nper-shot 模式：每镜一份单段 workflow（实跑 A 方案）")
        assemble_per_shot(selected, args.workflow, args.out, fps, args.seed,
                          scene_bible, not args.no_dialogue_pace, args.ref_base,
                          args.input_root)
        out(f"\n[OK] 共 {len(selected)} 份单镜 workflow -> {args.out}")
        out("下一步：用 render_submit.py 逐镜提交，再 audio_tighten.py → concat_xfade.py --audio-fix 拼接")
        return

    targets = [args.group] if args.group else groups
    for g in targets:
        grp_rows = [r for r in rows if r["continuity_group"] == g]
        if len(targets) == 1:
            out_path = args.out
        else:
            out_path = args.out.with_name(f"{args.out.stem}_{g}{args.out.suffix}")
        if out_path.resolve() == args.workflow.resolve():
            die(f"--out 不能等于底座工作流，禁止覆盖权威原件：{out_path}")
        if out_path.exists():
            out(f"[NOTE] 覆盖已有副本 {out_path}")
        assemble(grp_rows, args.workflow, out_path, fps, args.seed, args.save_prefix,
                 scene_bible, not args.no_dialogue_pace, args.ref_base, args.input_root,
                 args.use_shots_schema, args.official_prompt)
        total = sum(int(r["length_frames"]) for r in grp_rows)
        out(f"\n[OK] {g}: {len(grp_rows)} 段 / {total} 帧 / {total/fps:.3f}s  ->  {out_path}")
        for r in grp_rows:
            out(f"       {r['shot_id']:6s}  {int(r['length_frames']):3d}帧  "
                f"P1={r['frame_key'] or '(空)'}  Audio={r['audio_tag']}")

    out("\n下一步：推荐用 --dual 一次装配 01 预览 + 02 出片两份副本（自动校验 segments+拓扑一致）"
        "\n        把两份副本分别拖进 ComfyUI → 01 试错审片 → 结论直接用于 02 出片"
        "\n        事后复验：python csv_to_timeline.py --compare <01 副本> <02 副本>")


if __name__ == "__main__":
    main()
