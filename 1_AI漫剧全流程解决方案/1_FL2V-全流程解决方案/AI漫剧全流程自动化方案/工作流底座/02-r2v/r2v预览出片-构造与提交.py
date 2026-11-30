# -*- coding: utf-8 -*-
"""用「H3-通用01-快出预览-r2v-4step」构造 EP001 预览 doc 并提交。

r2v 用参考图锁主体语义：refs = [首帧静帧, 男主身份板, 女主身份板, 场景板]。
（首帧像素锁用 fl2v；r2v 锁的是主体身份语义，两者对比出预览。）
"""
import sys, json, os, time
from pathlib import Path

# ── 跨电脑可移植（2026-11-30）：禁止硬编码盘符 ─────────────────────────────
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
    for parent in here.parents:                      # 优先 r2v 方案根
        for cand in _scheme_roots(parent, 'R2V'):
            if (cand / 'render_submit.py').is_file():
                return str(cand)
    for parent in here.parents:                      # 再就近找含 render_submit.py 的上级
        if (parent / 'render_submit.py').is_file():
            return str(parent)
    raise RuntimeError('找不到 render_submit.py：请设 H3_PIPELINE_ROOT=<方案根>')

sys.path.insert(0, _find_pipeline_root())
import render_submit as rs

# 项目基目录：H3_PROJECT_BASE 覆盖；未设用当前工作目录
BASE = os.environ.get('H3_PROJECT_BASE') or os.getcwd()
if not os.environ.get('H3_PROJECT_BASE'):
    print('[提示] 未设 H3_PROJECT_BASE，使用当前工作目录作为项目基目录：' + BASE)
# 底座模板与本脚本同目录
TEMPLATE = str(Path(__file__).resolve().parent / 'H3-通用01-快出预览-r2v-4step-960x544.json')
OUT = os.path.join(BASE, 'out', 'r2v_preview')
os.makedirs(OUT, exist_ok=True)

TASK = 'r2v — 参考主体生视频(Reference to Video)'
LORA = 'minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors'
FRAMES = '未说出口/frames'

SHOTS = {
    '001': ('SHOT-EP001-001.png', 2, 'The man in the navy suit pushes the cafe door open holding an umbrella and walks toward the woman seated by the rainy window. Slow cinematic motion, warm cafe light, shallow depth of field.'),
    '002': ('SHOT-EP001-002.png', 2, 'The two people sit facing each other across the wooden table, the man leaning slightly forward, the woman lifting her gaze. Subtle restrained movement, warm cafe light.'),
    '003': ('SHOT-EP001-003.png', 1, 'The woman lowers her head and stirs the coffee with a small spoon, two sugar cubes on the table. Quiet melancholy mood.'),
    '004': ('SHOT-EP001-004.png', 1, 'The man looks down at the two sugar cubes on the table, his old silver wristwatch catching the light. Minimal motion.'),
    '005': ('SHOT-EP001-005.png', 2, 'Over-the-shoulder shot: the blurred back of a man in a navy blue suit sits in the left foreground, never turning around; across the table the woman in a cream knit vest looks up slowly with restrained unspoken emotion, lips slightly parted, then lowers her gaze. Table edge and windowsill horizontal, table flush against the window.', 'EXACTLY TWO people in frame — one woman in focus, one man seen only from the blurred back of his head and shoulder with no visible face.'),
    '006': ('SHOT-EP001-006.png', 2, 'The man picks up a sugar cube and places it into the woman cup; the woman watches his hand. Slow deliberate motion.'),
    '006B': ('SHOT-EP001-006B.png', 0, 'A hand in a cream knit sleeve drops a dry white sugar cube into a coffee cup; another hand in a white shirt cuff with an old silver watch rests on the cup handle. Only two hands, no faces, no background people, empty cafe background.'),
    '007': ('SHOT-EP001-007.png', 1, 'The man sits back slightly, glancing toward the window, a quiet restrained gesture.'),
    '008': ('SHOT-EP001-008.png', 2, 'Over-the-shoulder shot: the blurred back of a man in a navy blue suit occupies the left foreground, never turning around; across the table the woman in a cream knit vest glances toward the door then back down with a faint unresolved expression, hands on her coffee cup. Table edge and windowsill horizontal, table flush against the window.', 'EXACTLY TWO people in frame — one woman in focus, one man seen only from the blurred back of his head and shoulder with no visible face.'),
    '009': ('SHOT-EP001-009.png', 2, 'The two people sit facing each other across the table; the woman smiles faintly and looks away.'),
    '010': ('SHOT-EP001-010.png', 0, 'Close-up of the wooden table beside the window, near edge and windowsill horizontal: a man hand wearing an old silver wristwatch rests around the coffee cup, beside it a small folded paper boat and a blue-and-white candy wrapper lie on the tabletop; fingers shift slightly, coffee surface ripples gently.', 'ONE man hand with a silver wristwatch visible, no face, no additional people; the paper boat and candy wrapper stay on the tabletop, not inside the cup.'),
}
ALIAS = {'002-B': '002', '003-B': '003', '006-B': '006', '006B-B': '006B', '009-B': '009'}
FC = {'001': 102, '002': 102, '002-B': 68, '003': 102, '003-B': 51, '004': 102,
      '005': 119, '006': 102, '006-B': 102, '006B': 85, '006B-B': 68, '007': 102,
      '008': 102, '009': 102, '009-B': 102, '010': 119}


def build(sid, fc):
    src = ALIAS.get(sid, sid)
    shot = SHOTS[src]
    frame, n, action = shot[0], shot[1], shot[2]
    custom_count = shot[3] if len(shot) > 3 else None
    doc = json.load(open(TEMPLATE, encoding='utf-8'))
    api = rs.gui_to_api(doc)

    # 补 gui_to_api 漏映射的 LoRA widget + 确保 LoRA 进主链
    for v in api.values():
        if v['class_type'] == 'LoraLoaderModelOnly':
            v['inputs']['lora_name'] = LORA
            v['inputs']['strength_model'] = 1.0
            v['inputs'].pop('strength', None)
        if v['class_type'] == 'PathchSageAttentionKJ':
            v['inputs']['model'] = ['17', 0]

    dk = next(k for k, v in api.items() if v['class_type'] == 'MiniMaxH3Director')
    ti = api[dk]['inputs']
    tl = json.loads(ti['timeline_data']) if isinstance(ti['timeline_data'], str) else ti['timeline_data']

    count = custom_count or ('No people, no faces in frame.' if n == 0 else
             ('EXACTLY ONE person in frame.' if n == 1 else 'EXACTLY TWO people in frame.'))
    # 场景一致性：首帧已锁构图/场景/光向，明确要求沿用，防止 r2v 漂移
    no_extra = ('No third person, no duplicate person.' if n == 0 else
                'Never add a third person, no duplicate person.')
    prompt = ('<Picture 1> is the frozen keyframe of this shot — preserve its exact composition, framing, blocking, '
              'the window-side table, and the cool grey window light / warm pendant light. '
              '<Picture 2> is SHENYU identity board (black center-parted shoulder-length hair, silver ear line, navy suit, brown tie). '
              '<Picture 3> is LINWAN identity board (high ponytail, dark brown air bangs, cream knit vest, white shirt, brown tie). '
              'Keep both characters\' faces, hairstyles and costumes identical to the identity boards. '
              + count + ' ' + action + ' ' + no_extra +
              ' Real person, cinematic cafe, no text, no watermark. Audio: none')

    def ref(idx, fname, sub):
        return {'index': idx, 'imageFile': fname, 'fileName': fname, 'type': 'input', 'subfolder': sub}

    refs = [
        ref(1, frame, FRAMES),
        ref(2, 'IMG-SHENYU-SHEET.png', '未说出口/chars'),
        ref(3, 'IMG-LINWAN-SHEET.png', '未说出口/chars'),
    ]
    seg = tl['segments'][0]
    seg.update({
        'id': 'seg_' + sid.replace('-', '_'), 'start': 0, 'length': fc, 'frameCount': fc,
        'durationSec': round(fc / 24.0, 3), 'taskType': TASK, 'prompt': prompt, 'refs': refs,
    })
    tl['segments'] = [seg]
    tl['totalFrames'] = fc
    tl['durationSec'] = round(fc / 24.0, 3)
    tl['global'].update({'taskType': TASK, 'prompt': prompt, 'refs': refs})
    tl['output']['continuityEnabled'] = True
    ti['timeline_data'] = json.dumps(tl, ensure_ascii=False)
    ti['task_type'] = TASK
    ti['global_prompt'] = prompt
    ti['total_frames'] = fc

    sk = next(k for k, v in api.items() if v['class_type'] == 'SaveVideo')
    api[sk]['inputs']['filename_prefix'] = '未说出口/r2v预览/SHOT-EP001-' + sid

    path = os.path.join(OUT, 'SHOT-EP001-%s-r2v.json' % sid)
    json.dump(api, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return api, path


def submit(api, sid):
    r = rs.post('/prompt', {'prompt': api, 'client_id': 'r2v-preview-' + sid})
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
                    print('执行错误:', json.dumps(m[1], ensure_ascii=False)[:600])
            json.dump({'prompt_id': pid, 'status': st, 'outputs': v.get('outputs', {})},
                      open(os.path.join(OUT, 'SHOT-EP001-%s-r2v_result.json' % sid), 'w', encoding='utf-8'),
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
    ids = list(SHOTS.keys()) if arg == 'all' else [arg]
    for sid in ids:
        api, path = build(sid, FC.get(sid, 102))
        print('构造:', path, 'frames', FC.get(sid, 102))
        if do_submit:
            submit(api, sid)
