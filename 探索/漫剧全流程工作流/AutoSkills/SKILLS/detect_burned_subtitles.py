# -*- coding: utf-8 -*-
"""全画面烧字检测（固化自 EP002 detect_burned_v3，参数化通用）。

connectedComponentsWithStats 取面积/包围盒，避免 findContours 改图坑（EP002 实测）。
判据：白色（灰度>160 且低饱和）横条矩形，宽≥55/高12~60/宽高比≥2.4/填充率0.15~0.92。

每镜抽 8 帧采样，命中≥3 帧判疑似烧字，输出 JSON + 控制台清单。

用法（ComfyUI 自带 Python，需 cv2/numpy）：
  python detect_burned_subtitles.py --video-dir <output/...> --template "prefix-{sid}*.mp4" \
      --shots S001 S002 ... [--samples 8] [--json <报告.json>]
  # 或单视频：python detect_burned_subtitles.py --video <in.mp4> [--json 报告.json]
"""
import argparse
import json
import pathlib
import sys


def detect(frame):
    import cv2
    import numpy as np
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    white = ((g > 160) & (hsv[:, :, 1] < 85)).astype(np.uint8) * 255
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 3))
    conn = cv2.morphologyEx(white, cv2.MORPH_CLOSE, k)
    n, _lab, stats, _cents = cv2.connectedComponentsWithStats(conn, 8)
    hits = []
    for i in range(1, n):
        x, y, bw, bh, area = stats[i]
        if bw < 55 or bh < 12 or bh > 60 or bw / bh < 2.4:
            continue
        fill = area / (bw * bh)
        if 0.15 < fill < 0.92:
            hits.append((int(x), int(y), int(bw), int(bh), round(fill, 2)))
    return hits


def scan_video(path, samples=8):
    import cv2
    import numpy as np
    cap = cv2.VideoCapture(str(path))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    hit_frames = 0
    samples_out = []
    for idx in np.linspace(2, max(3, n - 3), samples).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
        ok, f = cap.read()
        if not ok:
            continue
        hh = detect(f)
        if hh:
            hit_frames += 1
            samples_out.append((int(idx), hh[:3]))
    cap.release()
    return hit_frames, samples_out


def main():
    ap = argparse.ArgumentParser(description="全画面烧字检测（白色横条矩形判据）")
    ap.add_argument("--video", help="单视频模式")
    ap.add_argument("--video-dir", help="批量模式目录")
    ap.add_argument("--template", default="{sid}*.mp4", help="批量模式文件名模板")
    ap.add_argument("--shots", nargs="*", help="批量模式镜号列表")
    ap.add_argument("--samples", type=int, default=8, help="每镜采样帧数")
    ap.add_argument("--min-hits", type=int, default=3, help="判疑似的最少命中帧")
    ap.add_argument("--json", help="报告输出路径")
    args = ap.parse_args()

    res = {}
    if args.video:
        hf, s = scan_video(args.video, args.samples)
        if hf >= args.min_hits:
            res[pathlib.Path(args.video).stem] = {"hit": hf, "samples": s}
    elif args.video_dir and args.shots:
        vd = pathlib.Path(args.video_dir)
        for sid in args.shots:
            c = sorted(vd.glob(args.template.format(sid=sid)))
            if not c:
                continue
            hf, s = scan_video(c[-1], args.samples)
            if hf >= args.min_hits:
                res[sid] = {"file": c[-1].name, "hit": hf, "samples": s}
    else:
        print("ERROR: 需要 --video 或 --video-dir+--shots")
        return 2

    if args.json:
        pathlib.Path(args.json).write_text(json.dumps(res, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
    print("疑似烧字镜:", len(res))
    for sid, v in res.items():
        first = v["samples"][0][1][:1] if v["samples"] else []
        print(f"  {sid} {v['hit']}/{args.samples}帧 首={first}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
