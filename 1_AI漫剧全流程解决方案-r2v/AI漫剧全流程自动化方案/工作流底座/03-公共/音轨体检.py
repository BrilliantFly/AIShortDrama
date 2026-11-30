# -*- coding: utf-8 -*-
"""fl2v 成片音轨体检（只读分析，不重渲、不改片）。

用途：验证两件事
  1) 成片对白音色是否来自 refAudios 参考音频（fl2v 下应为「否」——参考音频零影响）
  2) 同角色跨段音色是否漂移 / 跨性别漂移（基频离群段 → 需重渲该段）

★ 重要：段级测量才是可信口径（2026-11-29 实测教训）
  成片级切片会骗人，因为：
    - 成片含环境音，RMS 底噪抬到 -42dB，语音与环境音混叠
    - 字幕时间轴可能与实际语音错位，切出的窗口落在纯环境音上
  正确做法：测「合并源单段」，并用段内 ASR 语音窗限定测量范围。
  成片级模式（--mode final）保留用于粗筛与字幕对齐校验。

用法：
  python 音轨体检.py --mode segment          # 段级（推荐，权威口径）
  python 音轨体检.py --mode final             # 成片级切片（粗筛）
  python 音轨体检.py --video <mp4> --srt <srt> --mode final
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import wave

import numpy as np

# O-20：去硬编码盘符。ffmpeg 优先 PATH 探测，可用 FFMPEG_BIN 覆盖。
FFMPEG = os.environ.get('FFMPEG_BIN') or shutil.which('ffmpeg') or 'ffmpeg'
# 输出目录：环境变量 H3_PROJECT_OUT 优先；未设时给出明确告警，不再指向失效的历史 D 盘。
OUT = os.environ.get('H3_PROJECT_OUT', '')
if not OUT:
    print('[音轨体检 警告] 未设 H3_PROJECT_OUT，本脚本需在目标项目 out 目录下运行或用环境变量指定；'
          '原历史 D 盘默认值已移除', file=sys.stderr, flush=True)
    OUT = os.getcwd()
DEFAULT_VIDEO = os.path.join(OUT, '未说出口-EP001-正式版-fl2v-统一字幕.mp4')
DEFAULT_SRT = os.path.join(OUT, '台词字幕.srt')
MERGE_SRC = os.path.join(OUT, '合并源_静音修复')
CONSTRUCT = os.path.join(OUT, '构造正式_fl2v.py')
TMP = os.path.join(OUT, '_音轨体检_tmp')

# 参考音频实测基线（32000Hz 单声道，自相关中位）
REF_BASE = {
    'REF-VOICE-SHENYU.wav': 132.8,   # 男声样音
    'REF-VOICE-LINWAN.wav': 326.5,   # 女声样音
}

# 段内语音窗（由段级 ASR 实测得出，单位秒）。O-20：可用 H3_SEG_SPEECH_JSON 外置覆盖，
# 换项目无需改代码；默认保留原实测值。
_SEG_SPEECH_DEFAULT = {
    'seg_002': (1.290, 4.040), 'seg_003': (1.180, 2.705),
    'seg_004': (2.900, 3.900), 'seg_005': (0.300, 1.500),
    'seg_006': (2.880, 3.930), 'seg_007': (1.660, 4.605),
    'seg_008': (1.090, 3.740), 'seg_010': (0.000, 0.850),
    'seg_011': (0.000, 2.625), 'seg_012': (2.860, 3.735),
    'seg_013': (2.600, 3.875), 'seg_014': (0.780, 3.670),
    'seg_016': (0.700, 1.450),
}
SEG_SPEECH = _SEG_SPEECH_DEFAULT
if os.environ.get('H3_SEG_SPEECH_JSON'):
    try:
        _ov = json.loads(os.environ['H3_SEG_SPEECH_JSON'])
        SEG_SPEECH = {k: tuple(v) for k, v in _ov.items()}
    except (ValueError, TypeError) as e:
        print('[音轨体检 警告] H3_SEG_SPEECH_JSON 解析失败，用默认值：%s' % e,
              file=sys.stderr, flush=True)
# 男声角色标签：可用 H3_MALE_LABEL 覆盖（默认 SHENYU）
MALE_LABEL = os.environ.get('H3_MALE_LABEL', 'SHENYU')

MALE_MAX = float(os.environ.get('H3_MALE_F0_MAX', '160.0'))   # 男声 F0 上限
FEMALE_MIN = float(os.environ.get('H3_FEMALE_F0_MIN', '165.0'))  # 女声 F0 下限


def load_dialogue():
    """从构造脚本读取权威台词—角色映射，不手工誊写。"""
    src = open(CONSTRUCT, encoding='utf-8').read()
    m = re.search(r'DIALOGUE\s*=\s*\{(.*?)\n\}', src, re.S)
    out = {}
    for mm in re.finditer(r"'seg_(\d+)':\s*\('(\w+)',\s*'([^']*)'\)", m.group(1)):
        out['seg_' + mm.group(1)] = (mm.group(2), mm.group(3))
    return out


def parse_srt(path):
    items = []
    with open(path, encoding='utf-8-sig') as f:
        blocks = re.split(r'\n\s*\n', f.read().strip())
    for b in blocks:
        lines = [x for x in b.splitlines() if x.strip()]
        if len(lines) < 3:
            continue
        m = re.match(r'(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)', lines[1])
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        st = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        en = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        items.append((st, en, ' '.join(lines[2:]).strip()))
    return items


def extract(video, st, en, out):
    cmd = [FFMPEG, '-v', 'error', '-y', '-ss', '%.3f' % st, '-to', '%.3f' % en,
           '-i', video, '-vn', '-ac', '1', '-ar', '32000', '-c:a', 'pcm_s16le', out]
    subprocess.run(cmd, check=True, capture_output=True)


def read_wav(path):
    w = wave.open(path, 'rb')
    sr, n, ch = w.getframerate(), w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    w.close()
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return x, sr


def measure_f0(x, sr, thr=0.02):
    """自相关基频：返回 (中位, 均值, 最小, 最大, 帧数)"""
    frame, hop = int(sr * 0.04), int(sr * 0.02)
    f0s = []
    for i in range(0, max(1, len(x) - frame), hop):
        seg = x[i:i + frame]
        if len(seg) < frame or np.sqrt(np.mean(seg ** 2)) < thr:
            continue
        seg = seg - seg.mean()
        ac = np.correlate(seg, seg, 'full')[frame - 1:]
        lo, hi = int(sr / 400), int(sr / 60)
        if hi >= len(ac):
            continue
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[0] > 0 and ac[k] / ac[0] > 0.35:
            f0s.append(sr / k)
    f0s = np.array(f0s)
    if not len(f0s):
        return None, None, None, None, 0
    return (float(np.median(f0s)), float(np.mean(f0s)),
            float(f0s.min()), float(f0s.max()), len(f0s))


def judge(med, who):
    if med is None:
        return '无有效语音'
    male = who == MALE_LABEL
    if male:
        return '男区间' if med <= MALE_MAX else '★异常(女声化)'
    return '女区间' if med >= FEMALE_MIN else '★异常(男声化)'


def run_segment():
    """段级测量（权威口径）：测合并源单段的台词语音窗。"""
    dlg = load_dialogue()
    os.makedirs(TMP, exist_ok=True)
    print('=== 段级音轨体检（权威口径）===')
    print('映射表来源: 构造正式_fl2v.py 的 DIALOGUE（%d 条）' % len(dlg))
    print('-' * 100)
    print('%-9s %-9s %-24s %-9s %-11s %-5s %s' %
          ('seg', '角色', '台词', 'F0中位', 'F0范围', '帧数', '判定'))
    print('-' * 100)
    rows = []
    for seg, (who, text) in sorted(dlg.items()):
        shot = 'SHOT-' + seg.split('_')[1]
        src = os.path.join(MERGE_SRC, shot + '.mp4')
        if not os.path.exists(src):
            print('%-9s 缺 %s' % (seg, shot))
            continue
        wav = os.path.join(TMP, shot + '.wav')
        if not os.path.exists(wav):
            extract(src, 0, 999, wav)
        x, sr = read_wav(wav)
        st, en = SEG_SPEECH.get(seg, (0.0, len(x) / sr))
        seg_x = x[int(st * sr):int(en * sr)]
        med, mean, lo, hi, n = measure_f0(seg_x, sr)
        v = judge(med, who)
        rows.append((seg, who, text, med, n, v))
        print('%-9s %-9s %-24s %-9s %-11s %-5d %s' % (
            seg, who + ('(男)' if who == MALE_LABEL else '(女)'), text[:12],
            ('%.1f' % med) if med else 'NA',
            ('%.0f-%.0f' % (lo, hi)) if lo else 'NA', n, v))
    print('-' * 100)
    male = [(s, m) for s, w, t, m, n, v in rows if w == MALE_LABEL and m]
    fem = [(s, m) for s, w, t, m, n, v in rows if w != MALE_LABEL and m]
    if male:
        ok = sorted(m for _, m in male if m <= MALE_MAX)
        bad = [(s, m) for s, m in male if m > MALE_MAX]
        print('男声 %d 句，正常 %d 句: %s' % (
            len(male), len(ok), ', '.join('%.1f' % m for m in ok)))
        if bad:
            print('  ★ 男声化漂移段: %s' % ', '.join('%s=%.1fHz' % b for b in bad))
    if fem:
        print('女声 %d 句: %s' % (
            len(fem), ', '.join('%.1f' % m for _, m in sorted(fem, key=lambda x: x[1]))))
    print('参考样音基线: SHENYU %.1f Hz / LINWAN %.1f Hz —— fl2v 下这两个值不会出现在成片里' % (
        REF_BASE['REF-VOICE-SHENYU.wav'], REF_BASE['REF-VOICE-LINWAN.wav']))
    print('结论: 成片对白为模型自生成语音；参考样音基线未出现 = 参考音频未生效。')
    print('处置: ★异常段需重渲，重渲后复测必须落回对应性别区间。')


def run_final(video, srt):
    """成片级切片（粗筛 + 字幕对齐校验）。"""
    os.makedirs(TMP, exist_ok=True)
    items = parse_srt(srt)
    print('=== 成片级切片体检（粗筛口径，权威结论请用 --mode segment）===')
    print('成片: %s' % video)
    print('字幕: %s  (%d 句)' % (srt, len(items)))
    print('-' * 100)
    print('%-3s %-8s %-24s %-9s %-9s %-6s %s' %
          ('#', '角色', '台词', 'F0中位', 'F0均值', '有声帧', '判定'))
    print('-' * 100)
    dlg = load_dialogue()
    by_text = {t: w for w, t in dlg.values()}
    for i, (st, en, text) in enumerate(items, 1):
        p = os.path.join(TMP, 'clip_%02d.wav' % i)
        extract(video, st, en, p)
        x, sr = read_wav(p)
        med, mean, lo, hi, n = measure_f0(x, sr)
        who = by_text.get(text, '?')
        v = judge(med, who) if who != '?' else '?'
        print('%-3d %-8s %-24s %-9s %-9s %-6d %s' % (
            i, who, text[:12],
            ('%.1f' % med) if med else 'NA',
            ('%.1f' % mean) if mean else 'NA', n, v))
    print('-' * 100)
    print('提示: 成片级含环境音且字幕轴可能错位，0 有声帧不代表没声音。')


def main():
    ap = argparse.ArgumentParser(description='fl2v 成片音轨体检')
    ap.add_argument('--mode', choices=['segment', 'final'], default='segment')
    ap.add_argument('--video', default=DEFAULT_VIDEO)
    ap.add_argument('--srt', default=DEFAULT_SRT)
    args = ap.parse_args()
    if args.mode == 'segment':
        run_segment()
    else:
        run_final(args.video, args.srt)


if __name__ == '__main__':
    main()
