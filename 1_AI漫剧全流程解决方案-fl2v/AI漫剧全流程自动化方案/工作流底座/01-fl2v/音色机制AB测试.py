# -*- coding: utf-8 -*-
"""fl2v 音色参考机制 A/B 实测。

对照组（同一段台词、同一首帧、同一台词文本，只改 refAudios 挂载）：
  A: 挂 REF-VOICE-LINWAN.wav（女声参考）  ← 与正式版一致
  B: 挂 REF-VOICE-SHENYU.wav（男声参考）  ← 故意错配
  C: 完全不挂 refAudios（global + segment 全空）

若 A/B/C 三段生成音轨的基频一致 => 证明 fl2v 路径不消费参考音频波形，
音色由 prompt 文本引导自生成。
若 B 变成男声 => 说明参考音频确实被注入。

用法：python 音色机制AB测试.py --submit
"""
import os, sys, json, time, urllib.request, urllib.error
from pathlib import Path

# 跨电脑可移植（2026-11-30）：全部由环境变量推导，不硬编码盘符
BASE_DIR = Path(os.environ.get('H3_PROJECT_BASE') or os.getcwd())
PROJECT = os.environ.get('H3_COMFY_PROJECT') or BASE_DIR.parent.name or '未说出口'
COMFY_ROOT = os.environ.get('COMFYUI_ROOT')
BASE = str((Path(COMFY_ROOT) / 'output' / PROJECT / '音色AB') if COMFY_ROOT else (BASE_DIR / 'out' / '音色AB'))
SRC_JSON = str(BASE_DIR / 'out' / 'fl2v_final' / 'seg_004.json')
COMFY = os.environ.get('COMFYUI_HOST', 'http://127.0.0.1:8188').rstrip('/')

GROUPS = {
    'A_挂女声参考': {'index': 0, 'audioFile': 'REF-VOICE-LINWAN.wav',
                 'fileName': 'REF-VOICE-LINWAN.wav', 'type': 'input',
                 'subfolder': '未说出口/voices'},
    'B_挂男声参考': {'index': 0, 'audioFile': 'REF-VOICE-SHENYU.wav',
                 'fileName': 'REF-VOICE-SHENYU.wav', 'type': 'input',
                 'subfolder': '未说出口/voices'},
    'C_不挂参考': None,
}


def post(path, data):
    req = urllib.request.Request(COMFY + path,
                                 data=json.dumps(data).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(req, timeout=60).read().decode('utf-8'))


def get(path):
    return json.loads(urllib.request.urlopen(COMFY + path, timeout=30).read().decode('utf-8'))


def build(name, ref):
    api = json.load(open(SRC_JSON, encoding='utf-8'))
    k = next(k for k, v in api.items() if v.get('class_type') == 'MiniMaxH3Director')
    tl = json.loads(api[k]['inputs']['timeline_data'])
    if ref is None:
        tl['global'].pop('refAudios', None)
        for s in tl.get('segments', []):
            s.pop('refAudios', None)
    else:
        tl['global']['refAudios'] = [ref]
        for s in tl.get('segments', []):
            s['refAudios'] = [ref]
    api[k]['inputs']['timeline_data'] = json.dumps(tl, ensure_ascii=False)
    # 输出前缀独立，避免与正式版混淆
    sk = next(kk for kk, vv in api.items() if vv.get('class_type') == 'SaveVideo')
    api[sk]['inputs']['filename_prefix'] = BASE + '/' + name
    # 换 seed 固定，排除随机性对基频的影响
    api[k]['inputs']['seed'] = 777777
    return api


def main():
    do_submit = '--submit' in sys.argv
    for name, ref in GROUPS.items():
        api = build(name, ref)
        p = os.path.join(str(BASE_DIR / 'out'), 'ab_%s.json' % name)
        json.dump(api, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('构造:', name, '->', p, flush=True)
        if not do_submit:
            continue
        r = post('/prompt', {'prompt': api})
        pid = r.get('prompt_id')
        print('  提交返回 prompt_id=%s' % pid, flush=True)
        t0 = time.time()
        while True:
            time.sleep(15)
            h = get('/history/%s' % pid)
            if pid in h:
                st = h[pid].get('status', {})
                print('  完成 status_str=%s 用时%.0fs' % (st.get('status_str'), time.time() - t0), flush=True)
                break
            if time.time() - t0 > 900:
                print('  超时', flush=True)
                break
    print('全部完成')


if __name__ == '__main__':
    main()
