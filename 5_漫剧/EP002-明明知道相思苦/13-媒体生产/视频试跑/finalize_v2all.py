#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V2 全批成片：35 镜（S101-S135，V2ALL 前缀）按分镜顺序 concat，产出纯原生成片。

不重算字幕、不慢放、不 hold —— 这是「全批 V2 生成」的原始成片，
用于与 v1（旧 prompt+硬切）/ 慢剪v1（v1 素材+剪辑层呼吸）做 A/B 对比。
V2 prompt 自带节拍词+C12-b，理论上普通话对白、画面少烧字。

输出：EP002-成片-V2全批-原生版.mp4（独立命名，不覆盖任何已有成片）
"""
import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
FF = "D:/ComfyUI-aki-v3.2/ffmpeg-bin/ffmpeg.exe"
VO = Path("D:/ComfyUI-aki-v3.2/ComfyUI/output/相思苦/视频试跑")
PROJ = BASE.parent.parent
PROGRESS = BASE / "V2全批进度.json"
OUT_VIDEO = BASE / "EP002-成片-V2全批-原生版.mp4"
CONCAT = BASE / "_concat_v2all.txt"


def main():
    prog = json.loads(PROGRESS.read_text(encoding="utf-8"))
    shots = prog["shots"]
    sids = [f"S{i:03d}" for i in range(101, 136)]
    missing = [s for s in sids if shots.get(s, {}).get("status") != "done"
               or not shots.get(s, {}).get("output_exists")]
    if missing:
        print(f"[BLOCK] {len(missing)} 镜未完成/无产物：{missing}")
        sys.exit(2)

    paths = []
    for sid in sids:
        c = sorted(VO.glob(f"{sid}-EP002-V2ALL-*.mp4"), key=lambda p: p.stat().st_mtime)
        if not c:
            print(f"[BLOCK] 缺产物 {sid}")
            sys.exit(2)
        paths.append(c[-1])
    print(f"[清单] {len(paths)} 镜 V2ALL → concat")

    CONCAT.write_text("\n".join(f"file '{p.as_posix()}'" for p in paths) + "\n", encoding="utf-8")
    subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", str(CONCAT), "-c", "copy", str(OUT_VIDEO)], check=True)
    print(f"[成片] {OUT_VIDEO.name}")

    # 规格自检（cv2 用 ComfyUI python）
    import cv2
    c = cv2.VideoCapture(str(OUT_VIDEO))
    n = int(c.get(cv2.CAP_PROP_FRAME_COUNT)); fps = c.get(cv2.CAP_PROP_FPS)
    w = int(c.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(c.get(cv2.CAP_PROP_FRAME_HEIGHT))
    c.release()
    print(f"[规格] {w}x{h} {fps:.2f}fps {n}帧 {n/fps:.1f}s")
    print(f"[对比] v1原版 176.8s/2.53s镜均 | 慢剪v1 218.4s/3.12s镜均 | V2全批 {n/fps:.1f}s/{n/fps/35:.2f}s镜均")


if __name__ == "__main__":
    main()
