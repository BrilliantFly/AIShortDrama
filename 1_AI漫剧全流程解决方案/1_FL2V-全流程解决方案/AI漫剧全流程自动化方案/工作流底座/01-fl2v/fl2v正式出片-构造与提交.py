# -*- coding: utf-8 -*-
"""构造 fl2v 正式版工作流（12步 / 960×544 / 16段拆分）。

定位：fl2v 像素锁首帧（身份由首帧锁定，比 r2v 稳），正式画质。
16段结构沿用 H3-vibe-EP001-G01_final.json，首帧用最终正确帧图
（含 005/008/010 的 OTS/桌角修正版），动作提示词沿用构造预览_fl2v.py
（已对齐 OTS/桌面/水平桌沿），不含对白音频。

用法:
  python 构造正式_fl2v.py --dryrun              # 只构造 16 段 JSON
  python 构造正式_fl2v.py 007 --submit          # 单段试渲（007=005镜）
  python 构造正式_fl2v.py all --submit          # 全片 16 段提交
"""
import sys, json, os, time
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
    parents = list(here.parents)
    # 1) 自身/上级就是方案根（底座副本场景：.../工作流底座/01-fl2v/ 向上两级）
    for parent in parents:
        if (parent / 'render_submit.py').is_file():
            return str(parent)
    # 2) 资料库根向下找 fl2v 方案根（权威库场景：2_工作流/.../01-fl2v/ 向上到资料库根）
    for parent in parents:
        for cand in _scheme_roots(parent, 'FL2V'):
            if (cand / 'render_submit.py').is_file():
                return str(cand)
    raise RuntimeError('找不到 render_submit.py：请设 H3_PIPELINE_ROOT=<方案根>（含 render_submit.py 的目录）')

sys.path.insert(0, _find_pipeline_root())
import render_submit as rs

# 项目基目录：环境变量 H3_PROJECT_BASE 覆盖；未设则用当前工作目录并提示
# （换项目/换电脑只改环境变量，不写死盘符）
BASE = os.environ.get('H3_PROJECT_BASE') or os.getcwd()
if not os.environ.get('H3_PROJECT_BASE'):
    print('[提示] 未设 H3_PROJECT_BASE，使用当前工作目录作为项目基目录：' + BASE)
# 底座模板与本脚本同目录，用 __file__ 推导（权威库/底座副本各自读自己的同目录模板）
TEMPLATE = str(Path(__file__).resolve().parent / 'H3-通用00-快出预览-fl2v-12step-960x544.json')
OUT = os.path.join(BASE, 'out', 'fl2v_final')
os.makedirs(OUT, exist_ok=True)

TASK = 'fl2v — 首尾帧生视频(First-Last Frame)'
FRAMES = '未说出口/frames'

# ── 画质参数：fl2v 锁定 960×544 / 12 步（实测结论，不是保守取值）────────────
# 【实测 2026-11-28《未说出口》EP001】fl2v 首帧像素锁身份在 960×544 有效：
#   · 1344×768 时首帧 conditioning 失效 → 25步/1344 与 12步/1344 **均锁不住身份**
#     （实测：齐肩短发 + 开衫漂移），且 Director 输出实测始终是 960×544。
#   · 因此「正式版」与「预览整片」的差别**不在分辨率**（同为 960×544），
#     而在：16 段完整分镜填充 + 独立成片 + 统一字幕 + 对白口型驱动。
#
# 【2026-11-30 第十一轮 · 原实测配置不自洽，结论需重测】
#   上面的 1344 实测是**在分辨率字段互相矛盾的配置下**跑的，不是 fl2v 的能力上限：
#   当时只把 tl['output'] 改成 1344×768，而 tl 顶层 width/height/refMaxSize、
#   global.sourceWidth/Height 仍是残留的 960×544/960，REF_MAX_SIZE 也没跟着 WIDTH 走。
#   → 首帧按 ref_max_size=960 注入（缩到 960 宽），却要落进 1344 宽的输出画布，
#     **首帧与画布不是 1:1** → 像素锁必然失效 → 这才是"身份漂移"的机制，
#     而不是"fl2v 不能上 768p"。
#   同时"输出恒回落 960×544"恰好证明当时 tl 顶层与 output 打架、Director 取了 960。
#   结论：把**所有**分辨率字段同步到 1344×768 后重测，才谈得上 fl2v 能不能上高清。
#   参考：r2v 通用02（能正常出 1344×768）就是全字段自洽的形态。
#
# 现役仍是 960×544 / 12 步（已实跑验证）。要上高清必须走下面 build() 的
# assert_resolution_consistency() —— 字段不自洽直接抛错，绝不带病出片。
WIDTH, HEIGHT, STEPS = 960, 544, 12
CFG, SEED, FPS = 1.0, 42, 24.0
SAMPLER, SCHEDULER = 'res_multistep', 'simple'
SHIFT_VIDEO, SHIFT_AUDIO = 12.0, 3.0
# REF_MAX_SIZE 跟随输出宽度（不再独立硬编码）：
# 首帧像素锁的前提是「首帧注入尺寸 == 输出画布宽度」，ref_max_size 必须等于 WIDTH，
# 否则首帧被降采样后与画布错配，像素锁失效（身份漂移）。
REF_MAX_SIZE = WIDTH

# 每镜动作提示（身份由首帧像素锁定，prompt 只写动作）——沿用已修正的 fl2v 预览版
SHOTS = {
    '001': (2, 'A woman in a cream knit vest sits by the rain-streaked window; a man in a navy suit pushes the cafe door open holding an umbrella, then walks toward her and takes the opposite seat. Slow natural motion, fixed camera, light rain outside.'),
    '002': (2, 'The two people sit facing each other across the wooden table, the man leaning slightly forward, the woman lifting her gaze. Subtle restrained movement, fixed camera.'),
    '003': (1, 'The woman lowers her head and stirs the coffee with a small spoon, two sugar cubes resting on the table. Quiet melancholy motion, fixed camera.'),
    '004': (1, 'The man looks down at the two sugar cubes on the table, his old silver wristwatch catching the light, fingers resting on the table. Minimal motion, fixed camera.'),
    '005': (2, 'Over-the-shoulder shot: in soft focus the blurred back of a man in a navy blue suit sits in the left foreground, never turning around; across the table the woman in a cream knit vest looks up slowly from her coffee with restrained unspoken emotion, lips slightly parted as if about to speak, then lowers her gaze back to the cup. Subtle head movement, fixed camera, table edge and windowsill horizontal.'),
    '006': (2, 'The man picks up a sugar cube and places it into the woman cup; the woman watches his hand. Slow deliberate hand motion, fixed camera.'),
    '006B': (0, 'A hand in a cream knit sleeve drops a dry white sugar cube into a coffee cup; another hand in a white shirt cuff with an old silver watch rests on the cup handle. Only two hands, no faces, no third hand. Fixed camera.'),
    '007': (1, 'The man sits back slightly, glancing toward the window, a quiet restrained gesture. Minimal motion, fixed camera.'),
    '008': (2, 'Over-the-shoulder shot: the blurred back of a man in a navy blue suit occupies the left foreground, never turning around; across the table the woman in a cream knit vest glances toward the door then back down with a faint unresolved expression, hands resting on her coffee cup. Minimal motion, fixed camera.'),
    '009': (2, 'The two people sit facing each other across the table; the woman smiles faintly and looks away, the man rests his hand on the table. Restrained motion, fixed camera.'),
    '010': (0, 'Close-up of the wooden table beside the window, near edge and windowsill horizontal: a man hand wearing an old silver wristwatch rests around the coffee cup, beside it a small folded paper boat and a blue-and-white candy wrapper lie on the tabletop; the fingers shift slightly and the coffee surface ripples gently. Fixed camera.'),
}
# 特殊人数约束（OTS 两人但男主仅背影；010 仅一只手）
CUSTOM_COUNT = {
    '005': 'EXACTLY TWO people in frame — one woman in focus, one man seen only from the blurred back of his head and shoulder with no visible face.',
    '008': 'EXACTLY TWO people in frame — one woman in focus, one man seen only from the blurred back of his head and shoulder with no visible face.',
    '010': 'ONE man hand with a silver wristwatch visible, no face, no additional people; the paper boat and candy wrapper stay on the tabletop, not inside the cup.',
}

# ---- 对白/口型驱动（2026-11-29 补）----
# 16 段 -> 台词文本 + 说话角色。来源：r2v 正式版 final.json（H3-vibe-EP001-G01_final.json）。
# 口型一致靠「prompt 台词逐字 + refAudios 音色样本」驱动；SHENYU=<Audio 1>，LINWAN=<Audio 2>。
DIALOGUE = {
    'seg_002': ('SHENYU', '你这个位置，十年前也占着。'),
    'seg_003': ('SHENYU', '我坐后面，看得见你。'),
    'seg_004': ('LINWAN', '你怎么知道。'),
    'seg_005': ('LINWAN', '你还是不加糖。'),
    'seg_006': ('SHENYU', '你还是加两块。'),
    'seg_007': ('LINWAN', '那句话，你当年没说完。'),
    'seg_008': ('SHENYU', '现在说，算不算晚。'),
    'seg_010': ('LINWAN', '你先回答我。'),
    'seg_011': ('LINWAN', '十年前，你在车站等了多久。'),
    'seg_012': ('SHENYU', '三个小时。'),
    'seg_013': ('LINWAN', '我晚点了三分钟。'),
    'seg_014': ('SHENYU', '那我现在说完。你还听吗。'),
    'seg_016': ('LINWAN', '下次吧。'),
}
# seg_001 / seg_009 / seg_015 无台词（纯环境/动作镜）


def apply_resolution(tl, ti, width, height, ref_max_size):
    """把分辨率写进**所有**相关字段，保证首帧像素锁的尺寸前提成立。

    2026-11-30 新增。此前只更新 tl['output']，导致 tl 顶层 width/height/refMaxSize、
    global.sourceWidth/Height 残留旧值 —— 换分辨率时首帧注入尺寸与输出画布错配，
    像素锁失效（表现为"身份漂移"）。2026-11-28 的 1344 实测即栽在这里，
    使"fl2v 与高清互斥"的结论失真。

    tl : timeline dict（会被就地修改）
    ti : Director 的 inputs dict（会被就地修改）
    """
    long_edge = max(width, height)
    # 1) 输出画布（真正决定成片分辨率）
    tl['output'].update({'mode': 'fixed', 'width': width, 'height': height,
                         'longEdge': long_edge})
    # 2) timeline 顶层尺寸与参考图上限
    tl['width'] = width
    tl['height'] = height
    tl['refMaxSize'] = ref_max_size
    # 3) global 里的源尺寸（r2v 通用02 也残留 960，但输出画布仍正确；
    #    这里同步写入，避免再出现"字段之间互相打架"的形态）
    tl.setdefault('global', {})['sourceWidth'] = width
    tl['global']['sourceHeight'] = height
    # 4) Director 顶层字段
    ti['width'] = width
    ti['height'] = height
    ti['ref_max_size'] = ref_max_size


def assert_resolution_consistency(tl, ti):
    """提交前硬断言：所有分辨率字段必须互相自洽。

    不自洽 = 首帧注入尺寸 ≠ 输出画布宽度 = 像素锁必然失效 = 身份漂移。
    这里宁可当场抛错，也不让配置错配静默出片（与 build_one() 里对白硬断言同一思路）。
    """
    out = tl.get('output', {})
    checks = {
        'tl.output.width': out.get('width'),
        'tl.output.height': out.get('height'),
        'tl.width': tl.get('width'),
        'tl.height': tl.get('height'),
        'tl.refMaxSize': tl.get('refMaxSize'),
        'tl.global.sourceWidth': tl.get('global', {}).get('sourceWidth'),
        'tl.global.sourceHeight': tl.get('global', {}).get('sourceHeight'),
        'Director.width': ti.get('width'),
        'Director.height': ti.get('height'),
        'Director.ref_max_size': ti.get('ref_max_size'),
    }
    width = out.get('width')
    height = out.get('height')
    # 首帧注入尺寸必须等于输出画布宽度 —— 像素锁的硬前提
    if checks['tl.refMaxSize'] != width or checks['Director.ref_max_size'] != width:
        raise AssertionError(
            '分辨率不自洽：首帧注入尺寸(refMaxSize=%s / Director.ref_max_size=%s)'
            '必须等于输出画布宽度 %s，否则首帧像素锁失效（身份漂移）'
            % (checks['tl.refMaxSize'], checks['Director.ref_max_size'], width))
    for key, val in checks.items():
        if val is None:
            raise AssertionError('分辨率字段缺失：%s' % key)
    if checks['tl.output.height'] != height or checks['tl.height'] != height:
        raise AssertionError('分辨率不自洽：高度字段互相矛盾 %s' % checks)


def dlg_of(seg_id):
    """按段号取台词，兼容 seg_XXX / 裸号 XXX（经验库 §12.1 静默无对白事故防护）。

    事故根因：键格式写错（裸号 '008' vs 'seg_008'）时 DIALOGUE.get() 返回 None，
    段有台词但 prompt 无台词句、refAudios 为空，status 仍 success——全片静默无对白。
    统一走本函数后裸号也能命中；再配合 build_one() 的硬断言，彻底封死该故障。
    """
    if not seg_id:
        return None
    key = str(seg_id).strip()
    if key in DIALOGUE:
        return DIALOGUE[key]
    if key.isdigit() and len(key) == 3:
        return DIALOGUE.get('seg_' + key)
    return None
VOICE_FILE = {'SHENYU': 'REF-VOICE-SHENYU.wav', 'LINWAN': 'REF-VOICE-LINWAN.wav'}
VOICE_TAG = {'SHENYU': '<Audio 1>', 'LINWAN': '<Audio 2>'}
VOICES_SUBFOLDER = '未说出口/voices'

# 全局道具/微动作连续性（2026-11-29 补，问题4/5）
# 两杯咖啡：小说原文两人各一杯（林晚拢杯壁、沈屿手停杯柄），每段统一串。
PROP_CONTINUITY = ('Exactly TWO coffee cups on the wooden table, one in front of the woman '
                   'and one in front of the man, both consistent across shots. ')
# 关键 beat 微动作：按镜号补，普通镜用空串。
MICRO_ACTION = {
    '001': 'He folds the umbrella, shakes rain off it, pauses half a second on seeing her, then walks over; her phone lies screen-down, sleeves damp.',
    '003': 'She stirs twice with the small silver spoon and does not drink; two sugar cubes with rain-softened wrappers are pushed to the table middle.',
    '006': 'She places the sugar cubes into his cup one by one; his hand stops on the cup柄.',
    '010': 'She rises, takes her coat, buttons it only halfway; her umbrella tip drags a wet line on the floor, the glass door closes and the bell swings twice.',
}

# 16段：seg_id -> (首帧文件, 对应镜, 帧数)   -B 拆段继承对应镜动作
SEGMENTS = [
    ('seg_001', 'SHOT-EP001-001.png',     '001', 102),
    ('seg_002', 'SHOT-EP001-002.png',     '002', 102),
    ('seg_003', 'SHOT-EP001-002-B.png',   '002', 68),
    ('seg_004', 'SHOT-EP001-003.png',     '003', 102),
    ('seg_005', 'SHOT-EP001-003-B.png',   '003', 51),
    ('seg_006', 'SHOT-EP001-004.png',     '004', 102),
    ('seg_007', 'SHOT-EP001-005.png',     '005', 119),
    ('seg_008', 'SHOT-EP001-006.png',     '006', 102),
    ('seg_009', 'SHOT-EP001-006-B.png',   '006', 102),
    ('seg_010', 'SHOT-EP001-006B.png',    '006B', 85),
    ('seg_011', 'SHOT-EP001-006B-B.png',  '006B', 68),
    ('seg_012', 'SHOT-EP001-007.png',     '007', 102),
    ('seg_013', 'SHOT-EP001-008.png',     '008', 102),
    ('seg_014', 'SHOT-EP001-009.png',     '009', 102),
    ('seg_015', 'SHOT-EP001-009-B.png',   '009', 102),
    ('seg_016', 'SHOT-EP001-010.png',     '010', 119),
]


def prompt_for(shot, seg_id=None):
    n, action = SHOTS[shot]
    count = CUSTOM_COUNT.get(shot) or ('No people, no faces in frame.' if n == 0 else
             ('EXACTLY ONE person in frame.' if n == 1 else 'EXACTLY TWO people in frame.'))
    head = ('The provided first frame is the exact pixel starting point — preserve every face, '
            'hairstyle, costume, position, lighting and camera framing from it. ')
    # 微动作细节（问题5）
    micro = MICRO_ACTION.get(shot, '')
    micro_str = (' Key beats: ' + micro + ' ') if micro else ' '
    # 台词句（问题2/6）：有台词则注入逐字台词 + 音色引用，口型才有驱动
    dlg = dlg_of(seg_id)
    if dlg:
        who, text = dlg
        tag = VOICE_TAG[who]
        name = 'SHENYU' if who == 'SHENYU' else 'LINWAN'
        # 台词写法（经验库 11.5 已验证）：全英文指令 + 中文引号直引。
        # 严禁中文元指令词「台词逐字为」——实测会被模型连同台词一起念出。
        # 语言锚点 in Mandarin Chinese 必须有：r2v 13 段全带；fl2v 缺失实测被念成韩语。
        # 音色引用 <Audio N> 与口型由 refAudios + audioMode:generate 驱动，不写二次口型指令。
        # 【2026-11-29】禁用 "On-screen dialogue"：模型把 On-screen 字面理解成"显示到画面上"，
        # 会把台词文字画进画面（13 段中 2 段中招）。字幕统一后期加，不用生成式烧字。
        dlg_str = (f' Spoken dialogue, spoken verbatim in Mandarin Chinese by {name}: 「{text}」 '
                   f'using voice reference {tag}. ')
        audio_tail = ' Audio: reference'
    else:
        dlg_str = ''
        audio_tail = ' Audio: none'
    tail = (' Fixed camera, no cut, no re-render of identity, no duplicate person, '
            'no third person, no gender change, no extra hands. Soft cafe ambience with light rain. '
            'No text, no watermark, no collage.' + audio_tail)
    return head + count + ' ' + PROP_CONTINUITY + action + micro_str + dlg_str + tail


def build_one(seg_id, frame, shot, fc):
    """用模板构造单段 API（第一步：拿到干净的单段基底）。"""
    doc = json.load(open(TEMPLATE, encoding='utf-8'))
    api = rs.gui_to_api(doc)
    dk = next(k for k, v in api.items() if v['class_type'] == 'MiniMaxH3Director')
    ti = api[dk]['inputs']
    tl = json.loads(ti['timeline_data']) if isinstance(ti['timeline_data'], str) else ti['timeline_data']

    seg = tl['segments'][0]
    seg.update({
        'id': seg_id, 'start': 0, 'length': fc, 'frameCount': fc,
        'durationSec': round(fc / FPS, 3), 'taskType': TASK, 'prompt': prompt_for(shot, seg_id),
    })
    tl['segments'] = [seg]
    tl['totalFrames'] = fc
    tl['durationSec'] = round(fc / FPS, 3)

    imgref = {'index': 0, 'imageFile': FRAMES + '/' + frame, 'fileName': frame, 'type': 'input', 'subfolder': FRAMES}
    seg['refs'] = [imgref]
    seg['genImage'] = dict(imgref)
    # 对白音色（问题2/6）：有台词的段挂对应角色音色样本，无台词段留空
    dlg = dlg_of(seg_id)
    audioref = ({'index': 0, 'audioFile': VOICE_FILE[dlg[0]], 'fileName': VOICE_FILE[dlg[0]],
                 'type': 'input', 'subfolder': VOICES_SUBFOLDER} if dlg else None)
    seg['refAudios'] = [audioref] if audioref else []
    seg['refVideos'] = []
    tl['global'].update({'taskType': TASK, 'prompt': seg['prompt'], 'refs': [imgref], 'genImage': dict(imgref),
                         'refAudios': ([audioref] if audioref else [])})
    tl['output']['continuityEnabled'] = True
    # 无台词段（seg_001/009/015）generate 模式无台词文本锚定时会自由生成韩语碎词
    # （实测冒 "Ma的/那gamaitis/My goddess"）。mute 模式实测触发 SaveVideo 内存 bug，不可用。
    # 解决方案：保持 generate，合并前用 ffmpeg 把无台词段音轨替换为静音（见 out/静音化处理.py）。
    tl['output']['audioMode'] = 'generate'
    # ── 分辨率单一真源：WIDTH/HEIGHT 驱动**所有**分辨率字段 ──────────────
    # 为什么要全字段同步（2026-11-30 订正）：
    #   首帧像素锁的前提是「首帧注入尺寸 == 输出画布宽度」。
    #   只改 tl['output'] 而漏改 tl 顶层 / refMaxSize / sourceWidth，
    #   会让首帧按旧尺寸注入、新尺寸出画布 → 错配 → 身份漂移。
    #   2026-11-28 那次"1344 锁不住身份"就是这么跑出来的，不是能力上限。
    apply_resolution(tl, ti, WIDTH, HEIGHT, REF_MAX_SIZE)
    ti['timeline_data'] = json.dumps(tl, ensure_ascii=False)
    ti['task_type'] = TASK
    ti['global_prompt'] = seg['prompt']
    ti['total_frames'] = fc

    # 正式画质参数
    ti.update({'width': WIDTH, 'height': HEIGHT, 'ref_max_size': REF_MAX_SIZE, 'steps': STEPS,
               'cfg': CFG, 'seed': SEED, 'frame_rate': FPS,
               'sampler': SAMPLER, 'scheduler': SCHEDULER,
               'shift_video': SHIFT_VIDEO, 'shift_audio': SHIFT_AUDIO})

    # 提交前硬断言：分辨率字段必须全自洽（首帧注入尺寸 == 输出画布宽度）。
    # 错配不会报错、只会静默出"身份漂移"的片 —— 所以在这里当场拦住。
    assert_resolution_consistency(tl, ti)

    sk = next(k for k, v in api.items() if v['class_type'] == 'SaveVideo')
    api[sk]['inputs']['filename_prefix'] = '未说出口/fl2v正式/SHOT-' + seg_id.replace('seg_', '')

    # 提交前硬断言（经验库 §12.1 全片静默无对白事故防护，2026-11-30 落实）：
    # 有台词的段 prompt 必须含 'Spoken dialogue' 且 refAudios 非空；
    # 无台词的段两者都必须为空。任何键格式错误在这里立即暴露，不再静默出片。
    dlg_chk = dlg_of(seg_id)
    has_dlg_txt = 'Spoken dialogue' in seg['prompt']
    has_ref = bool(seg.get('refAudios'))
    if dlg_chk:
        assert has_dlg_txt and has_ref, (
            '%s 有台词但 prompt 缺 Spoken dialogue 或 refAudios 为空'
            '（has_dlg_txt=%s, refAudios=%s）' % (seg_id, has_dlg_txt, seg.get('refAudios')))
    else:
        assert not has_dlg_txt and not has_ref, (
            '%s 无台词但 prompt 含 Spoken dialogue 或 refAudios 非空'
            '（has_dlg_txt=%s, refAudios=%s）' % (seg_id, has_dlg_txt, seg.get('refAudios')))
    return api


def submit(api, tag):
    r = rs.post('/prompt', {'prompt': api, 'client_id': 'fl2v-final-' + tag})
    pid = r.get('prompt_id')
    print('提交返回:', json.dumps(r, ensure_ascii=False)[:300])
    if not pid:
        return None
    for k in range(120):  # 正式版慢，最多 60 分钟
        h = rs.get('/history/' + pid)
        if h:
            v = list(h.values())[0]
            st = v.get('status', {})
            print('完成 status_str=%s completed=%s' % (st.get('status_str'), st.get('completed')))
            for m in st.get('messages', []):
                if isinstance(m, list) and m and m[0] == 'execution_error':
                    print('执行错误:', json.dumps(m[1], ensure_ascii=False)[:800])
            json.dump({'prompt_id': pid, 'status': st, 'outputs': v.get('outputs', {})},
                      open(os.path.join(OUT, tag + '_result.json'), 'w', encoding='utf-8'),
                      ensure_ascii=False, indent=1)
            return v.get('outputs', {})
        q = rs.get('/queue')
        print('[%03d] running=%d pending=%d' % (k, len(q.get('queue_running', [])), len(q.get('queue_pending', []))), flush=True)
        time.sleep(30)
    return None


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    do_submit = '--submit' in sys.argv
    arg = args[0] if args else 'dryrun'

    if arg == 'dryrun':
        total = sum(s[3] for s in SEGMENTS)
        for seg_id, frame, shot, fc in SEGMENTS:
            api = build_one(seg_id, frame, shot, fc)
            p = os.path.join(OUT, seg_id + '.json')
            json.dump(api, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('构造完成 %d 段，总帧 %d (%.2fs @24fps)' % (len(SEGMENTS), total, total / FPS))
        print('参数: %dx%d / %d步 / cfg%s / %s+%s / shift %s+%s' %
              (WIDTH, HEIGHT, STEPS, CFG, SAMPLER, SCHEDULER, SHIFT_VIDEO, SHIFT_AUDIO))
        print('输出目录:', OUT)
    else:
        ids = SEGMENTS if arg == 'all' else [s for s in SEGMENTS if s[0] == arg or s[0].endswith(arg)]
        if not ids:
            print('未找到段:', arg, '可用: seg_001..seg_016 或 all')
            sys.exit(1)
        for seg_id, frame, shot, fc in ids:
            api = build_one(seg_id, frame, shot, fc)
            p = os.path.join(OUT, seg_id + '.json')
            json.dump(api, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print('构造:', seg_id, frame, shot, fc, 'frames')
            if do_submit:
                submit(api, seg_id)
