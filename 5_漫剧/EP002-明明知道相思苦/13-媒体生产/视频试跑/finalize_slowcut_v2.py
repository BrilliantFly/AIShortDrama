#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""慢剪 v2 定稿：concat 擦除版慢剪片段 + 29 条对白字幕统一剪辑层 SRT 重算
+ ffmpeg subtitles(libass) 烧录 + libx264 终编码（工单：x264 提升画质）。

输入：_慢剪清单-v2.json（rebuild_slowcut.py --src _concat_c12b29_erased.txt 产出）
输出：EP002-成片-慢剪v2-定稿版.mp4

字幕源：台词字幕.srt（29 条全量，v1 时轴，顺序=29 对白镜镜序 DLG_ORDER）
重算规则：对白镜原速（slow=1.0）→ 镜内偏移不变，镜起点随新时长重排。
"""
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

FF = "D:/ComfyUI-aki-v3.2/ffmpeg-bin/ffmpeg.exe"
BASE = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
MANIFEST = BASE / "_慢剪清单-v2.json"
DUR_JSON = BASE / "_镜头实际时长.json"
SRT_SRC = BASE / "台词字幕.srt"

# 29 对白镜镜序（cue 顺序与此一致）
DLG_ORDER = ["S004", "S005", "S006", "S007", "S009", "S012", "S018", "S019", "S020",
             "S021", "S022", "S023", "S025", "S033", "S105", "S106", "S108", "S109",
             "S110", "S114", "S115", "S117", "S118", "S119", "S120", "S125", "S127",
             "S129", "S134"]


def sec(t):
    h, m, rest = t.split(":")
    s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


def fmt(t):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    ms = int(round((t - int(t)) * 1000))
    if ms == 1000:
        s += 1
        ms = 0
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def parse_srt(path):
    txt = path.read_text(encoding="utf-8").strip()
    cues = []
    for b in re.split(r"\n\s*\n", txt):
        L = [x for x in b.split("\n") if x.strip()]
        if len(L) < 3:
            continue
        a, c = L[1].split(" --> ")
        cues.append((sec(a), sec(c), "\n".join(L[2:])))
    return cues


def main():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    shots = man["shots"]
    assert len(shots) == 70, f"期望 70 镜，实际 {len(shots)}"
    outs = [x["out"] for x in shots]

    # 1) concat 无字幕版（各镜已 libx264，流 copy 无损）
    concat_txt = BASE / "_concat_slowcut_v2.txt"
    concat_txt.write_text("\n".join(f"file '{p}'" for p in outs) + "\n", encoding="utf-8")
    silent = BASE / "EP002-成片-慢剪v2-无字幕版.mp4"
    subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", str(concat_txt), "-c", "copy", str(silent)], check=True)
    print(f"[concat] {len(outs)} 镜 → {silent.name}")

    # 2) 29 条 SRT 重算
    d = json.loads(DUR_JSON.read_text(encoding="utf-8"))
    orig_starts = {}
    cum = 0.0
    for x in d:
        orig_starts[x["sid"]] = cum
        cum += x["actual"]
    new_starts = {}
    cum = 0.0
    for x in shots:
        new_starts[x["sid"]] = cum
        cum += x["real_dur"]
    total_new = cum

    cues = parse_srt(SRT_SRC)
    assert len(cues) == len(DLG_ORDER) == 29, f"cue {len(cues)} != 29"
    out_cues = []
    for (a, c, text), sid in zip(cues, DLG_ORDER):
        offset = a - orig_starts[sid]
        assert -0.15 <= offset <= 1.5, f"{sid} 镜内偏移异常 {offset:.2f}s（cue与镜对不上）"
        na = new_starts[sid] + offset
        nc = na + (c - a)
        out_cues.append((na, nc, text))
        print(f"  {sid}: {fmt(a)} → {fmt(na)}")
    srt_new = BASE / "台词字幕_慢剪v2.srt"
    srt_new.write_text(
        "\n\n".join(f"{i+1}\n{fmt(a)} --> {fmt(c)}\n{t}" for i, (a, c, t) in enumerate(out_cues)) + "\n",
        encoding="utf-8")
    print(f"[字幕] 29 条重算 → {srt_new.name}，成片总时长 {total_new:.1f}s")

    # 3) ffmpeg subtitles 烧录 + libx264 终编码
    #    Windows 中文路径转义坑：srt 复制到 ASCII 临时目录
    tmpd = Path(tempfile.mkdtemp(prefix="subburn_"))
    srt_tmp = tmpd / "subs.srt"
    shutil.copy(str(srt_new), str(srt_tmp))
    srt_ff = srt_tmp.as_posix().replace(":", "\\:")   # ffmpeg 滤镜路径转义
    style = ("FontName=Microsoft YaHei,FontSize=16,PrimaryColour=&HFFFFFF&,"
             "OutlineColour=&H000000&,Outline=1,Shadow=0,MarginV=40")
    final = BASE / "EP002-成片-慢剪v2-定稿版.mp4"
    cmd = [FF, "-y", "-v", "error", "-i", str(silent),
           "-vf", f"subtitles='{srt_ff}':force_style='{style}'",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
           str(final)]
    subprocess.run(cmd, check=True)
    shutil.rmtree(tmpd, ignore_errors=True)
    print(f"[成片] {final.name}")

    # 4) 规格
    r = subprocess.run([FF, "-i", str(final)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    for ln in r.stderr.splitlines():
        if "Duration:" in ln or "Stream #" in ln:
            print("  " + ln.strip())


if __name__ == "__main__":
    main()
