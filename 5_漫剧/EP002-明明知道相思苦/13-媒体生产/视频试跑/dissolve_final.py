#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""慢剪 v2 + dissolve 软转场定稿。

呼吸点/段落缝（8 处，簇末镜 + 大段落缝）用 xfade 0.4s 叠化，其余保持硬切；
视频 xfade 与音频 acrossfade 等量交叠（时间轴同步缩短 8×0.4s）；
字幕时间轴按缩短量重算；单一 filter_complex，全片只重编码一次。

输入：_慢剪清单-v2.json + 台词字幕_慢剪v2.srt + EP002-成片-慢剪v2-无字幕版.mp4（音源）
输出：EP002-成片-慢剪v2-定稿版-dissolve.mp4 + 台词字幕_慢剪v2-dissolve.srt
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
SRT_SRC = BASE / "台词字幕_慢剪v2.srt"
SILENT = BASE / "EP002-成片-慢剪v2-无字幕版.mp4"
XFADE_D = 0.4

# 呼吸点：缝两侧为相邻镜（切点在左镜之后）。簇末镜 + 大段落缝 S035|S101。
CUTS = ["S015", "S024", "S032", "S035", "S104", "S108", "S113", "S124"]


def sec(t):
    h, m, rest = t.split(":")
    s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


def fmt(t):
    t = max(0.0, t)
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
    assert len(shots) == 70
    sids = [x["sid"] for x in shots]

    # 1) 段切分
    cut_idx = [sids.index(c) for c in CUTS]
    assert all(0 <= i < 69 for i in cut_idx)
    segs = []
    prev = 0
    for ci in cut_idx:
        seg = shots[prev:ci + 1]
        segs.append((seg, sum(x["real_dur"] for x in seg)))
        prev = ci + 1
    seg = shots[prev:]
    segs.append((seg, sum(x["real_dur"] for x in seg)))
    print(f"切分 {len(segs)} 段：", [s[0][0]["sid"] + "-" + s[0][-1]["sid"] for s in segs])

    # 2) 段视频 concat（copy 无损）
    segdir = BASE / "_慢剪段v2"
    segdir.mkdir(exist_ok=True)
    seg_files = []
    for k, (seg, slen) in enumerate(segs, 1):
        lst = segdir / f"_seg{k}.txt"
        paths = [(BASE / x["out"]).resolve() if not Path(x["out"]).is_absolute() else Path(x["out"])
                 for x in seg]
        lst.write_text("\n".join(f"file '{p.as_posix()}'" for p in paths) + "\n", encoding="utf-8")
        f = segdir / f"seg{k}.mp4"
        subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0",
                        "-i", str(lst), "-c", "copy", str(f)], check=True)
        seg_files.append(f)
        print(f"  seg{k}: {seg[0]['sid']}-{seg[-1]['sid']} {slen:.2f}s")

    # 3) 字幕重算：cue 所在段 → 减去之前缝数×重叠
    seg_start = []
    cum = 0.0
    for _, slen in segs:
        seg_start.append(cum)
        cum += slen
    total_old = cum
    total_new = total_old - XFADE_D * (len(segs) - 1)

    cues = parse_srt(SRT_SRC)
    out_cues = []
    for (a, c, text) in cues:
        mid = (a + c) / 2
        k = len(segs) - 1
        for i in range(len(segs) - 1):
            if mid < seg_start[i + 1]:
                k = i
                break
        shift = XFADE_D * k
        out_cues.append((a - shift, c - shift, text))
    srt_new = BASE / "台词字幕_慢剪v2-dissolve.srt"
    srt_new.write_text(
        "\n\n".join(f"{i+1}\n{fmt(a)} --> {fmt(c)}\n{t}" for i, (a, c, t) in enumerate(out_cues)) + "\n",
        encoding="utf-8")
    print(f"[字幕] {len(cues)} 条 dissolve 时间轴 → {srt_new.name}；总时长 {total_old:.1f} → {total_new:.1f}s")

    # 4) 音轨段切取（无字幕版按段区间切）
    aud_files = []
    acc = 0.0
    for k, (_, slen) in enumerate(segs, 1):
        af = segdir / f"aud{k}.m4a"
        subprocess.run([FF, "-y", "-v", "error", "-ss", f"{acc:.3f}", "-t", f"{slen:.3f}",
                        "-i", str(SILENT), "-vn", "-c:a", "aac", "-b:a", "128k", str(af)],
                       check=True)
        aud_files.append(af)
        acc += slen

    # 5) filter_complex：视频统一时基 → 链式 xfade → subtitles；音频链式 acrossfade
    tmpd = Path(tempfile.mkdtemp(prefix="subburn_"))
    srt_tmp = tmpd / "subs.srt"
    shutil.copy(str(srt_new), str(srt_tmp))
    srt_ff = srt_tmp.as_posix().replace(":", "\\:")
    style = ("FontName=Microsoft YaHei,FontSize=16,PrimaryColour=&HFFFFFF&,"
             "OutlineColour=&H000000&,Outline=1,Shadow=0,MarginV=40")

    inputs = []
    for f in seg_files:
        inputs += ["-i", str(f)]
    for f in aud_files:
        inputs += ["-i", str(f)]

    fc = []
    nseg = len(segs)
    for k in range(nseg):
        fc.append(f"[{k}:v]fps=24,settb=AVTB[p{k}]")
    Lc = segs[0][1]
    prev_label = "p0"
    for k in range(1, nseg):
        off = Lc - XFADE_D
        outl = f"v{k}"
        fc.append(f"[{prev_label}][p{k}]xfade=transition=fade:duration={XFADE_D}:offset={off:.3f}[{outl}]")
        prev_label = outl
        Lc = Lc + segs[k][1] - XFADE_D
    fc.append(f"[{prev_label}]subtitles='{srt_ff}':force_style='{style}'[vout]")

    # 音频：段 k 新轴起点 A_k = seg_start[k] - 0.4*k（与视频 xfade offset 同值，帧级对位）；
    # 交叠区 afade 出入；amix 混音（normalize=0 保持原响度）
    a_in_labels = []
    for k in range(nseg):
        _, slen = segs[k]
        a_off = seg_start[k] - XFADE_D * k            # 新轴起点（秒）
        a_off_ms = int(round(a_off * 1000))
        chain = f"[{nseg + k}:a]aformat=sample_rates=32000:channel_layouts=stereo"
        chain += f",adelay=delays={max(0, a_off_ms)}:all=1"
        if k > 0:
            chain += ",afade=t=in:st=0:d=0.4"
        if k < nseg - 1:
            # 注意：afade 挂在 adelay 之后，st 必须用 delay 后坐标系
            fade_out_start = max(0.0, a_off + slen - 0.4)
            chain += f",afade=t=out:st={fade_out_start:.3f}:d=0.4"
        lbl = f"ap{k}"
        fc.append(f"{chain}[{lbl}]")
        a_in_labels.append(lbl)
    a_labels_str = "".join(f"[{x}]" for x in a_in_labels)
    fc.append(f"{a_labels_str}amix=inputs={nseg}:duration=longest:normalize=0[amixout]")
    filter_complex = ";".join(fc)

    final = BASE / "EP002-成片-慢剪v2-定稿版-dissolve.mp4"
    cmd = [FF, "-y", "-v", "error", *inputs,
           "-filter_complex", filter_complex, "-map", "[vout]", "-map", "[amixout]",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
           "-movflags", "+faststart", str(final)]
    subprocess.run(cmd, check=True)
    shutil.rmtree(tmpd, ignore_errors=True)
    print(f"[成片] {final.name}")

    r = subprocess.run([FF, "-i", str(final)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    for ln in r.stderr.splitlines():
        if "Duration:" in ln or "Stream #" in ln:
            print("  " + ln.strip())


if __name__ == "__main__":
    main()
