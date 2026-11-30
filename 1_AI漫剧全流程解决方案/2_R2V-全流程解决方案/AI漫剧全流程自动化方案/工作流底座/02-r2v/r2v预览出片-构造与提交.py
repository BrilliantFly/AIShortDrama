# -*- coding: utf-8 -*-
"""用「H3-通用01-快出预览-r2v-4step」构造 EP001 预览 doc 并提交。

【2026-11-30 官方 Ref2VA 对齐重写】本脚本曾是全仓库唯一残留旧 r2v 语义的
出片脚本（<Picture 1> 像素首帧 + <Picture 2/3> 身份板、单段自由 prompt、
1 基 refs、硬编码 D 盘）。现按 0.5/0.6 与官方 ref-en.txt 重写：

* prompt 由 csv_to_timeline.build_prompt() 生成——官方六段式、字段名独占行、
  summary 方括号任务类型、retention 官方标记集、正文英文 + <d>/(Sx) 作者层形态，
  与 N9 主装配器同一实现，不再自建自由 prompt（杜绝两层分叉）。
* 身份板写进 <Subject N>（在其中注明 as shown in <Picture 2/3>），
  <Picture 1> 只作每镜构图软锚——r2v 锁主体语义、不锚像素（像素锁属 fl2v）。
* refs 0 基，槽位固定：index 0 = 每镜帧 / 1 = 沈屿身份板 / 2 = 林晚身份板。
  本项目预览只有这 3 张真实资产；场景板与服装站位板缺失，留空不重排，
  场景改由 <Subject 3> 文字定义 + global.prompt 几何锚承载。
* global.prompt 只写场景几何（桌沿/窗台水平、窗边木桌、光向），
  不写人物站位与动作——站位由每段 detailed_description 决定（经验库 18.6）。
* 段级 taskType 留空，与 4 个 r2v 底座逐字节一致；仅 global.taskType 非空。
* 路径全部可移植：方案根用环境变量 H3_PIPELINE_ROOT 或按 __file__ 向上探测，
  项目基目录用 H3_PROJECT_BASE 或 cwd，模板用 __file__ 同目录——无硬编码盘符。

用法:
  python r2v预览出片-构造与提交.py 001          # 单镜构造
  python r2v预览出片-构造与提交.py all --submit  # 全片构造并提交
"""
import sys, json, os, time, argparse
from pathlib import Path


# ── 跨电脑可移植：禁止硬编码盘符，见 路径约定.md ────────────────────────────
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
    """含 render_submit.py / csv_to_timeline.py 的方案根。"""
    env = os.environ.get('H3_PIPELINE_ROOT')
    if env and (Path(env) / 'render_submit.py').is_file():
        return str(Path(env))
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / 'render_submit.py').is_file():
            return str(parent)
    for parent in here.parents:
        for cand in _scheme_roots(parent, 'R2V'):
            if (cand / 'render_submit.py').is_file():
                return str(cand)
    raise RuntimeError('找不到 render_submit.py：请设 H3_PIPELINE_ROOT=<方案根>')


PIPELINE_ROOT = _find_pipeline_root()
sys.path.insert(0, PIPELINE_ROOT)
import render_submit as rs
import csv_to_timeline as ct

# 项目基目录：环境变量覆盖，未设则用 cwd（换项目/换电脑只改环境变量）
BASE = os.environ.get('H3_PROJECT_BASE') or os.getcwd()
if not os.environ.get('H3_PROJECT_BASE'):
    print('[提示] 未设 H3_PROJECT_BASE，使用当前工作目录作为项目基目录：' + BASE)
# 底座模板与本脚本同目录，用 __file__ 推导（权威库 / 底座副本各读自己的模板）
TEMPLATE = str(Path(__file__).resolve().parent / 'H3-通用01-快出预览-r2v-4step-960x544.json')


def _default_out():
    """默认产物目录（每次调用现算，不在 import 时建目录）。"""
    return os.path.join(BASE, 'out', 'r2v_preview')

TASK = 'r2v — 参考主体生视频(Reference to Video)'
LORA = 'minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors'
# input/ 下的相对路径，3 段 <项目>/<类别>/<文件名>（与 CSV 路径契约一致）
FRAMES = '未说出口/frames'
ROLE_SHENYU = '未说出口/chars/IMG-SHENYU-SHEET.png'
ROLE_LINWAN = '未说出口/chars/IMG-LINWAN-SHEET.png'

# 角色定义（官方 <Subject N> 语义单元，身份板来源写在定义内，不独立建 Picture 条目）
SUBJECT_DEFS = (
    "<Picture 1> is the opening composition anchor of [Shot 1], a reference-image cue "
    "for the framing, the standing positions and the light direction rather than a "
    "pixel-locked first frame.\n"
    "<Subject 1> is SHENYU, a man with black center-parted shoulder-length hair, a silver "
    "ear line, a navy suit and a brown tie; his face, hairstyle and outfit stay identical "
    "in every shot, as shown in <Picture 2>.\n"
    "<Subject 2> is LINWAN, a woman with a high ponytail, dark brown air bangs, a cream "
    "knit vest, a white shirt and a brown tie; her face, hairstyle and outfit stay "
    "identical in every shot, as shown in <Picture 3>.\n"
    "<Subject 3> is the cafe interior beside a rain-streaked window, with a wooden table, "
    "cool grey window light and a warm pendant light; the table edge and the windowsill "
    "stay horizontal."
)
RETENTION = (
    "<Picture 1> (appears in [Shot 1]): partially_preserved - the opening framing, the "
    "standing positions and the light direction are retained as a soft cue rather than a "
    "pixel lock.\n"
    "<Subject 1> (appears in [Shot 1]): fully_preserved - the face, hairstyle, silver ear "
    "line, navy suit and brown tie are retained.\n"
    "<Subject 2> (appears in [Shot 1]): fully_preserved - the face, high ponytail, cream "
    "knit vest and white shirt are retained.\n"
    "<Subject 3> (appears in [Shot 1]): partially_preserved - the window-side table, the "
    "cool daylight and the warm pendant light are retained."
)
SUMMARY = ("[reference generation] <Subject 1> and <Subject 2> act inside <Subject 3>, "
           "with the opening framing taken from <Picture 1>.")
SOUNDSCAPE = "A quiet cafe ambience with soft rain against the window, and no speech in this shot."
MUSIC = "N/A"
NEG = ("text, subtitles, watermark, occlusion, panel grid, split screen, multi-panel "
       "layout, poster layout, extra persons, modern objects, blur, ghosting, deformed "
       "fingers, cropped feet, blood, bloodstains, wounds")
# global.prompt 只锁场景几何，不写站位/动作（经验库 18.6：global 抹平镜间差异）
SCENE_GEOMETRY = (
    "Cafe interior beside a rain-streaked window, a wooden table flush against the window, "
    "the table edge and the windowsill horizontal, cool grey daylight through the window "
    "and a warm pendant light above. Scene geometry only; no blocking, no character "
    "positions, no actions."
)

# 每镜：首帧文件名 / 首帧真实人数 / 动作提示（身份由身份板锁定，prompt 只写动作）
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


def frame_counts():
    return dict(FC)


def build(sid, fc, out_dir=None):
    out_dir = out_dir or _default_out()
    os.makedirs(out_dir, exist_ok=True)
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

    # 人数约束沿用原脚本实证值（0/1/2 人 + 过肩镜特例），写进正文而非独立 prompt
    count = custom_count or ('No people, no faces in frame.' if n == 0 else
             ('EXACTLY ONE person in frame.' if n == 1 else 'EXACTLY TWO people in frame.'))
    no_extra = ('No third person, no duplicate person.' if n == 0 else
                'Never add a third person, no duplicate person.')
    detailed = (
        "The target video uses a restrained live-action cinematic style in a rainy cafe "
        "with no subtitles, captions or on-screen text.\n"
        "[Shot 1] The shot begins from <Picture 1> in a fixed eye-level framing: "
        "<Subject 1> in the navy suit and <Subject 2> in the cream knit vest act inside "
        "<Subject 3>. " + action + " " + count + " " + no_extra
    )
    # 与 N9 主装配器同一实现：官方六段式 + 作者层 <d> 方言适配（本片无对白，音频段 none）
    row = {
        'subject_definitions': SUBJECT_DEFS,
        'summary': SUMMARY,
        'retention_analysis': RETENTION,
        'detailed_description': detailed,
        'overall_soundscape': SOUNDSCAPE,
        'non_diegetic_music': MUSIC,
        'audio_tag': 'none',
    }
    prompt = ct.build_prompt(row, dialogue_pace=False, dialect=True)

    # 0 基 refs：slot N → index N-1；缺场景板/服装板留空不重排
    refs = [
        ct.ref_obj(1, f'{FRAMES}/{frame}', 0),  # index 0 = 每镜帧
        ct.ref_obj(2, ROLE_SHENYU, 0),          # index 1 = 沈屿身份板
        ct.ref_obj(3, ROLE_LINWAN, 0),          # index 2 = 林晚身份板
    ]
    seg = tl['segments'][0]
    seg.update({
        'id': 'seg_' + sid.replace('-', '_'), 'start': 0, 'length': fc, 'frameCount': fc,
        'durationSec': round(fc / 24.0, 3), 'taskType': '', 'prompt': prompt,
        'negativePrompt': NEG, 'refs': refs,
        'refAudios': [], 'refVideos': [], 'genImage': {'imageFile': '', 'fileName': ''},
    })
    tl['segments'] = [seg]
    tl['totalFrames'] = fc
    tl['durationSec'] = round(fc / 24.0, 3)
    tl['global'].update({'taskType': TASK, 'prompt': SCENE_GEOMETRY, 'refs': refs})
    tl['output']['continuityEnabled'] = True
    ti['timeline_data'] = json.dumps(tl, ensure_ascii=False)
    ti['task_type'] = TASK
    ti['global_prompt'] = SCENE_GEOMETRY
    ti['total_frames'] = fc

    sk = next(k for k, v in api.items() if v['class_type'] == 'SaveVideo')
    api[sk]['inputs']['filename_prefix'] = '未说出口/r2v预览/SHOT-EP001-' + sid

    path = os.path.join(out_dir, 'SHOT-EP001-%s-r2v.json' % sid)
    json.dump(api, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return api, path


def submit(api, sid, out_dir=None):
    out_dir = out_dir or _default_out()
    os.makedirs(out_dir, exist_ok=True)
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
                      open(os.path.join(out_dir, 'SHOT-EP001-%s-r2v_result.json' % sid), 'w', encoding='utf-8'),
                      ensure_ascii=False, indent=1)
            return v.get('outputs', {})
        q = rs.get('/queue')
        print('[%02d] running=%d pending=%d' % (k, len(q.get('queue_running', [])), len(q.get('queue_pending', []))), flush=True)
        time.sleep(30)
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description='r2v 快出预览：构造 EP001 预览工作流（可选提交）')
    ap.add_argument('shot', nargs='?', default='001',
                    help='镜号（如 001/005/006B）或 all 表示全部')
    ap.add_argument('--submit', action='store_true', help='构造后提交到 ComfyUI')
    ap.add_argument('--out-dir', default=None,
                    help='产物目录；优先于环境变量 R2V_PREVIEW_OUT，默认 <项目基>/out/r2v_preview')
    args = ap.parse_args(argv)
    out_dir = args.out_dir or os.environ.get('R2V_PREVIEW_OUT') or _default_out()
    os.makedirs(out_dir, exist_ok=True)
    ids = list(SHOTS.keys()) if args.shot == 'all' else [args.shot]
    for sid in ids:
        api, path = build(sid, FC.get(sid, 102), out_dir)
        print('构造:', path, 'frames', FC.get(sid, 102))
        if args.submit:
            submit(api, sid, out_dir)
    return 0


if __name__ == '__main__':
    sys.exit(main())
