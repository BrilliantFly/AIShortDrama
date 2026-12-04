# -*- coding: utf-8 -*-
"""用「H3-通用00-快出预览-fl2v-PikaTurbo-4step-960x544」构造 EP001 预览 doc 并提交。

2026-12-03：预览档切到 PikaTurbo 4step（v39 全片实测通过）。12step 卡保留为正式出片档。

用法:
  python fl2v预览出片-构造与提交.py 001          # 单镜测试
  python fl2v预览出片-构造与提交.py all --submit # 全片提交
"""
import sys, json, os, time, csv
from pathlib import Path

# ── 跨电脑可移植（2026-11-30）：禁止硬编码盘符，见 路径约定.md ──────────────
# 方案根（含 render_submit.py）：优先环境变量 H3_PIPELINE_ROOT；否则从脚本位置
# 向上逐级探测含 render_submit.py 的目录（cover 权威库与主干底座两处位置）。
def _scheme_roots(parent, prefer):
    """产出 parent 下的方案根候选目录（跨电脑可移植，不写死盘符）。

    2026-11-30 目录重组后的结构：
      1_AI漫剧全流程解决方案/1_FL2V-全流程解决方案/AI漫剧全流程自动化方案
      1_AI漫剧全流程解决方案/2_R2V-全流程解决方案/AI漫剧全流程自动化方案
    旧结构 1_AI漫剧全流程解决方案-{fl2v,r2v}/AI漫剧全流程自动化方案 仍兼容。
    prefer 决定同层多方案根时的优先级：fl2v 脚本优先 *FL2V*，r2v 优先 *R2V*。
    """
    base = parent / '1_AI漫剧全流程解决方案'
    if base.is_dir():
        cands = [c for c in base.glob('*/AI漫剧全流程自动化方案') if c.is_dir()]
        up = prefer.upper()
        hit = [c for c in cands if up in c.parent.name.upper()]
        miss = [c for c in cands if up not in c.parent.name.upper()]
        for c in hit + miss:
            yield c
    for sub in ('1_AI漫剧全流程解决方案-fl2v/AI漫剧全流程自动化方案',
                '1_AI漫剧全流程解决方案-r2v/AI漫剧全流程自动化方案'):
        yield parent / sub


def _find_pipeline_root():
    env = os.environ.get('H3_PIPELINE_ROOT')
    if env and (Path(env) / 'render_submit.py').is_file():
        return str(Path(env))
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / 'render_submit.py').is_file():
            return str(parent)
    for parent in here.parents:
        for cand in _scheme_roots(parent, 'FL2V'):
            if (cand / 'render_submit.py').is_file():
                return str(cand)
    raise RuntimeError('找不到 render_submit.py：请设 H3_PIPELINE_ROOT=<方案根>（含 render_submit.py 的目录）')

sys.path.insert(0, _find_pipeline_root())
import render_submit as rs

# 项目基目录：环境变量 H3_PROJECT_BASE 覆盖；未设则用当前工作目录并提示
BASE = os.environ.get('H3_PROJECT_BASE') or os.getcwd()
if not os.environ.get('H3_PROJECT_BASE'):
    print('[提示] 未设 H3_PROJECT_BASE，使用当前工作目录作为项目基目录：' + BASE)
# 底座模板与本脚本同目录，用 __file__ 推导（权威库/底座副本各自读自己的同目录模板）
TEMPLATE = str(Path(__file__).resolve().parent / 'H3-通用00-快出预览-fl2v-PikaTurbo-4step-960x544.json')
OUT = os.path.join(BASE, 'out', 'fl2v_preview')
os.makedirs(OUT, exist_ok=True)

TASK = 'fl2v — 首尾帧生视频(First-Last Frame)'
FRAMES = '未说出口/frames'

# 每镜：首帧文件名 / 首帧真实人数 / fl2v 动作提示（身份由首帧锁定，prompt 只写动作）
SHOTS = {
    '001': ('SHOT-EP001-001.png', 2, 'A woman in a cream knit vest sits by the rain-streaked window; a man in a navy suit pushes the cafe door open holding an umbrella, then walks toward her and takes the opposite seat. Slow natural motion, fixed camera, light rain outside.'),
    '002': ('SHOT-EP001-002.png', 2, 'The two people sit facing each other across the wooden table, the man leaning slightly forward, the woman lifting her gaze. Subtle restrained movement, fixed camera.'),
    '003': ('SHOT-EP001-003.png', 1, 'The woman lowers her head and stirs the coffee with a small spoon, two sugar cubes resting on the table. Quiet melancholy motion, fixed camera.'),
    '004': ('SHOT-EP001-004.png', 1, 'The man looks down at the two sugar cubes on the table, his old silver wristwatch catching the light, fingers resting on the table. Minimal motion, fixed camera.'),
    '005': ('SHOT-EP001-005.png', 2, 'Over-the-shoulder shot: in soft focus the blurred back of a man in a navy blue suit sits in the left foreground, never turning around; across the table the woman in a cream knit vest looks up slowly from her coffee with restrained unspoken emotion, lips slightly parted as if about to speak, then lowers her gaze back to the cup. Subtle head movement, fixed camera, table edge and windowsill horizontal.', 'EXACTLY TWO people in frame — one woman in focus, one man seen only from the blurred back of his head and shoulder with no visible face.'),
    '006': ('SHOT-EP001-006.png', 2, 'The man picks up a sugar cube and places it into the woman cup; the woman watches his hand. Slow deliberate hand motion, fixed camera.'),
    '006B': ('SHOT-EP001-006B.png', 0, 'A hand in a cream knit sleeve drops a dry white sugar cube into a coffee cup; another hand in a white shirt cuff with an old silver watch rests on the cup handle. Only two hands, no faces, no third hand. Fixed camera.'),
    '007': ('SHOT-EP001-007.png', 1, 'The man sits back slightly, glancing toward the window, a quiet restrained gesture. Minimal motion, fixed camera.'),
    '008': ('SHOT-EP001-008.png', 2, 'Over-the-shoulder shot: the blurred back of a man in a navy blue suit occupies the left foreground, never turning around; across the table the woman in a cream knit vest glances toward the door then back down with a faint unresolved expression, hands resting on her coffee cup. Minimal motion, fixed camera.', 'EXACTLY TWO people in frame — one woman in focus, one man seen only from the blurred back of his head and shoulder with no visible face.'),
    '009': ('SHOT-EP001-009.png', 2, 'The two people sit facing each other across the table; the woman smiles faintly and looks away, the man rests his hand on the table. Restrained motion, fixed camera.'),
    '010': ('SHOT-EP001-010.png', 0, 'Close-up of the wooden table beside the window, near edge and windowsill horizontal: a man hand wearing an old silver wristwatch rests around the coffee cup, beside it a small folded paper boat and a blue-and-white candy wrapper lie on the tabletop; the fingers shift slightly and the coffee surface ripples gently. Fixed camera.', 'ONE man hand with a silver wristwatch visible, no face, no additional people; the paper boat and candy wrapper stay on the tabletop, not inside the cup.'),
}

# 拆段 B 帧继承对应正式镜
ALIAS = {'002-B': '002', '003-B': '003', '006-B': '006', '006B-B': '006B', '009-B': '009'}

# 显式帧数（预览段长，来自 shotlist；手部镜 006B 用 85 帧）
FC = {'001': 102, '002': 102, '002-B': 68, '003': 102, '003-B': 51, '004': 102,
      '005': 119, '006': 102, '006-B': 102, '006B': 85, '006B-B': 68, '007': 102,
      '008': 102, '009': 102, '009-B': 102, '010': 119}


def frame_counts():
    return dict(FC)


def build(sid, fc):
    src = ALIAS.get(sid, sid)
    shot = SHOTS[src]
    frame, n, action = shot[0], shot[1], shot[2]
    custom_count = shot[3] if len(shot) > 3 else None
    doc = json.load(open(TEMPLATE, encoding='utf-8'))
    api = rs.gui_to_api(doc)

    # 无 LoRA 版：UNET(1) -> PatchKJ(14) -> PatchMem(15) -> Director(12)，无需改链

    dk = next(k for k, v in api.items() if v['class_type'] == 'MiniMaxH3Director')
    ti = api[dk]['inputs']
    tl = json.loads(ti['timeline_data']) if isinstance(ti['timeline_data'], str) else ti['timeline_data']

    head = ('The provided first frame is the exact pixel starting point — preserve every face, '
            'hairstyle, costume, position, lighting and camera framing from it. ')
    count = custom_count or ('No people, no faces in frame.' if n == 0 else
             ('EXACTLY ONE person in frame.' if n == 1 else 'EXACTLY TWO people in frame.'))
    tail = (' Fixed camera, no cut, no re-render of identity, no duplicate person, '
            'no third person, no gender change, no extra hands. Soft cafe ambience with light rain. '
            'No text, no watermark, no collage. Audio: none')
    prompt = head + count + ' ' + action + tail

    rel = FRAMES + '/' + frame
    imgref = {'index': 0, 'imageFile': rel, 'fileName': frame, 'type': 'input', 'subfolder': FRAMES}
    seg = tl['segments'][0]
    seg.update({
        'id': 'seg_' + sid.replace('-', '_'), 'start': 0, 'length': fc, 'frameCount': fc,
        'durationSec': round(fc / 24.0, 3), 'taskType': TASK, 'prompt': prompt,
        'refs': [imgref], 'genImage': dict(imgref),
    })
    tl['segments'] = [seg]
    tl['totalFrames'] = fc
    tl['durationSec'] = round(fc / 24.0, 3)
    tl['global'].update({'taskType': TASK, 'prompt': prompt, 'refs': [imgref], 'genImage': dict(imgref)})
    tl['output']['continuityEnabled'] = True   # False 曾触发 pack_latents access violation
    ti['timeline_data'] = json.dumps(tl, ensure_ascii=False)
    ti['task_type'] = TASK
    ti['global_prompt'] = prompt
    ti['total_frames'] = fc

    sk = next(k for k, v in api.items() if v['class_type'] == 'SaveVideo')
    api[sk]['inputs']['filename_prefix'] = '未说出口/fl2v预览/SHOT-EP001-' + sid

    path = os.path.join(OUT, 'SHOT-EP001-%s-fl2v.json' % sid)
    json.dump(api, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return api, path


def submit(api, sid):
    r = rs.post('/prompt', {'prompt': api, 'client_id': 'fl2v-preview-' + sid})
    pid = r.get('prompt_id')
    print('提交返回:', json.dumps(r, ensure_ascii=False)[:300])
    if not pid:
        return None
    for k in range(40):
        h = rs.get('/history/' + pid)
        if h:
            v = list(h.values())[0]
            st = v.get('status', {})
            print('完成 status_str=%s completed=%s' % (st.get('status_str'), st.get('completed')))
            for m in st.get('messages', []):
                if isinstance(m, list) and m and m[0] == 'execution_error':
                    print('执行错误:', json.dumps(m[1], ensure_ascii=False)[:800])
            json.dump({'prompt_id': pid, 'status': st, 'outputs': v.get('outputs', {})},
                      open(os.path.join(OUT, 'SHOT-EP001-%s-fl2v_result.json' % sid), 'w', encoding='utf-8'),
                      ensure_ascii=False, indent=1)
            return v.get('outputs', {})
        q = rs.get('/queue')
        print('[%02d] running=%d pending=%d' % (k, len(q.get('queue_running', [])), len(q.get('queue_pending', []))), flush=True)
        time.sleep(30)
    return None


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    arg = args[0] if args else '001'
    do_submit = '--submit' in sys.argv
    counts = frame_counts()
    ids = list(SHOTS.keys()) if arg == 'all' else [arg]
    for sid in ids:
        fc = counts.get(sid, 102)
        api, path = build(sid, fc)
        print('构造:', path, 'frames', fc)
        if do_submit:
            submit(api, sid)
