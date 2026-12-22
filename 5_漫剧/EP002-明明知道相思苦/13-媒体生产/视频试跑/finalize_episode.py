#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""两集拆分定稿（方案 A）：EP001 / EP002 各自成片，字幕按集重算烧录。

依据：《明明知道相思苦》剧本为两集设计（EP001 75s/6 场、EP002 90s/5 场，
EP002 片头回顾 3-5s 已由 S101-S103 承载）。原 70 镜 concat 把两集拼成
一支 218s 导致 11 个时空段跳跃（用户验收反馈「情节一直在跳」），本脚本
回到剧本分集结构，从已产出的两集慢剪片段分别出片。

输入：
  _慢剪清单-EP001.json / _慢剪清单-EP002.json（rebuild_slowcut.py 产出）
  _镜头实际时长.json（v1 全 70 镜时轴，供镜内偏移换算）
  台词字幕.srt（29 条全量，cue 顺序 = 全片对白镜镜序，EP001 前 14 条 / EP002 后 15 条）
输出：
  EP001-成片-定稿.mp4 + 台词字幕_EP001.srt
  EP002-成片-定稿.mp4 + 台词字幕_EP002.srt
字幕样式：16 号微软雅黑（用户裁决 2026-12-12）。
"""
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

FF = "D:/ComfyUI-aki-v3.2/ffmpeg-bin/ffmpeg.exe"
BASE = Path("D:/AIShortDrama/5_漫剧/EP002-明明知道相思苦/13-媒体生产/视频试跑")
DUR_JSON = BASE / "_镜头实际时长.json"
SRT_SRC = BASE / "台词字幕.srt"

# 全片 29 对白镜镜序（cue 顺序与此一致）；按集拆分
EP1_DLG = ["S004", "S005", "S006", "S007", "S009", "S012", "S018", "S019", "S020",
           "S021", "S022", "S023", "S025", "S033"]                                  # 前 14 条
EP2_DLG = ["S105", "S106", "S108", "S109", "S110", "S114", "S115", "S117", "S118",
           "S119", "S120", "S125", "S127", "S129", "S134"]                          # 后 15 条

STYLE = ("FontName=Microsoft YaHei,FontSize=16,PrimaryColour=&HFFFFFF&,"
         "OutlineColour=&H000000&,Outline=1,Shadow=0,MarginV=40")

EPS = [
    {"name": "EP001", "manifest": BASE / "_慢剪清单-EP001.json",
     "dlg": EP1_DLG, "cue_slice": (0, 14),
     "final": BASE / "EP001-成片-定稿.mp4", "srt": BASE / "台词字幕_EP001.srt"},
    {"name": "EP002", "manifest": BASE / "_慢剪清单-EP002.json",
     "dlg": EP2_DLG, "cue_slice": (14, 29),
     "final": BASE / "EP002-成片-定稿.mp4", "srt": BASE / "台词字幕_EP002.srt"},
]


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
    # v1 全 70 镜时轴起点（镜内偏移换算基准，两集通用：同一镜的源时长一致）
    d = json.loads(DUR_JSON.read_text(encoding="utf-8"))
    orig_starts = {}
    cum = 0.0
    for x in d:
        orig_starts[x["sid"]] = cum
        cum += x["actual"]

    cues_all = parse_srt(SRT_SRC)
    assert len(cues_all) == 29, f"全量 cue {len(cues_all)} != 29"

    for ep in EPS:
        print(f"===== {ep['name']} =====")
        man = json.loads(ep["manifest"].read_text(encoding="utf-8"))
        shots = man["shots"]
        assert len(shots) == 35, f"{ep['name']} 期望 35 镜，实际 {len(shots)}"

        # 1) concat 无字幕版
        concat_txt = BASE / f"_concat_slowcut_{ep['name']}.txt"
        concat_txt.write_text("\n".join(f"file '{x['out']}'" for x in shots) + "\n",
                              encoding="utf-8")
        silent = BASE / f"{ep['name']}-无字幕版.mp4"
        subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0",
                        "-i", str(concat_txt), "-c", "copy", str(silent)], check=True)
        print(f"[concat] {len(shots)} 镜 → {silent.name}")

        # 2) 本集字幕重算（cue 按位置切片对应对白镜）
        new_starts = {}
        cum = 0.0
        for x in shots:
            new_starts[x["sid"]] = cum
            cum += x["real_dur"]
        total = cum

        lo, hi = ep["cue_slice"]
        cues = cues_all[lo:hi]
        assert len(cues) == len(ep["dlg"]), f"{ep['name']} cue {len(cues)} != {len(ep['dlg'])}"
        out_cues = []
        for (a, c, text), sid in zip(cues, ep["dlg"]):
            offset = a - orig_starts[sid]
            assert -0.15 <= offset <= 1.5, f"{sid} 镜内偏移异常 {offset:.2f}s"
            na = new_starts[sid] + offset
            nc = na + (c - a)
            out_cues.append((na, nc, text))
            print(f"  {sid}: {fmt(a)} → {fmt(na)}")
        ep["srt"].write_text(
            "\n\n".join(f"{i+1}\n{fmt(a)} --> {fmt(c)}\n{t}"
                        for i, (a, c, t) in enumerate(out_cues)) + "\n",
            encoding="utf-8")
        print(f"[字幕] {len(out_cues)} 条 → {ep['srt'].name}，总时长 {total:.1f}s")

        # 3) 烧录 + x264
        tmpd = Path(tempfile.mkdtemp(prefix="subburn_"))
        srt_tmp = tmpd / "subs.srt"
        shutil.copy(str(ep["srt"]), str(srt_tmp))
        srt_ff = srt_tmp.as_posix().replace(":", "\\:")
        cmd = [FF, "-y", "-v", "error", "-i", str(silent),
               "-vf", f"subtitles='{srt_ff}':force_style='{STYLE}'",
               "-c:v", "libx264", "-preset", "medium", "-crf", "20",
               "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
               str(ep["final"])]
        subprocess.run(cmd, check=True)
        shutil.rmtree(tmpd, ignore_errors=True)
        print(f"[成片] {ep['final'].name}")

        r = subprocess.run([FF, "-i", str(ep["final"])], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        for ln in r.stderr.splitlines():
            if "Duration:" in ln or "Stream #" in ln:
                print("  " + ln.strip())


if __name__ == "__main__":
    main()
