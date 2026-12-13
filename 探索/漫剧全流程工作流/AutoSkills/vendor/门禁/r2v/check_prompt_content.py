#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
prompt 内容体检门禁（r2v · 官方 Ref2VA 符合性版，2026-11-30）

权威基准：MiniMax 官方 skills/h3-prompt-writing/references/ref-en.txt + base-en.txt
（六段式字段名/顺序、四类标签语义、summary 任务类型表、retention 标记集、
detailed_description 的对白/说话人/时间戳/运镜三维度规则、音频段规则）。
「原则以官方为准」——本地经验只做补充，不与官方条款冲突。

原有断言（经验库 18.4 / 34）全部保留并加严，新增官方符合性断言：

  1. [Shot N] 镜号口径（--shot-index-mode single|group；single = 每镜独立出片，[Shot 1] 合法）
  2. <Subject 1> 身份定义 >80 字符且非孤立 speaker
  3. detailed_description 含该镜具体动作，不是通用模板
  4. 跨镜 detailed_description 不得完全相同
  5. 标签跨段一致性：引用的 <Subject N> 必须在 subject_definitions 定义
  6. 【官方 §3】summary 必须以方括号任务类型前缀开头，类型合法、不重复、与音频标签兼容
  7. 【官方 §4】retention_analysis 每个标签一行 + 官方位置标注 + 标记集合法 + 不写 (Sx)
  8. 【官方 §2】subject_definitions 每标签独占一行；只用来定义角色/场景/服装/风格的图
     不得单独建 <Picture N> 条目（须在 <Subject N> 定义内引用来源）
  9. 【官方 §5】detailed_description：英文正文、<d>[Language]、(Sx) 声源、
     [Shot 1] 无时间戳 / 后续镜须带 At MM:SS.mmm、运镜三维度、词数下限
 10. 【官方 §2.4/§6】<Audio N> 在定义/保留/正文三处一致 + summary 音频任务类型唯一且兼容
 11. 【官方 §6】overall_soundscape 不得为 N/A（仅在明确要求全片静音时可用）
 12. 【官方】audio_tag 列与 <Audio N> 语义对应（reference / fully_copy / none）

用法：
  python check_prompt_content.py shotlist.csv
  python check_prompt_content.py shotlist.csv --shot-index-mode group
  python check_prompt_content.py shotlist.csv --prompt-md 分镜/视频提示词.md
  python check_prompt_content.py shotlist.csv --allow-content      # 只统计不阻断

退出码：0 = PASS（可含提醒）；1 = 有内容 FAIL。
"""
import os
import re
import sys
import csv
import argparse

# 与 csv_to_timeline.py 的 PROMPT_SECTIONS 严格一致（官方 Ref2VA 六段式，顺序不可改）
PROMPT_SECTIONS = [
    "subject_definitions",
    "summary",
    "retention_analysis",
    "detailed_description",
    "overall_soundscape",
    "non_diegetic_music",
]

# ---------------------------------------------------------------- 官方常量（ref-en.txt）
# §3 summary 任务类型表
TASK_TYPES = [
    "keyframe completion",
    "reference generation",
    "video editing",
    "video continuation",
    "audio reuse",
    "audio reference",
]
TASK_TYPE_SET = set(TASK_TYPES)
AUDIO_TASK_TYPES = {"audio reuse", "audio reference"}
# §4.1 可见内容关系标记
VISIBLE_MARKERS = {"fully_preserved", "partially_preserved", "attribute_transfer", "weak_reference"}
# §4.2 音频关系标记
AUDIO_MARKERS = {"fully_copy", "partially_copy", "reference", "weak_reference"}
SHOT_TAG_RE = re.compile(r"\[Shot\s+(\d+)\]", re.I)
SHOT_TAG_FULL_RE = re.compile(r"\[Shot\s+(\d+)\](\s+At\s+\d{2}:\d{2}\.\d{3},)?", re.I)
PIC2_RE = re.compile(r"<Picture\s*2>(.*?)(?=<Picture\s*\d|<Subject\s*\d|$)", re.I | re.S)
SUBJ_RE = re.compile(r"<Subject\s*\d+>(.*?)(?=<(?:Picture|Video|Audio|Subject)\s*\d|$)", re.I | re.S)
SUBJ_ANY_RE = re.compile(r"<Subject\s*(\d+)\s*(?:\([^)]*\))?>", re.I)
LABEL_RE = re.compile(r"<(Subject|Picture|Video|Audio)\s*(\d+)>", re.I)
DEF_LINE_RE = re.compile(
    r"^\s*<(Subject|Picture|Video|Audio)\s*(\d+)>\s+(?:is|are)\s+(.+?)\s*$", re.I)
RETENTION_LINE_RE = re.compile(
    r"^\s*<(Subject|Picture|Video|Audio)\s*(\d+)>\s*(?P<pos>\([^)]*\))?\s*:\s*"
    r"(?P<marker>fully_preserved|partially_preserved|attribute_transfer|weak_reference|"
    r"fully_copy|partially_copy|reference)\s*-\s*(?P<body>.+?)\s*$", re.I)
D_TAG_RE = re.compile(r"<d>\[(?P<lang>[^\]]+)\]\s*(?P<text>.*?)</d>", re.S)
D_TAG_NO_LANG_RE = re.compile(r"<d>(?!\s*\[)(?P<text>.*?)</d>", re.S)
SPEAKER_RE = re.compile(r"\(S\d+\)")
SUBJECT_SPEAKER_RE = re.compile(r"<Subject\s*\d+>\s*\(S\d+\)")
QUOTED_TEXT_RE = re.compile(r"\"[^\"]*\"")
CJK_RE = re.compile(r"[㐀-鿿豈-﫿぀-ヿ]")
EN_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'’-]*")
REUSE_RE = re.compile(
    r"same (?:identity|as|costume|outfit)|identical to|as (?:defined|above)|see above|above", re.I
)
EMPTY_SPEAKER_RE = re.compile(
    r"^(?:on-screen\s+speaker|speaker|person|subject|character)(?:\s+\w+)?$", re.I
)
# 通用空模板特征（经验库 18.1 ④：detailed_description 只剩 "Fixed camera + 台词 + 环境音"）
VAGUE_DESC_RE = re.compile(
    r"^\s*(?:fixed\s+camera|static\s+camera|locked\s+camera)\s*[+&、,，]\s*(?:台词|dialogue|speech)",
    re.I,
)
VAGUE_ONLY_RE = re.compile(
    r"^\s*(?:establishing\s+frame|scene\s+plate|shot\s+setup)\s+for\s+S?\d+\s*[.。；;]?\s*$", re.I
)
PLACEHOLDER_RE = re.compile(r"\b(?:TBD|TODO|N/?A|generic)\b", re.I)
# 动作动词形态表（F178 形态盲区修补）：原形/三单/-ing/-ed 全认。
# 原表只认 stands/walks 等原形，动作库节内物理事实句常用 -ing 分词
# (handing/pressing/tilting...) 会触发"未检出动作动词"伪缺失 WARN。
_ACTION_VERB_STEMS = [
    "stand","sit","walk","step","pass","turn","glance","look","reach","hand","hold",
    "pick","place","put","move","lean","face","nod","shake","smile","frown","speak",
    "say","answer","whisper","pause","stop","follow","swing","crouch","rise","open",
    "close","touch","grab","drop","point","watch","tap","slam","lower","push","press",
    "wave","spread","raise","run","cover","count","blink","stare","take","cough",
    "breathe","chop","freeze","lift","land","return","lock","slip","settle","steady",
    "flick","twirl","drift","release","bend","narrow","compress","shift","trail",
    "float","cast","slide","rest","bump","catch","curl","part","tense","set","fix",
    "tilt","focus","unfocus","grab","seize","steady",
]
def _verb_forms(stem):
    forms = {stem, stem + "s", stem + "ed", stem + "ing"}
    if stem.endswith("e"):
        forms |= {stem + "d", stem[:-1] + "ing"}
    if (len(stem) > 2 and stem[-1] not in "aeiouwxy"
            and stem[-2] in "aeiou" and stem[-3] not in "aeiou"):
        forms |= {stem + stem[-1] + "ed", stem + stem[-1] + "ing"}
    if stem.endswith("y") and len(stem) > 1 and stem[-2] not in "aeiou":
        forms |= {stem[:-1] + "ies", stem[:-1] + "ied"}
    return forms
_VERB_FORMS = set()
for _stem in _ACTION_VERB_STEMS:
    _VERB_FORMS |= _verb_forms(_stem)
# 不规则过去式/过去分词
_VERB_FORMS |= {"held", "caught", "shut", "bent", "slid", "ran", "said", "took",
                "got", "brought", "shook", "spoke", "stood", "sat", "made", "saw",
                "knew", "felt", "fell", "twisted", "bumped", "slipped", "stopped", "timed", "raised", "lowered", "compressed", "fixed", "parted", "curled", "shook", "held"}
ACTION_VERBS_RE = re.compile(
    r"\b(?:" + "|".join(sorted(_VERB_FORMS, key=len, reverse=True)) + r")\b", re.I,
)
SHOT_ID_NUM_RE = re.compile(r"(\d+)\s*$")
# 官方 §4.3 运镜三维度（类型 / 幅度 / 速度）
# 注意：static shot（固定机位）与 shake（自带幅度词）没有独立的幅度/速度维度，官方 §4.3 明确
# 「幅度与速度只在有意义时补」，故不纳入本检查。
CAMERA_MOTION_RE = re.compile(
    r"\b(?:zoom|push|pull|pan|truck|tilt|pedestal|arc|tracking)\b", re.I)
AMPLITUDE_RE = re.compile(r"with (?:small|large) amplitude", re.I)
SPEED_RE = re.compile(r"at (?:slow|fast) speed", re.I)
# 官方 §5.2 生成任务 detailed_description 词数区间
OFFICIAL_WORD_RANGE = (350, 500)
# 官方完整示例中最短单镜的英文词数（约 60 词）→ 低于此判 FAIL
MIN_DESC_WORDS = 60


def shot_num(sid):
    """从 S004 / SHOT-EP001-004 / 004 提取镜号整数；提取不到返回 None。"""
    m = SHOT_ID_NUM_RE.search((sid or "").strip())
    return int(m.group(1)) if m else None


def pic2_desc(text):
    m = PIC2_RE.search(text or "")
    return (m.group(1) if m else "").strip(" \t\r\n：:；;，,。.")


def subject_desc(text):
    """r2v 语义：<Subject 1> 身份定义正文。"""
    m = SUBJ_RE.search(text or "")
    return (m.group(1) if m else "").strip(" \t\r\n：:；;，,。.")


def subject_ids(text):
    """取文本里出现的所有 Subject 编号（含 <Subject 1> (S1) 形式）。"""
    return set(int(n) for n in SUBJ_ANY_RE.findall(text or ""))


def norm_text(s):
    return re.sub(r"[\s；;，,。.：:、\-—]", "", s or "").lower()


def load_md_shots(path):
    """读视频提示词.md，返回 {镜号整数: 该镜块文本}；只认 ## SHOT-xxx 标题。"""
    if not path or not os.path.isfile(path):
        return {}
    text = open(path, encoding="utf-8").read()
    chunks = re.split(r"(?m)^##\s+(SHOT-[^\s]+)", text)
    out = {}
    for i in range(1, len(chunks), 2):
        head, body = chunks[i], chunks[i + 1] if i + 1 < len(chunks) else ""
        n = shot_num(head)
        if n is not None:
            out[n] = body
    return out


def has_real_camera_motion(text: str) -> bool:
    """是否有真实运镜（排除 "static shot" / "with no push" 这类否定或固定机位表述）。"""
    for m in CAMERA_MOTION_RE.finditer(text or ""):
        before = text[max(0, m.start() - 16):m.start()].lower()
        if re.search(r"\b(?:no|not|without|never)\b[^.]*$", before):
            continue
        return True
    return False


def label_name(key):
    return "<%s %d>" % (key[0], key[1])


# ---------------------------------------------------------------- 官方符合性断言

def official_subject_definitions(sd, errors, warnings, sid):
    """官方 §2：每标签独占一行；只用来定义内容的图不得单独建 <Picture N> 条目。"""
    lines = [ln.strip() for ln in (sd or "").splitlines() if ln.strip()]
    if not lines:
        errors.append("%s subject_definitions 为空（官方 §2 至少要定义一个真实引用标签）" % sid)
        return set(), set()
    defined = set()
    for ln in lines:
        m = DEF_LINE_RE.match(ln)
        if not m:
            errors.append(
                "%s subject_definitions 有非「<标签> is ...」形态的行：%r"
                "（官方 §2：每个被追踪的引用项独占一行并解释其标签含义与参考角色）" % (sid, ln[:80]))
            continue
        key = (m.group(1).capitalize(), int(m.group(2)))
        if key in defined:
            errors.append("%s subject_definitions 里 %s 重复定义" % (sid, label_name(key)))
        defined.add(key)
    # 定义内部引用的其它标签 = 来源引用（官方 §2 的推荐写法）
    source_cited = set()
    for ln in lines:
        own = DEF_LINE_RE.match(ln)
        if not own:
            continue
        own_key = (own.group(1).capitalize(), int(own.group(2)))
        for kind, n in LABEL_RE.findall(ln):
            k = (kind.capitalize(), int(n))
            if k != own_key:
                source_cited.add(k)
    # 官方 §2：只被别处引用、不单独分析的图不应有独立条目
    for kind, n in sorted(source_cited):
        if (kind, n) not in defined:
            continue
        if kind in ("Picture", "Video"):
            warnings.append(
                "%s %s 有独立定义行又在别的定义里被引用——官方 §2：若该图只用来定义角色/场景/服装/风格，"
                "不要单独建条目，应在对应 <Subject N> 定义内引用来源（如 as shown in %s）"
                % (sid, label_name((kind, n)), label_name((kind, n))))
    # 官方 §2.4：<Audio N> 定义必须绑定目标说话人 (Sx)
    for kind, n in sorted(defined):
        if kind != "Audio":
            continue
        if not re.search(r"<(?:Subject\s*\d+|Audio\s*\d+)>\s*\(S\d+\)", sd, re.I):
            errors.append(
                "%s %s 定义未绑定目标说话人 (Sx)——官方 §2.4：对应目标说话人时复用该说话人全局 ID，"
                "写成 <Subject N> (Sx)，不得在音频定义里另起编号" % (sid, label_name((kind, n))))
    return defined, source_cited


def official_summary(sm, defined, source_cited, errors, sid):
    """官方 §3：方括号任务类型前缀 + 类型合法/不重复 + 不引入新标签。"""
    if not sm or not sm.strip():
        errors.append("%s summary 为空（官方 §3：用一个简短英文段落概述目标视频与引用关系）" % sid)
        return set()
    m = re.match(r"^\[([^\]\n]+)\]\s+(.+)$", sm.strip(), re.S)
    if not m:
        errors.append(
            "%s summary 没有方括号任务类型前缀——官方 §3 强制：summary 必须以 [任务类型] 开头，"
            "例如 [reference generation + audio reference] ..." % sid)
        return set()
    tasks = []
    for t in [x.strip() for x in m.group(1).split("+")]:
        if t not in TASK_TYPE_SET:
            errors.append("%s summary 任务类型 %r 不在官方表内（合法值：%s）"
                          % (sid, t, " / ".join(TASK_TYPES)))
        if t in tasks:
            errors.append("%s summary 任务类型 %r 重复（官方 §3：多类型用 ' + ' 拼接且不重复）" % (sid, t))
        tasks.append(t)
    known = set(defined) | set(source_cited)
    for kind, n in LABEL_RE.findall(m.group(2)):
        k = (kind.capitalize(), int(n))
        if k not in known:
            errors.append("%s summary 引入了未在 subject_definitions 定义的 %s"
                          "（官方 §3：summary 不得引入新的引用标签）" % (sid, label_name(k)))
    return set(tasks)


def official_retention(ret, defined, source_cited, errors, sid):
    """官方 §4：每个标签一行 + 位置标注 + 标记集合法 + 不写 (Sx)。"""
    lines = [ln.strip() for ln in (ret or "").splitlines() if ln.strip()]
    if not lines:
        errors.append("%s retention_analysis 为空（官方 §4：逐条说明每个引用项如何被保留/转移/复用）" % sid)
        return {}
    seen = {}
    for ln in lines:
        m = RETENTION_LINE_RE.match(ln)
        if not m:
            errors.append("%s retention_analysis 条目形态不符官方 §4：%r（应为 "
                          "<Subject N> (appears in [Shot 1]): fully_preserved - ...）" % (sid, ln[:90]))
            continue
        key = (m.group(1).capitalize(), int(m.group(2)))
        if key in seen:
            errors.append("%s retention_analysis 里 %s 出现多条条目（官方 §4：一个标签一行）"
                          % (sid, label_name(key)))
        seen[key] = m
        marker = m.group("marker").lower()
        if key[0] == "Audio":
            if marker not in AUDIO_MARKERS:
                errors.append("%s %s 的音频标记 %r 不在官方音频标记集内（%s）"
                              % (sid, label_name(key), marker, " / ".join(sorted(AUDIO_MARKERS))))
            if m.group("pos"):
                errors.append("%s %s 的音频条目不该带位置括号（官方 §4.2：<Audio N>: marker - ...）"
                              % (sid, label_name(key)))
        else:
            if marker not in VISIBLE_MARKERS:
                errors.append("%s %s 的可见内容标记 %r 不在官方标记集内（%s）"
                              % (sid, label_name(key), marker, " / ".join(sorted(VISIBLE_MARKERS))))
            if not m.group("pos"):
                errors.append("%s %s 缺官方位置标注（官方 §4.1：<Subject 1> (appears in [Shot 1], [Shot 3]): ...；"
                              "<Picture 2> ([Shot 1] first frame): ...）" % (sid, label_name(key)))
    for key in sorted(defined):
        if key not in seen:
            errors.append("%s %s 定义了但 retention_analysis 没有对应条目（官方 §4：每个标签一行）"
                          % (sid, label_name(key)))
    for key in sorted(source_cited):
        if key in seen and key not in defined:
            errors.append("%s %s 只在别的定义里被引用、不单独分析，不应单列 retention 条目（官方 §2/§4）"
                          % (sid, label_name(key)))
    if SPEAKER_RE.search(ret or ""):
        errors.append("%s retention_analysis 里出现 (Sx)（官方 §5.4：说话人 ID 只在 detailed_description 里用）"
                      % sid)
    return seen


def official_detailed_description(dd, errors, warnings, sid):
    """官方 §5：英文正文 / <d>[Language] / (Sx) / 时间戳 / 运镜三维度 / 词数。"""
    text = (dd or "").strip()
    if not text:
        errors.append("%s detailed_description 为空" % sid)
        return
    shots = list(SHOT_TAG_FULL_RE.finditer(text))
    if not shots:
        errors.append("%s detailed_description 没有 [Shot N] 标记（官方 §5）" % sid)
    else:
        for m in shots:
            n = int(m.group(1))
            has_stamp = bool(m.group(2))
            if n == 1 and has_stamp:
                errors.append("%s [Shot 1] 不该带时间戳（官方 §5.1：首镜无时间戳，切点时间从 [Shot 2] 起）" % sid)
            if n >= 2 and not has_stamp:
                errors.append("%s [Shot %d] 缺 At MM:SS.mmm 切点时间（官方 §5.1）" % (sid, n))
    for _ in D_TAG_NO_LANG_RE.finditer(text):
        errors.append("%s detailed_description 里的 <d> 缺语言标签（官方 §5.4：写作 <d>[Language] ...</d>）" % sid)
    for m in D_TAG_RE.finditer(text):
        preceding = text[max(0, m.start() - 700):m.start()]
        if not SPEAKER_RE.search(preceding):
            errors.append("%s 台词 <d>[%s] 前 700 字符内没有 (Sx) 声源（官方 §5.4："
                          "被引用主体发声时写 <Subject N> (Sx)）" % (sid, m.group("lang")))
    if SPEAKER_RE.search(text) and not SUBJECT_SPEAKER_RE.search(text):
        warnings.append("%s detailed_description 有 (Sx) 但没有 <Subject N> (Sx) 形态——"
                        "官方 §5.4：主体发声写 <Subject N> (Sx)；无对应 Subject 时用稳定嗓音描述 + (Sx)" % sid)
    body = D_TAG_RE.sub(" ", text)
    body = QUOTED_TEXT_RE.sub(" ", body)
    if CJK_RE.search(body):
        bad = "".join(CJK_RE.findall(body)[:8])
        errors.append("%s detailed_description 正文混入中文 %s（官方 §5.1：正文英文，"
                      "只有 <d> 内对白与画面可见文字保留原语言）" % (sid, bad))
    prose = D_TAG_RE.sub(" ", body)
    n = len(EN_WORD_RE.findall(prose))
    if n < MIN_DESC_WORDS:
        errors.append("%s detailed_description 英文正文仅 %d 词（官方 §5.2 要求按信息负载充分展开，"
                      "官方完整示例中最短单镜约 %d 词）" % (sid, n, MIN_DESC_WORDS))
    elif n < OFFICIAL_WORD_RANGE[0]:
        warnings.append("%s detailed_description 英文正文 %d 词，未达官方 §5.2 的 %d-%d 词区间"
                        "（本副本每段为单镜独立生成，官方允许按信息负载分配，但仍建议补足画面细节）"
                        % (sid, n, OFFICIAL_WORD_RANGE[0], OFFICIAL_WORD_RANGE[1]))
    idx = text.find("[Shot 1]")
    if idx > 0 and len(EN_WORD_RE.findall(text[:idx])) < 4:
        warnings.append("%s [Shot 1] 之前没有风格开场句（官方 §5.2：风格用一到两句英文写在 [Shot 1] 之前）" % sid)
    if has_real_camera_motion(prose):
        if not AMPLITUDE_RE.search(prose) and not SPEED_RE.search(prose):
            warnings.append("%s 有运镜但没写幅度/速度（官方 §4.3：运镜 = 类型 + 幅度 + 速度，"
                            "幅度与速度只在有意义时补）" % sid)


def official_audio(sd, ret_seen, dd, tasks, audio_tag, errors, sid):
    """官方 §2.4 / §4.2 / §6：<Audio N> 三处一致 + summary 音频任务类型唯一且兼容。"""
    sd_labels = {(k.capitalize(), int(n)) for k, n in LABEL_RE.findall(sd or "")}
    audio_defined = {k for k in sd_labels if k[0] == "Audio"}
    dd_labels = {(k.capitalize(), int(n)) for k, n in LABEL_RE.findall(dd or "")}
    audio_in_dd = {k for k in dd_labels if k[0] == "Audio"}
    audio_retained = {k for k in ret_seen if k[0] == "Audio"}

    for key in sorted(audio_defined):
        if key not in audio_retained:
            errors.append("%s %s 定义了但 retention_analysis 没有条目（官方 §4.2）"
                          % (sid, label_name(key)))
        if key not in audio_in_dd:
            errors.append("%s %s 没有在 detailed_description 的对应音频事件处被引用"
                          "（官方 §5.3：在音频关系生效的镜头或语义阶段引用 <Audio N>）" % (sid, label_name(key)))
    for key in sorted(audio_in_dd | audio_retained):
        if key not in audio_defined:
            errors.append("%s %s 在正文/保留段出现但 subject_definitions 没有定义（官方 §2）"
                          % (sid, label_name(key)))

    audio_tasks = sorted(tasks & AUDIO_TASK_TYPES)
    if audio_defined and len(audio_tasks) != 1:
        errors.append("%s 有 <Audio N> 但 summary 音频任务类型数为 %d（官方 §3：多类型用 ' + ' 拼接且不重复，"
                      "音频关系只能占一个）" % (sid, len(audio_tasks)))
    if not audio_defined and audio_tasks:
        errors.append("%s summary 声明了音频任务类型 %s 但没有 <Audio N> 标签（官方 §3）"
                      % (sid, "/".join(audio_tasks)))
    mode = audio_tasks[0] if len(audio_tasks) == 1 else None
    if mode == "audio reuse":
        allowed = {"fully_copy", "partially_copy"}
    elif mode == "audio reference":
        allowed = {"reference", "weak_reference"}
    else:
        allowed = None
    if allowed is not None:
        for key, m in ret_seen.items():
            if key[0] != "Audio":
                continue
            marker = m.group("marker").lower()
            if marker not in allowed:
                errors.append("%s %s 的标记 %r 与 summary 任务类型 %r 不兼容（官方 §3/§4.2）"
                              % (sid, label_name(key), marker, mode))
    tag = (audio_tag or "none").strip().lower()
    if tag == "none":
        if audio_defined:
            errors.append("%s audio_tag=none 但六段里定义了 %s（官方 §2.4：用了音频就要有 <Audio N> 定义）"
                          % (sid, "、".join(label_name(k) for k in sorted(audio_defined))))
    elif tag in ("reference", "fully_copy"):
        if not audio_defined:
            errors.append("%s audio_tag=%s 但六段里没有 <Audio N> 定义（官方 §2.4）" % (sid, tag))
        if mode:
            expect = "audio reference" if tag == "reference" else "audio reuse"
            if mode != expect:
                errors.append("%s audio_tag=%s 应对应 summary 任务类型 %r，实为 %r（官方 §3）"
                              % (sid, tag, expect, mode))
    else:
        errors.append("%s audio_tag=%r 非法（只能是 reference / fully_copy / none）" % (sid, tag))


def official_audio_sections(soundscape, music, errors, warnings, sid):
    """官方 §6 / base-en §4.6-4.7。"""
    s = (soundscape or "").strip()
    if not s:
        errors.append("%s overall_soundscape 为空（官方 §4.6：1-4 句英文概述全片环境声与物理声）" % sid)
    elif re.match(r"^N/?A$", s, re.I):
        errors.append("%s overall_soundscape 写成 N/A（官方 §4.6：N/A 只在用户明确要求全片静音时使用）" % sid)
    else:
        n = len([x for x in re.split(r"(?<=[.!?])\s+", s) if x.strip()])
        if n > 4:
            warnings.append("%s overall_soundscape %d 句（官方 §4.6：1-4 句）" % (sid, n))
    m = (music or "").strip()
    if not m:
        errors.append("%s non_diegetic_music 为空（官方 §4.7：无配乐写 N/A）" % sid)
    elif not re.match(r"^N/?A$", m, re.I):
        n = len([x for x in re.split(r"(?<=[.!?])\s+", m) if x.strip()])
        if n > 3:
            warnings.append("%s non_diegetic_music %d 句（官方 §4.7：1-3 句）" % (sid, n))


def main():
    ap = argparse.ArgumentParser(description="prompt 内容体检门禁（官方 Ref2VA 符合性 + 经验库 18.4 断言）")
    ap.add_argument("csv", help="shotlist CSV（需含 PROMPT_SECTIONS 六列 + shot_id）")
    ap.add_argument("--prompt-md", help="可选：视频提示词.md，用于「写对了没用上」提醒")
    ap.add_argument("--min-pic2", "--min-subject", type=int, default=80,
                    help="<Subject 1> 身份描述最小字符数，默认 80（旧名 --min-pic2 保留）")
    ap.add_argument("--min-desc", type=int, default=40, help="detailed_description 最小字符数，默认 40")
    ap.add_argument("--shot-index-mode", choices=["single", "group"], default="single",
                    help="single: 每镜独立出片，[Shot 1] 合法（默认）；group: 整组 timeline，N 必须等于镜号")
    ap.add_argument("--allow-content", action="store_true", help="只统计不阻断")
    args = ap.parse_args()

    if not os.path.isfile(args.csv):
        print("FAIL: 文件不存在:", args.csv)
        return 1
    with open(args.csv, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        print("FAIL: CSV 无数据行")
        return 1

    errors, warnings = [], []
    md_shots = load_md_shots(args.prompt_md)
    seen_desc = {}   # 归一化 detailed_description -> 首个 shot_id

    print("%-10s %-9s %-8s %-8s %-8s %s" % (
        "SHOT", "SHOT#N", "SUBJ", "DESC", "MD", "状态"))

    for r in rows:
        sid = (r.get("shot_id") or "?").strip()
        want = shot_num(sid)
        six = {k: (r.get(k) or "") for k in PROMPT_SECTIONS}
        err_before = len(errors)
        pic2_bad = pic2_warn = desc_bad = False

        # 1) [Shot N] 镜号口径：single = 每镜独立出片（[Shot 1] 合法）；group = N 必须等于镜号
        tags = []
        for k in PROMPT_SECTIONS:
            tags += [(k, int(n)) for n in SHOT_TAG_RE.findall(six[k])]
        bad_tags = []
        if want is None:
            errors.append("%s shot_id 无法提取镜号（期望 S004 形式）" % sid)
        for k, n in tags:
            if args.shot_index_mode == "group":
                if want is not None and n != want:
                    bad_tags.append((k, n))
            elif n != 1:
                bad_tags.append((k, n))
        for k, n in bad_tags:
            if args.shot_index_mode == "group":
                errors.append("%s [%s] 的 [Shot %d] 镜号错，应为 [Shot %d]——H3 会当成第 %d 镜开头"
                              % (sid, k, n, want, n))
            else:
                errors.append("%s [%s] 出现 [Shot %d]，但 single 模式下每镜独立出片只能用 [Shot 1]"
                              "（官方 base-en §4.2：[Shot 1] 为开场镜且无时间戳；"
                              "整组 timeline 请加 --shot-index-mode group）" % (sid, k, n))

        # 2) r2v 语义：<Subject 1> 身份定义 >80 字符 + 非孤立 speaker；旧 <Picture 2> 降级为 WARN
        subj_def = six["subject_definitions"]
        p2 = subject_desc(subj_def)
        if not p2:
            p2 = pic2_desc(subj_def)
            if p2:
                warnings.append("%s 身份板写成 <Picture 2>（旧帧锚语义）——官方要求改作 <Subject 1>，"
                                "在其中注明 as shown in <Picture 2> 引用图片来源（经验库 34）" % sid)
                pic2_warn = True
        if not p2:
            errors.append("%s subject_definitions 缺 <Subject 1> 身份定义"
                          "（旧 <Picture 2> 可读但应迁移）" % sid)
            pic2_bad = True
        elif EMPTY_SPEAKER_RE.match(p2):
            errors.append("%s <Subject 1> 只有孤立 %r，无身份/服装/发型锚"
                          % (sid, p2))
            pic2_bad = True
        elif len(p2) <= args.min_pic2 and not REUSE_RE.search(p2):
            errors.append("%s <Subject 1> 描述仅 %d 字符（≤%d），且非明确复用上文——须写全身份"
                          "（如 29yo East Asian man, navy suit, mid-length black hair...）"
                          % (sid, len(p2), args.min_pic2))
            pic2_bad = True
        elif len(p2) <= args.min_pic2:
            warnings.append("%s <Subject 1> 仅 %d 字符，靠复用上文 %r——若非同一人连续镜请补写"
                            % (sid, len(p2), p2[:50]))
            pic2_warn = True

        # 3) detailed_description 具体动作
        desc = six["detailed_description"].strip()
        if not desc:
            errors.append("%s detailed_description 为空" % sid)
            desc_bad = True
        elif len(desc) < args.min_desc:
            errors.append("%s detailed_description 仅 %d 字符（<%d），无具体动作"
                          % (sid, len(desc), args.min_desc))
            desc_bad = True
        elif VAGUE_DESC_RE.search(desc) or VAGUE_ONLY_RE.search(desc) or PLACEHOLDER_RE.search(desc):
            errors.append("%s detailed_description 是通用模板 %r——须逐镜写动作与朝向"
                          % (sid, desc[:60]))
            desc_bad = True
        elif not ACTION_VERBS_RE.search(desc):
            warnings.append("%s detailed_description 未检出动作动词，疑似只有机位/台词：%r"
                            % (sid, desc[:60]))

        # 4) 跨镜模板复制
        nd = norm_text(desc)
        if nd and nd in seen_desc:
            errors.append("%s detailed_description 与 %s 完全相同（模板复制，镜间无差异）"
                          % (sid, seen_desc[nd]))
            desc_bad = True
        elif nd:
            seen_desc[nd] = sid

        # 5) r2v 语义：标签跨段一致性——引用了但未定义的 Subject 即 FAIL
        defined, source_cited = official_subject_definitions(
            six["subject_definitions"], errors, warnings, sid)
        used = subject_ids(six["retention_analysis"]) | subject_ids(six["detailed_description"])
        undefined = sorted(used - subject_ids(six["subject_definitions"]))
        if undefined:
            errors.append("%s 引用了未定义的 Subject 标签 %s——subject_definitions 必须定义同号标签"
                          "（经验库 34 差异 #2）"
                          % (sid, ", ".join("<Subject %d>" % n for n in undefined)))

        # 6~11) 官方符合性断言
        tasks = official_summary(six["summary"], defined, source_cited, errors, sid)
        ret_seen = official_retention(six["retention_analysis"], defined, source_cited, errors, sid)
        official_detailed_description(six["detailed_description"], errors, warnings, sid)
        official_audio(six["subject_definitions"], ret_seen, six["detailed_description"],
                       tasks, r.get("audio_tag", "none"), errors, sid)
        official_audio_sections(six["overall_soundscape"], six["non_diegetic_music"],
                                errors, warnings, sid)

        # 12) 提示词单一事实源：md 对应镜远丰富于 CSV
        md_flag = "-"
        if want in md_shots:
            md_len = len(norm_text(md_shots[want]))
            csv_len = len(nd)
            md_flag = "%d/%d" % (csv_len, md_len)
            if md_len > csv_len * 2 and csv_len < 120:
                warnings.append("%s 视频提示词.md 内容（%d 字）远丰富于 CSV（%d 字）——"
                                "疑似「写对了但没用上」，请核对 CSV 六列是否回填"
                                % (sid, md_len, csv_len))
        elif args.prompt_md:
            warnings.append("%s 在视频提示词.md 中找不到对应镜块（## SHOT-...）" % sid)

        ok = len(errors) == err_before
        print("%-10s %-9s %-8s %-8s %-8s %s" % (
            sid,
            "OK" if not bad_tags else "BAD(%d)" % len(bad_tags),
            "BAD" if pic2_bad else ("WARN" if pic2_warn else "OK"),
            "BAD" if desc_bad else "OK",
            md_flag,
            "OK" if ok else "CHECK",
        ))

    print()
    if errors:
        print("=== FAIL %d 项 ===" % len(errors))
        for e in errors:
            print("  -", e)
    if warnings:
        print("=== 提醒 %d 项 ===" % len(warnings))
        for w in warnings:
            print("  -", w)
    if not errors and not warnings:
        print("=== PASS：镜号/Subject身份/标签一致/动作描述/跨镜差异 + 官方六段符合性 全部合格 ===")

    if errors and args.allow_content:
        print("\n（--allow-content：仅统计，不阻断）")
        return 0
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
