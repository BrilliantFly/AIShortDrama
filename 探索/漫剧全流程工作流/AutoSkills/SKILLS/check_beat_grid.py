#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_beat_grid.py — 节拍网格/opt-in 剪辑单门禁（6 ERROR + 6 WARN）。

方法论来源：cut-on-the-one (github.com/fangdididi, 77767e1, 2026-12-09 吸收)。
只取「绝对时间帧号 + 12 问题码分级」思想；本脚本为自有独立实现，不 import、
不调用、不引用 vendor/参考SKILLS 下任何文件（只读样例不算运行时依赖）。
BPM/offset 一律人工声明：本门禁不自动估 BPM、不自动排镜（明确不做项）。

输入：
  --plan 剪辑单.md   解析 `## CUT-NN` 段内字段行
  --json plan.json   可选 JSON plan（格式见 vendor 样例，但运行时不依赖 vendor）

剪辑单字段（节选，均写在 CUT 段内）：
  - 入出帧：`from=123,to=180` 或中文写法 `入帧:123 出帧:180`（逗号可用中文逗号）
  - 节拍网格：`bpm=120,offset=0,fps=24,meter=4`；可另带 `confidence=0.42`
      · 缺此行 → 该 CUT 整段 SKIP；全部 CUT 都缺 → 全局 SKIP（老项目 opt-in 豁免）
      · lead = offset 秒；beat_sec = 60 / bpm；数值非法（bpm<=0 等）FAIL-closed
  - 音效：可含 `peak=@180`（peak 须等于本 CUT 的 to）
  - 剪辑率：可写 `24 镜/分钟`（仅派生统计展示，不写死档位、不阻断）
  - 画面文字：屏显文字（驻留帧数须够读：0.4s + 汉字数/6 字每秒）
  - 台词：用于「重音压台词」提示；画面：用于「相同画面停滞」提示
  - 重音：值为 是/强/yes/true/big/1 等视为重音标注（缺则不参与重音类 WARN）
  JSON 映射：`song.{bpm,offset,meter,confidence}` + `fps` 为网格；`shots[].from/duration`
  推 to；`shots[].text`→画面文字；`sfx[].{shot,peak}`→音效峰值；`voice[].text`→台词；
  `accent=true` 或 `weight="big"` / `role∈{impact,section}`→重音。

检查（FAIL-closed：文件缺失/格式无法识别/网格数值非法 → ERROR 退出 1）：
  E1 OFF_GRID          from 不在 round((lead+k*beat_sec)*fps) 近邻（±1 帧）
  E2 SHORT_READ        画面文字驻留帧 < round((0.4+汉字数/6)*fps)（有网格且有此字段）
  E3 GAP_OR_OVERLAP    相邻 CUT 的 to 与下段 from 不连续（±1 帧容差）
  E4 SFX_LATE          音效 peak=@N 但本 CUT to != N
  E5 PAST_SONG         from/to 超出 --song-frames N（未给则跳过；JSON 的 total_frames 等价）
  E6 ENDS_MID_PHRASE   末 CUT 的 to 不在 round((lead+k*meter*beat_sec)*fps) 近邻
  W7 BIG_OFF_BAR       重音落点 k % meter != 0（不在强拍）
  W8 ACCENT_FLOOD      任意 30 秒内重音 CUT > 3
  W9 ACCENT_CROWD      两小节内重复重音
  W10 HIT_UNDER_VOICE  重音 CUT 同时含台词
  W11 STALL            相邻 CUT 画面相同且前段时长 > 5s
  W12 LOW_CONFIDENCE   网格 confidence < 0.5（提醒人工试听确认，禁盲信自动检测）
  W7–W12 默认 WARN 不阻断；--strict 按门禁降级通则升为 ERROR。
  第三轮类型片审计 A 档豁免：只作用于阈值/意图类 WARN，ERROR 项（OFF_GRID/GAP_OR_OVERLAP
  等算术项）永不豁免。CUT 段内任一字段行的「值」含豁免词即该段跳过对应 WARN
  （JSON plan 同规则：扫 shot 字符串值）：
    蒙太奇段 → 跳过 W8/W11；调度长镜 → 跳过 W11；音乐主导段 → 跳过 W10/W8。

用法：
  python SKILLS/check_beat_grid.py --plan 剪辑单.md
  python SKILLS/check_beat_grid.py --plan 剪辑单.md --song-frames 720 --strict
  python SKILLS/check_beat_grid.py --json plan.json

退出码：0 = PASS / WARN / SKIP（不阻断）；1 = 有 ERROR / FAIL-closed。
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

TOL_FRAMES = 1          # 网格近邻 / 缝隙容差（帧）
SHORT_READ_BASE = 0.4   # 屏显文字基础阅读秒数
SHORT_READ_CPS = 6.0    # 汉字每秒
FLOOD_WINDOW_S = 30.0
FLOOD_MAX = 3
STALL_S = 5.0
LOW_CONF = 0.5

CUT_HEAD_RE = re.compile(r"^##\s+CUT(?:[-_ ][^\s]+)?(?:\s+.*)?$", re.IGNORECASE)
FIELD_LINE_RE = re.compile(r"^\s*[-*+]\s*(.*?)\s*[：:]\s*(.*)$")
FRAME_FROM_RE = re.compile(r"(?:from|入帧)\s*[:：=]\s*(-?\d+)", re.IGNORECASE)
FRAME_TO_RE = re.compile(r"(?:to|出帧)\s*[:：=]\s*(-?\d+)", re.IGNORECASE)
PEAK_RE = re.compile(r"peak\s*[:：=]\s*@?\s*(\d+)", re.IGNORECASE)
NUMBER_RE = re.compile(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")
HAN_RE = re.compile(r"[\u4e00-\u9fff]")
ACCENT_TRUE = {"是", "有", "强", "重音", "强拍", "yes", "y", "true", "1", "big", "accent", "major"}
NOISE_RE = re.compile(r"[\s*`\"'（）()【】\[\]]")

# 第三轮类型片审计 A 档豁免词（固定词表，不做正则花活）：值命中即按映射跳过对应 WARN
EXEMPT_WORDS = {
    "蒙太奇段": frozenset({"W8", "W11"}),   # 快剪重复段：重音密集 + 同画面重复是合法句法
    "调度长镜": frozenset({"W11"}),          # 调度先行段：长镜是刻意的
    "音乐主导段": frozenset({"W10", "W8"}),  # 音乐压倒画面段：故意压对白、重音密集
}


def exempt_codes(value: str) -> set:
    out: set = set()
    for word, codes in EXEMPT_WORDS.items():
        if word in (value or ""):
            out |= codes
    return out

FIELD_ALIASES = {
    "入出帧": ("入出帧", "入出点帧", "帧范围", "framerange", "frames"),
    "节拍网格": ("节拍网格", "beatgrid", "grid"),
    "音效": ("音效", "sfx"),
    "剪辑率": ("剪辑率", "镜数每分钟", "cuttingrate"),
    "画面文字": ("画面文字", "onscreentext", "screentext"),
    "台词": ("台词", "对白", "dialogue"),
    "画面": ("画面", "picture", "visual"),
    "重音": ("重音", "重音点", "accent"),
}
ALIAS_LOOKUP = {NOISE_RE.sub("", a): logical
                for logical, aliases in FIELD_ALIASES.items() for a in aliases}


class ParseError(Exception):
    """解析失败 / 声明非法：FAIL-closed，不降级为 WARN。"""


def canon_label(label: str) -> str:
    s = NOISE_RE.sub("", label or "")
    # 兼容 `画面文字 1` / `音效 2` / `台词 3` 这类带序号的字段行
    if any(s.startswith(p) for p in ("画面文字", "音效", "台词", "重音")):
        s = re.sub(r"\d+$", "", s)
    return s


def logical_field(label: str) -> str | None:
    return ALIAS_LOOKUP.get(canon_label(label))


def as_float(value: str, what: str) -> float:
    m = NUMBER_RE.search(str(value))
    if not m:
        raise ParseError(f"{what} 数值非法：「{value}」")
    try:
        num = float(m.group(0))
    except ValueError as exc:
        raise ParseError(f"{what} 数值非法：「{value}」") from exc
    if not math.isfinite(num):
        raise ParseError(f"{what} 数值非法（非有限数）：「{value}」")
    return num


def make_grid(bpm, fps, offset=0.0, meter=None, confidence=None, where="网格") -> dict:
    """统一构造并校验网格；bpm/fps 必须给定且为正数。"""
    bpm = as_float(bpm, f"{where} bpm")
    fps = as_float(fps, f"{where} fps")
    offset = as_float(offset, f"{where} offset")
    if bpm <= 0 or fps <= 0:
        raise ParseError(f"{where} 数值非法：bpm={bpm} / fps={fps}（须均 > 0）")
    if meter is not None:
        meter = int(as_float(meter, f"{where} meter"))
        if meter < 1:
            raise ParseError(f"{where} 数值非法：meter={meter}（须 >= 1）")
    if confidence is not None:
        confidence = as_float(confidence, f"{where} confidence")
        if not 0.0 <= confidence <= 1.0:
            raise ParseError(f"{where} 数值非法：confidence={confidence}（须 0~1）")
    return {"bpm": bpm, "fps": fps, "offset": offset, "lead": offset,
            "meter": meter, "confidence": confidence, "beat_sec": 60.0 / bpm}


def parse_grid_decl(value: str) -> dict:
    """解析 `bpm=120,offset=0,fps=24,meter=4[,confidence=0.8]`。"""
    kv: dict[str, str] = {}
    for part in re.split(r"[,，;；\s]+", value.strip()):
        if not part:
            continue
        if "=" in part:
            k, v = part.split("=", 1)
        elif ":" in part or "：" in part:
            k, v = re.split(r"[:：]", part, 1)
        else:
            raise ParseError(f"节拍网格声明格式无法识别：「{part}」")
        key = k.strip().lower()
        if not key or not v.strip():
            raise ParseError(f"节拍网格声明格式无法识别：「{part}」")
        kv[key] = v.strip()
    if "bpm" not in kv or "fps" not in kv:
        raise ParseError("节拍网格声明缺 bpm 或 fps（须形如 bpm=120,offset=0,fps=24,meter=4）")
    return make_grid(kv["bpm"], kv["fps"], kv.get("offset", "0"),
                     kv.get("meter"), kv.get("confidence"))


def parse_frames(value: str, where: str) -> tuple[int, int] | None:
    mf, mt = FRAME_FROM_RE.search(value), FRAME_TO_RE.search(value)
    if not mf and not mt:
        return None
    if not (mf and mt):
        raise ParseError(f"{where} 入出帧只写了半边：「{value}」")
    f, t = int(mf.group(1)), int(mt.group(1))
    if t < f:
        raise ParseError(f"{where} 入出帧非法：to={t} < from={f}")
    return f, t


def is_accent(value: str) -> bool:
    v = (value or "").strip().strip("[]【】()（） ").lower()
    return bool(v) and (v in ACCENT_TRUE or "重音" in v or "强拍" in v)


def parse_plan_md(text: str) -> list[dict]:
    cuts: list[dict] = []
    cur: dict | None = None
    for lineno, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if CUT_HEAD_RE.match(s):
            cur = {"id": s, "lineno": lineno, "frames": None, "grid": None,
                   "peaks": [], "onscreen": "", "dialogue": "", "picture": "",
                   "accent": False, "cut_rate": None, "exempt": set()}
            cuts.append(cur)
            continue
        if cur is None:
            continue
        m = FIELD_LINE_RE.match(s)
        if not m:
            continue
        key, value = logical_field(m.group(1)), m.group(2).strip()
        # 豁免词看「任一字段行的值」，不要求字段名可识别（追加式：不影响既有字段解析）
        cur["exempt"] |= exempt_codes(value)
        if key is None:
            continue
        where = f"{cur['id']}(行{lineno})"
        if key == "入出帧":
            if cur["frames"] is not None:
                raise ParseError(f"{where} 重复入出帧声明")
            cur["frames"] = parse_frames(value, where)
        elif key == "节拍网格":
            if cur["grid"] is not None:
                raise ParseError(f"{where} 重复节拍网格声明")
            cur["grid"] = parse_grid_decl(value)
        elif key == "音效":
            cur["peaks"].extend(int(x) for x in PEAK_RE.findall(value))
        elif key == "剪辑率":
            num = NUMBER_RE.search(value)
            cur["cut_rate"] = float(num.group(0)) if num else None
        elif key == "画面文字":
            cur["onscreen"] = (cur["onscreen"] + " " + value).strip()
        elif key == "台词":
            cur["dialogue"] = (cur["dialogue"] + " " + value).strip()
        elif key == "画面":
            cur["picture"] = value
        elif key == "重音":
            cur["accent"] = cur["accent"] or is_accent(value)
    if not cuts:
        raise ParseError("未找到任何 `## CUT-NN` 段，剪辑单格式无法识别")
    if not any(c["frames"] or c["grid"] or c["peaks"] or c["onscreen"]
               for c in cuts):
        raise ParseError("CUT 段存在，但未解析出任何入出帧/网格/音效/画面文字字段")
    return cuts


def parse_plan_json(text: str) -> tuple[list[dict], int | None]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ParseError(f"JSON 解析失败：{exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("shots"), list) or not data["shots"]:
        raise ParseError("JSON plan 格式无法识别：须含非空 shots 数组")
    song = data.get("song") if isinstance(data.get("song"), dict) else {}
    fps = data.get("fps") or song.get("fps")
    bpm = song.get("bpm") or data.get("bpm")
    grid = None
    if bpm is not None or fps is not None:
        if bpm is None or fps is None:
            raise ParseError("JSON 网格声明不完整：须同时有 song.bpm 与 fps")
        grid = make_grid(bpm, fps, song.get("offset", data.get("lead", 0)),
                         song.get("meter"), song.get("confidence"), "JSON 网格")
    voice_map: dict[str, str] = {}
    for v in data.get("voice") or []:
        if isinstance(v, dict):
            voice_map[str(v.get("shot", ""))] = str(v.get("text") or v.get("台词") or "")
    peaks: dict[str, list[int]] = {}
    for s in data.get("sfx") or []:
        if isinstance(s, dict) and s.get("shot") is not None and s.get("peak") is not None:
            sid = str(s["shot"])
            try:
                peaks.setdefault(sid, []).append(int(s["peak"]))
            except (TypeError, ValueError) as exc:
                raise ParseError(f"JSON sfx peak 非法：{s.get('peak')}") from exc
    music = data.get("music") if isinstance(data.get("music"), dict) else {}
    song_frames = data.get("total_frames") or music.get("end")
    if song_frames is not None:
        try:
            song_frames = int(song_frames)
        except (TypeError, ValueError) as exc:
            raise ParseError(f"JSON 总帧数非法：{song_frames}") from exc
    cuts: list[dict] = []
    for idx, shot in enumerate(data["shots"], 1):
        if not isinstance(shot, dict):
            raise ParseError(f"JSON shots[{idx}] 不是对象")
        sid = str(shot.get("id") or f"SHOT-{idx:03d}")
        f = shot.get("from")
        frames = None
        if f is not None:
            try:
                f = int(f)
            except (TypeError, ValueError) as exc:
                raise ParseError(f"JSON shot {sid} from 非法：{f}") from exc
            t = shot.get("to")
            if t is None and shot.get("duration") is not None:
                t = f + int(round(float(shot["duration"])))
            if t is None and shot.get("start_s") is not None and shot.get("end_s") is not None:
                t = f + int(round((float(shot["end_s"]) - float(shot["start_s"])) *
                                  (grid["fps"] if grid else 24.0)))
            if t is None:
                raise ParseError(f"JSON shot {sid} 缺 to/duration，无法推算入出帧")
            t = int(t)
            if t < f:
                raise ParseError(f"JSON shot {sid} 入出帧非法：to={t} < from={f}")
            frames = (f, t)
        accent = bool(shot.get("accent") or shot.get("重音") or
                      shot.get("weight") == "big" or
                      shot.get("role") in ("impact", "section"))
        exempt: set = set()
        for v in shot.values():
            if isinstance(v, str):
                exempt |= exempt_codes(v)
        cuts.append({"id": sid, "lineno": idx, "frames": frames, "grid": grid,
                     "peaks": list(peaks.get(sid, [])),
                     "onscreen": str(shot.get("text") or shot.get("onscreen") or ""),
                     "dialogue": voice_map.get(sid, "") or str(shot.get("dialogue") or ""),
                     "picture": str(shot.get("picture") or shot.get("画面") or ""),
                     "accent": accent,
                     "cut_rate": shot.get("cut_rate") or shot.get("剪辑率"),
                     "exempt": exempt})
    if not any(c["frames"] for c in cuts):
        raise ParseError("JSON shots 无任何 from/to，无法核对帧号")
    return cuts, song_frames


def nearest(frame: int, lead: float, step_sec: float, fps: float) -> tuple[int, int]:
    """回算最近网格帧与 k（k 不取负），用于 OFF_GRID / 乐句尾判定。"""
    k = max(0, round((frame / fps - lead) / step_sec))
    return round((lead + k * step_sec) * fps), k


def han_count(text: str) -> int:
    return len(HAN_RE.findall(text or ""))


def check(cuts: list[dict], song_frames: int | None) -> tuple[list, list]:
    errors: list[tuple[str, str]] = []
    warns: list[tuple[str, str]] = []
    gridded = [c for c in cuts if c["grid"]]
    fps = gridded[0]["grid"]["fps"]

    def where(c: dict) -> str:
        return f"{c['id']}(行{c['lineno']})"

    # E1 / E2：有网格声明才做算术核对
    for c in gridded:
        g = c["grid"]
        if c["frames"]:
            f, t = c["frames"]
            expect, k = nearest(f, g["lead"], g["beat_sec"], g["fps"])
            if abs(f - expect) > TOL_FRAMES:
                errors.append((where(c), f"E1 OFF_GRID：from={f} 不在网格近邻 "
                                          f"round((lead+k*{g['beat_sec']:.4f})*{g['fps']:g})"
                                          f"（最近 k={k}→{expect}，容差 ±{TOL_FRAMES} 帧）"))
            need = round((SHORT_READ_BASE + han_count(c["onscreen"]) / SHORT_READ_CPS) * g["fps"])
            if c["onscreen"] and t - f < need:
                errors.append((where(c), f"E2 SHORT_READ：画面文字 {han_count(c['onscreen'])} 字"
                                          f"驻留 {t - f} 帧 < 需 {need} 帧"
                                          f"（0.4s + 字数/6，{g['fps']:g}fps）"))
        if c["peaks"] and not c["frames"]:
            errors.append((where(c), f"E4 SFX_LATE：声明 peak 但本 CUT 无 to 可比"))

    # E3：同序列相邻 CUT 连续性（不依赖网格，只依赖两段都有入出帧）
    for prev, nxt in zip(cuts, cuts[1:]):
        if prev["frames"] and nxt["frames"]:
            gap = nxt["frames"][0] - prev["frames"][1]
            if abs(gap) > TOL_FRAMES:
                kind = "GAP" if gap > 0 else "OVERLAP"
                errors.append((f"{where(prev)} → {where(nxt)}",
                               f"E3 GAP_OR_OVERLAP：上段 to={prev['frames'][1]}，"
                               f"下段 from={nxt['frames'][0]}，{kind}={gap} 帧"
                               f"（容差 ±{TOL_FRAMES} 帧）"))

    # E4：音效峰值必须落在剪辑帧
    for c in cuts:
        for peak in c["peaks"]:
            if c["frames"] and peak != c["frames"][1]:
                errors.append((where(c), f"E4 SFX_LATE：音效 peak=@{peak} 但本 CUT to="
                                          f"{c['frames'][1]}（峰值须落剪辑帧）"))

    # E5：曲目总帧（--song-frames 或 JSON total_frames 声明）
    if song_frames is not None:
        for c in cuts:
            if c["frames"] and any(x > song_frames for x in c["frames"]):
                errors.append((where(c), f"E5 PAST_SONG：入出帧 {c['frames']} 超出曲目总帧 "
                                          f"{song_frames}"))

    # E6：末 CUT 落在乐句末（须声明 meter）
    tail = [c for c in gridded if c["grid"]["meter"] and c["frames"]]
    if tail:
        c = tail[-1]
        g = c["grid"]
        to = c["frames"][1]
        phrase_sec = g["meter"] * g["beat_sec"]
        expect, k = nearest(to, g["lead"], phrase_sec, g["fps"])
        if abs(to - expect) > TOL_FRAMES:
            errors.append((where(c), f"E6 ENDS_MID_PHRASE：末帧 to={to} 不在乐句末 "
                                      f"round((lead+k*{g['meter']}*{g['beat_sec']:.4f})"
                                      f"*{g['fps']:g})（最近 k={k}→{expect}）"))

    accents = [c for c in cuts if c["accent"] and c["frames"]]
    accent_frames = sorted(c["frames"][0] for c in accents)

    # W7：重音落点不在强拍
    for c in accents:
        g = c["grid"]
        if g and g["meter"]:
            k = max(0, round((c["frames"][0] / g["fps"] - g["lead"]) / g["beat_sec"]))
            if k % g["meter"] != 0:
                warns.append((where(c), f"W7 BIG_OFF_BAR：重音落点 k={k}，k % meter "
                                         f"({g['meter']}) = {k % g['meter']} != 0（不在强拍）"))

    # W8：任意 30 秒内重音 > 3（滑窗）；W8 豁免段（蒙太奇段/音乐主导段）的重音不参与统计
    flood_frames = sorted(c["frames"][0] for c in accents if "W8" not in c["exempt"])
    window = FLOOD_WINDOW_S * fps
    left = 0
    peak_count = 0
    for right, frame in enumerate(flood_frames):
        while flood_frames[left] <= frame - window:
            left += 1
        peak_count = max(peak_count, right - left + 1)
    if peak_count > FLOOD_MAX:
        warns.append(("全片", f"W8 ACCENT_FLOOD：{FLOOD_WINDOW_S:g}s 内重音 {peak_count} 次"
                               f" > {FLOOD_MAX}（阈值人工裁定，只提示不阻断）"))

    # W9：两小节内重复重音
    bars = [g["meter"] for g in (c["grid"] for c in gridded) if g and g["meter"]]
    if bars:
        two_bar = 2 * bars[0] * gridded[0]["grid"]["beat_sec"] * fps
        close = [(a, b) for a, b in zip(accent_frames, accent_frames[1:])
                 if 0 < b - a < two_bar]
        if close:
            a, b = close[0]
            warns.append(("全片", f"W9 ACCENT_CROWD：两小节内重复重音（{a}→{b} 帧，"
                                   f"两小节={two_bar:.0f} 帧）"))

    # W10：重音压台词（音乐主导段豁免：故意压对白）
    for c in accents:
        if c["dialogue"] and "W10" not in c["exempt"]:
            warns.append((where(c), "W10 HIT_UNDER_VOICE：重音 CUT 同时含台词"
                                     "（重音落在人声上会盖字，建议错开或降重音）"))

    # W11：相邻同画面且前段 > 5s（蒙太奇段/调度长镜豁免：重复与长镜是刻意句法）
    stall_fps = fps
    for prev, nxt in zip(cuts, cuts[1:]):
        if ("W11" in prev["exempt"] or "W11" in nxt["exempt"]):
            continue
        if (prev["picture"] and prev["picture"] == nxt["picture"] and prev["frames"]
                and prev["frames"][1] - prev["frames"][0] > STALL_S * stall_fps):
            dur = prev["frames"][1] - prev["frames"][0]
            warns.append((f"{where(prev)} → {where(nxt)}",
                          f"W11 STALL：相邻画面相同且前段 {dur} 帧 > {STALL_S:g}s"
                          "（建议补动作/切镜或改画面）"))

    # W12：低置信度网格（禁盲信自动检测）
    confidences = [c["grid"]["confidence"] for c in gridded
                   if c["grid"]["confidence"] is not None]
    low = [v for v in confidences if v < LOW_CONF]
    if low:
        warns.append(("全片", f"W12 LOW_CONFIDENCE：网格 confidence={min(low):.2f} < {LOW_CONF}"
                               "（提醒人工试听确认强拍，禁盲信自动检测）"))
    return errors, warns


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="节拍网格剪辑单门禁（6 ERROR + 6 WARN，opt-in）")
    ap.add_argument("--plan", help="剪辑单.md（`## CUT-NN` 段）")
    ap.add_argument("--json", dest="json_path", help="JSON plan（可选，运行时不依赖 vendor）")
    ap.add_argument("--song-frames", type=int, help="曲目总帧数；不传则 PAST_SONG 跳过")
    ap.add_argument("--strict", action="store_true", help="WARN 升 ERROR（门禁降级通则）")
    args = ap.parse_args(argv)

    if bool(args.plan) == bool(args.json_path):
        print("ERROR: FAIL-closed —— 须且只须给 --plan 或 --json 其一")
        print("FAIL 1 项")
        return 1
    path = Path(args.plan or args.json_path)
    try:
        if not path.exists() or not path.is_file():
            raise ParseError(f"文件不存在或不是普通文件：{path}")
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        if args.plan:
            cuts = parse_plan_md(text)
            song_frames = args.song_frames
        else:
            cuts, json_frames = parse_plan_json(text)
            song_frames = args.song_frames if args.song_frames is not None else json_frames
    except (ParseError, OSError, UnicodeError, TypeError, ValueError) as exc:
        print(f"ERROR: FAIL-closed —— 解析失败：{exc}")
        print("FAIL 1 项")
        return 1

    if not any(c["grid"] for c in cuts):
        print("SKIP: 无网格声明，本门禁 opt-in 未启用")
        return 0

    errors, warns = check(cuts, song_frames)
    if args.strict and warns:
        errors.extend((w, "[strict] " + m) for w, m in warns)
        warns = []
    rates = [c["cut_rate"] for c in cuts if c["cut_rate"] is not None]
    gridded = [c for c in cuts if c["grid"]]
    g0 = gridded[0]["grid"]
    rate_txt = (f" / 剪辑率声明 {len(rates)} 段（{', '.join(f'{r:g}' for r in rates)} 镜/分钟）"
                if rates else "")
    print(f"== 节拍网格门禁 ==  CUT {len(cuts)} / 带网格 {len(gridded)} / "
          f"bpm={g0['bpm']:g} fps={g0['fps']:g} meter={g0['meter']} / strict={args.strict}"
          f"{rate_txt}")
    for w, msg in errors:
        print(f"  [ERROR] {w}｜{msg}")
    for w, msg in warns:
        print(f"  [WARN ] {w}｜{msg}")
    print(f"结果：ERROR {len(errors)} / WARN {len(warns)}")
    if errors:
        print(f"FAIL {len(errors)} 项")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
