# -*- coding: utf-8 -*-
"""无台词段(001/009/015)韩语碎词修复：保留画面，仅把音轨替换为静音。

generate 模式下无台词段没有台词文本锚定，模型会自由生成韩语碎词
（实测 Ma的/那gamaitis/My goddess）。mute 模式触发 SaveVideo 内存 bug 不可用。
故采用后处理：视频流直接 copy，音频换成 AAC 静音，画面零改动。

流程：
1. 每段按 --latest 逻辑取最新有效 mp4
2. 无台词段 → ffmpeg 静音处理 → 目标目录/SHOT-{shot}.mp4
3. 有台词段 → 原样 copy → 目标目录/SHOT-{shot}.mp4
4. 输出清单供 concat_xfade.py 合并（--pattern SHOT-{shot}.mp4，无需 --latest）
"""
import os, sys, shutil, subprocess
from pathlib import Path

# ── 跨电脑可移植（2026-11-30）：不硬编码盘符 ─────────────────────────────
BASE = Path(os.environ.get('H3_PROJECT_BASE') or os.getcwd())
PROJECT = os.environ.get('H3_COMFY_PROJECT') or BASE.parent.name or '未说出口'
COMFY_ROOT = os.environ.get('COMFYUI_ROOT')
SRC = (Path(COMFY_ROOT) / 'output' / PROJECT / 'fl2v正式') if COMFY_ROOT else (BASE / 'out' / 'fl2v正式')
DST = BASE / 'out' / '合并源_静音修复'
FFMPEG = shutil.which('ffmpeg')
if not FFMPEG:
    try:
        import imageio_ffmpeg
        FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        FFMPEG = None
if not FFMPEG:
    print('[ERROR] 找不到 ffmpeg：请安装并加入 PATH，或 pip install imageio-ffmpeg')
    sys.exit(2)
print('[路径] SRC=%s  DST=%s  PROJECT=%s' % (SRC, DST, PROJECT))
SILENT_SHOTS = {'001', '009', '015'}  # 无台词段
SHOTS = ['001', '002', '003', '004', '005', '006', '007', '008',
         '009', '010', '011', '012', '013', '014', '015', '016']

if DST.exists():
    shutil.rmtree(DST)
DST.mkdir(parents=True, exist_ok=True)


def latest(shot):
    # 静音段固定用已验证的 generate 成功版 _00003_（_00004_ 是 mute 报错残留，不用）
    if shot in SILENT_SHOTS:
        p = SRC / f'SHOT-{shot}_00003_.mp4'
        return p if p.exists() else None
    cands = list(SRC.glob(f'SHOT-{shot}_*.mp4'))
    cands = [p for p in cands if p.stat().st_size > 100_000]
    return max(cands, key=lambda p: p.stat().st_mtime) if cands else None


for shot in SHOTS:
    src = latest(shot)
    if not src:
        print(f'!! 未找到 {shot}'); sys.exit(1)
    dst = DST / f'SHOT-{shot}.mp4'
    if shot in SILENT_SHOTS:
        cmd = [FFMPEG, '-y', '-i', str(src), '-f', 'lavfi',
               '-i', 'anullsrc=r=32000:cl=stereo',
               '-map', '0:v:0', '-map', '1:a:0',
               '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-shortest',
               str(dst)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print(f'!! 静音处理失败 {shot}:', r.stderr[-500:]); sys.exit(1)
        print(f'{shot}: 静音化 <- {src.name}')
    else:
        shutil.copy2(src, dst)
        print(f'{shot}: 原样复制 <- {src.name}')

print('\n目标目录:', DST)
print('shots:', ','.join(SHOTS))
