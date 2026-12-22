#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ASR / 字幕时间对齐门禁（EP001 第 3/4 句字幕错位 2.6s 事故的机械防线）。

方法（来自 fl2v §2bis 实跑记录）：
  1) 段级 ASR 给出每句台词的真实语音窗；
  2) 若 ASR 只给音频片段，用 RMS 能量包络的互相关在成片音轨中定位该片段的真实起点；
  3) 真实起点 - SRT 标注起点 = 字幕偏移；超过阈值 FAIL。
  无 ASR 时仍可做「SRT 逐字 vs 剧本台词」的错字门禁，时间项记 TODO。

只用标准库。成片 wav 需 16-bit PCM（wave 模块可读）；video 需本机 ffmpeg。

用法：
  python check_asr_subtitles.py --srt 台词字幕.srt --script 台词文本.json \
      --asr-json asr_segments.json --wav 成片.wav --report asr_gate.json

asr_segments.json 支持：
  {"segments":[{"text":"台词","start":12.3,"end":14.1}, ...]}
  {"segments":[{"text":"台词","audio":"seg001.wav"}, ...]}   # 用互相关定位

--asr-txt 支持 AudioTranscribe 真实输出（段数与 SRT 不必一一对应）：
  [0:5.150,0:7.900,0]  你这个位置10年前也占着。
对合并/拆分句按「文本相似度 + 时间窗」对齐，部分匹配记 WARN 不静默 PASS。

2026-12-22 补（F196 语言签核强制化）：
  --expect-language zh 启用「非目标语言字符占比」门——ASR 文本中若韩文/假名/
  西里尔/阿拉伯等目标语言外字符占比超阈值，判 FAIL（H3 audioMode=generate
  对无台词段吐韩语碎词的实测坑，经验库 §6.5）。原脚本只判字幕对齐、不判语言，
  导致语言签核规则无执行落点；本次更新脚本本身而非绕过另造。
"""
import argparse
import array
import difflib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import wave
from pathlib import Path

HOP_S = 0.05          # 能量包络步长
DEFAULT_PAD_S = 2.0   # 互相关搜索半径


def parse_srt(text):
    """解析 SRT -> [{index,start,end,text}]，容错空行与 CRLF。"""
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip())
    out = []
    for block in blocks:
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        if len(lines) < 2:
            continue
        m = re.search(r"(\d{2}):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*"
                      r"(\d{2}):(\d{2}):(\d{2})[,.](\d{1,3})", lines[1])
        if not m:
            continue
        g = m.groups()
        start = int(g[0]) * 3600 + int(g[1]) * 60 + int(g[2]) + int(g[3]) / (10 ** len(g[3]))
        end = int(g[4]) * 3600 + int(g[5]) * 60 + int(g[6]) + int(g[7]) / (10 ** len(g[7]))
        out.append({"index": int(lines[0]) if lines[0].isdigit() else len(out) + 1,
                    "start": start, "end": end, "text": " ".join(lines[2:])})
    return out


def normalize_text(s):
    """逐字比对归一化：去标点/空白/大小写，保留中文与拉丁字母数字。"""
    return "".join(ch.lower() for ch in (s or "")
                   if not unicodedata.category(ch).startswith(("P", "Z", "C")))


def similarity(a, b):
    a, b = normalize_text(a), normalize_text(b)
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()


# 非目标语言字符判定（F196 / 经验库 §6.5）：H3 对无台词段吐韩语碎词。
# 按 Unicode 区段识别，避开中文/拉丁/数字/标点。
FOREIGN_SCRIPTS = {
    "hangul": (0xAC00, 0xD7A3),        # 韩文音节
    "hangul_jamo": (0x1100, 0x11FF),   # 韩文字母
    "hiragana": (0x3040, 0x309F),      # 日文平假名
    "katakana": (0x30A0, 0x30FF),      # 日文片假名
    "cyrillic": (0x0400, 0x052F),      # 西里尔
    "arabic": (0x0600, 0x06FF),        # 阿拉伯
    "thai": (0x0E00, 0x0E7F),          # 泰文
}


def foreign_char_ratio(text: str, expect: str = "zh") -> tuple[float, dict]:
    """返回 (非目标语言字符占比, {语种: 字符数})。expect 目前支持 zh。"""
    if expect.lower() != "zh":
        return 0.0, {}
    chars = [c for c in (text or "")
             if not unicodedata.category(c).startswith(("P", "Z", "C"))]
    if not chars:
        return 0.0, {}
    hits: dict = {}
    for c in chars:
        cp = ord(c)
        for name, (lo, hi) in FOREIGN_SCRIPTS.items():
            if lo <= cp <= hi:
                hits[name] = hits.get(name, 0) + 1
                break
    return sum(hits.values()) / len(chars), hits


def read_wav_mono(path):
    """读取 16-bit PCM wav -> (samples, rate)；非 16-bit 直接报错，避免静默误判。"""
    with wave.open(str(path), "rb") as w:
        rate, sw, ch = w.getframerate(), w.getsampwidth(), w.getnchannels()
        raw = w.readframes(w.getnframes())
    if sw == 2:
        vals = array.array("h")
        vals.frombytes(raw)
    elif sw == 1:
        vals = array.array("b")
        vals.frombytes(raw)
    else:
        raise ValueError(f"仅支持 8/16-bit PCM，当前 sampwidth={sw}")
    if ch > 1:
        vals = array.array("h", ((vals[i] + vals[i + 1]) // 2 for i in range(0, len(vals) - 1, ch)))
    return vals, rate


def rms_envelope(samples, rate, hop_s=HOP_S):
    """RMS 能量包络（步长 50ms），返回 (包络, 每帧秒数)。"""
    step = max(1, int(rate * hop_s))
    if not samples:
        return [], hop_s
    env = []
    for i in range(0, len(samples), step):
        chunk = samples[i:i + step]
        env.append((sum(v * v for v in chunk) / len(chunk)) ** 0.5)
    return env, step / rate


def find_lag(long_env, short_env, max_lag_frames):
    """归一化互相关：返回 short 在 long 中的帧偏移（正=更靠后）。"""
    if not long_env or not short_env or len(short_env) > len(long_env):
        return None
    short_energy = sum(v * v for v in short_env) ** 0.5
    if short_energy == 0:
        return None
    best_lag, best_score = None, -1.0
    n = len(short_env)
    for lag in range(-max_lag_frames, max_lag_frames + 1):
        if lag < 0:
            s, l = -lag, 0
        else:
            s, l = 0, lag
        if l + n > len(long_env):
            continue
        window = long_env[l:l + n]
        energy = sum(v * v for v in window) ** 0.5
        if energy == 0:
            continue
        score = sum(a * b for a, b in zip(window, short_env)) / (energy * short_energy)
        if score > best_score:
            best_score, best_lag = score, lag
    return best_lag


def locate_audio_start(full_env, seg_env, hop, pad_s=DEFAULT_PAD_S):
    """整段成片中定位 ASR 音频片段起点（秒）；无法定位返回 None。"""
    lag = find_lag(full_env, seg_env, int(pad_s / hop))
    return lag * hop if lag is not None else None


def extract_video_wav(video, dest):
    ff = shutil.which("ffmpeg")
    if not ff:
        raise RuntimeError("需要本机 ffmpeg 才能从视频抽 wav；也可直接给 --wav")
    cmd = [ff, "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000",
           "-c:a", "pcm_s16le", str(dest)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def load_segments(path):
    if not path:
        return []
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    segs = data.get("segments", data) if isinstance(data, dict) else data
    return segs if isinstance(segs, list) else []


def parse_asr_transcript(text):
    """解析 AudioTranscribe 真实输出：[0:5.150,0:7.900,0]  台词 -> 段列表。"""
    segs = []
    for line in text.replace("\r\n", "\n").splitlines():
        m = re.match(r"^\[(\d{1,2}):(\d{1,2}(?:\.\d+)?)\s*,\s*"
                     r"(\d{1,2}):(\d{1,2}(?:\.\d+)?)\s*,\s*(\d+)\]\s*(.+)$", line.strip())
        if not m:
            continue
        sm, ss, em, es, spk, text = m.groups()
        start = int(sm) * 60 + float(ss)
        end = int(em) * 60 + float(es)
        segs.append({"text": text.strip(), "start": start, "end": end,
                     "speaker": int(spk)})
    return segs


def align_segments(cues, segs, window_s=4.0, floor=0.55):
    """按文本相似度 + 时间窗给每条 SRT 找 ASR 段。

    真实转写常把相邻台词合并成一段（EP001 第3/4句）或拆成多段，按序号硬对会
    整片错位。返回每条形如 {"seg":..., "sim":..., "method":...}。
    """
    aligned = []
    for cue in cues:
        best, best_sim, best_i = None, 0.0, None
        for i, seg in enumerate(segs):
            sim = similarity(seg.get("text", ""), cue["text"])
            if sim < floor:
                continue
            t = seg.get("start")
            if t is not None and abs(float(t) - cue["start"]) > window_s:
                continue
            if sim > best_sim:
                best, best_sim, best_i = seg, sim, i
        if best is None and len(segs) == len(cues):
            i = len(aligned)
            best, best_sim, best_i = segs[i], similarity(segs[i].get("text", ""), cue["text"]), i
        aligned.append({"seg": best or {}, "sim": round(best_sim, 3), "index": best_i,
                        "method": ("text+time" if best else "none")})
    return aligned


def run(args):
    cues = [c for c in parse_srt(Path(args.srt).read_text(encoding="utf-8"))
            if not c["text"].startswith("【")]  # 解说字幕不参与逐字/时间门禁
    script = {}
    if args.script:
        raw = json.loads(Path(args.script).read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            script = {normalize_text(v): k for k, v in raw.items()}
        else:
            script = {normalize_text(v): str(i) for i, v in enumerate(raw, 1)}
    segs = load_segments(args.asr_json)
    if args.asr_txt:
        segs = parse_asr_transcript(Path(args.asr_txt).read_text(encoding="utf-8"))
    aligned = align_segments(cues, segs) if segs else []

    full_env, hop = [], HOP_S
    wav_path = None
    tmp = None
    try:
        if args.wav or args.video:
            wav_path = Path(args.wav) if args.wav else Path(tempfile.mkdtemp()) / "audio.wav"
            if args.video:
                tmp = wav_path
                extract_video_wav(args.video, wav_path)
            samples, rate = read_wav_mono(wav_path)
            full_env, hop = rms_envelope(samples, rate)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"[错误] 音轨不可用：{exc}", file=sys.stderr)
        return 2

    report = {"tool": "check_asr_subtitles",
              "thresholds": {"max_drift_s": args.max_drift,
                             "min_similarity": args.min_similarity,
                             "expect_language": args.expect_language,
                             "max_foreign_ratio": args.max_foreign_ratio},
              "inputs": {"srt": str(args.srt), "script": args.script,
                         "asr_json": args.asr_json, "asr_txt": args.asr_txt,
                         "audio": str(wav_path) if wav_path else None},
              "lines": []}
    for i, cue in enumerate(cues):
        if aligned:
            match = aligned[i]
        else:
            match = {"seg": segs[i] if i < len(segs) else {},
                     "sim": None, "index": i if i < len(segs) else None,
                     "method": "sequence"}
        seg = match["seg"]
        item = {"index": cue["index"], "srt_start": round(cue["start"], 3),
                "srt_text": cue["text"], "status": "PASS", "reason": []}
        if match["index"] is not None:
            item["asr_match"] = {"index": match["index"], "sim": match["sim"],
                                 "method": match["method"]}
        # 文本门：优先 ASR 文本，其次剧本台词
        if seg.get("text"):
            sim = similarity(seg["text"], cue["text"])
            item["asr_similarity"] = round(sim, 3)
            if sim < args.min_similarity:
                # 真实转写常把相邻台词合并成一段；部分匹配只记 WARN，时间门照常独立判。
                if (args.asr_txt and match["method"] == "text+time"
                        and (match["sim"] or 0) >= 0.55 and sim >= 0.45):
                    item["status"] = "WARN"
                    item["reason"].append(f"ASR 合并/拆分句部分匹配({sim:.2f})")
                else:
                    item["status"] = "FAIL"
                    item["reason"].append(f"ASR 文本不一致({sim:.2f})")
        elif script:
            sim = max((similarity(cue["text"], k) for k in script), default=0.0)
            item["script_similarity"] = round(sim, 3)
            if sim < args.min_similarity:
                item["status"] = "FAIL"
                item["reason"].append(f"SRT 与剧本台词不一致({sim:.2f})")
        else:
            item["status"] = "TODO"
            item["reason"].append("无 ASR 文本与剧本台词，内容未验")

        # 时间门：ASR 绝对时间优先；否则用音频片段互相关定位
        actual = seg.get("start")
        if actual is None and seg.get("audio") and full_env:
            try:
                s, r = read_wav_mono(seg["audio"])
                seg_env, _ = rms_envelope(s, r)
                actual = locate_audio_start(full_env, seg_env, hop)
            except (OSError, ValueError) as exc:
                item["reason"].append(f"ASR 片段读取失败：{exc}")
        if actual is not None:
            drift = round(float(actual) - cue["start"], 3)
            item["asr_start"] = round(float(actual), 3)
            item["drift_s"] = drift
            if abs(drift) > args.max_drift:
                item["status"] = "FAIL"
                item["reason"].append(f"字幕偏移 {drift:+.2f}s 超过 {args.max_drift}s")
        elif item["status"] == "PASS":
            item["status"] = "TODO"
            item["reason"].append("未提供 ASR 起点/音频片段，时间未验")

        # 语言门（F196）：ASR 文本非目标语言字符占比超阈值即 FAIL。
        # 只在有真实 ASR 文本时判；无 ASR 文本不臆断语言。
        if args.expect_language.lower() != "none" and seg.get("text"):
            ratio, langs = foreign_char_ratio(seg["text"], args.expect_language)
            item["foreign_ratio"] = round(ratio, 3)
            if langs:
                item["foreign_scripts"] = langs
            if ratio > args.max_foreign_ratio:
                item["status"] = "FAIL"
                item["reason"].append(
                    f"非目标语言字符占比 {ratio:.0%} > {args.max_foreign_ratio:.0%}"
                    f"（{','.join(langs)}）——疑似韩语/日语碎词，非{args.expect_language}")
        report["lines"].append(item)

    # ASR 有段但 SRT 无对应条目 = 台词漏烧字幕，必须显式列出，不能静默通过。
    matched_idx = {m["index"] for m in aligned if m["index"] is not None}
    report["unmatched_asr"] = [
        {"index": i, "start": segs[i].get("start"), "text": segs[i].get("text")}
        for i in range(len(segs)) if i not in matched_idx]
    counts = {k: sum(1 for l in report["lines"] if l["status"] == k)
              for k in ("PASS", "WARN", "FAIL", "TODO")}
    counts["unmatched_asr"] = len(report["unmatched_asr"])
    report["summary"] = counts
    report["summary"]["status"] = "FAIL" if counts["FAIL"] else ("TODO" if counts["TODO"] else "PASS")
    Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
    print(f"ASR/字幕门禁：{report['summary']['status']}  "
          f"PASS {counts['PASS']} / FAIL {counts['FAIL']} / TODO {counts['TODO']}")
    for item in report["lines"]:
        if item["status"] != "PASS":
            print(f"  #{item['index']} {item['status']}: {'；'.join(item['reason'])}")
    for un in report["unmatched_asr"]:
        print(f"  [漏烧字幕?] ASR#{un['index']} {un['start']}s: {un['text']}")
    print(f"报告：{args.report}")
    return 1 if counts["FAIL"] else 0


def main():
    ap = argparse.ArgumentParser(description="ASR / 字幕时间对齐门禁")
    ap.add_argument("--srt", required=True, help="台词字幕 SRT（解说字幕【...】自动跳过）")
    ap.add_argument("--script", help="台词文本.json：{镜号: 台词}，无 ASR 时做逐字比对")
    ap.add_argument("--asr-json", help="ASR 段结果：segments[{text,start,end} 或 {text,audio}]")
    ap.add_argument("--asr-txt", help="AudioTranscribe 真实输出 txt（[m:ss.s,m:ss.s,speaker] 台词）；与 --asr-json 二选一")
    ap.add_argument("--wav", help="成片 16-bit PCM wav（配 --asr-json 的 audio 片段做互相关）")
    ap.add_argument("--video", help="成片 mp4（需本机 ffmpeg；与 --wav 二选一）")
    ap.add_argument("--report", default="asr_gate.json", help="门禁报告落点")
    ap.add_argument("--max-drift", type=float, default=0.35, help="字幕偏移硬阈值（秒）")
    ap.add_argument("--min-similarity", type=float, default=0.92, help="逐字比对相似度阈值")
    ap.add_argument("--expect-language", default="zh",
                    help="目标语言（zh=判非中文碎词；none=关闭语言门）；默认 zh（F196 强制语言签核）")
    ap.add_argument("--max-foreign-ratio", type=float, default=0.15,
                    help="非目标语言字符占比硬阈值，默认 0.15（15%%）")
    return run(ap.parse_args())


if __name__ == "__main__":
    sys.exit(main())
