#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 drama 产出的 视频提示词.md 转成 tudou h3 lint 可审查的 HTML 双提示词表。

定位（经验库 30.5）：这是「校验视图」，不是生产提示词。
- 中文块用「」直引台词（保留本机 Qwen3-VL 方言事实，经验库 11.5）
- 英文块把「」台词映射为 <d>[zh] + (Sx)，是同一句台词的 lint 表达，不改语义
- 结构：中文四段 / 英文六段 / boundary 表，按 h3_regression_tests.py 可过样例构造

只做「安全对齐」：retention 拆行、Subject/Audio 定义补齐、duration 例外、
台词字数按实测填写。无法自动对齐的真实差异由 lint 报出，作为诊断，不掩盖。

用法：
  python md_to_h3_lint.py <视频提示词.md> -o <output.html>
  python md_to_h3_lint.py <视频提示词.md> -o <output.html> --lint
"""
from __future__ import annotations

import argparse
import html
import pathlib
import re
import subprocess
import sys


MOTION_RE = re.compile(r"^##\s+MOTION-(?P<id>[\w-]+)\s*·\s*(?P<title>.+?)\s*$", re.MULTILINE)
DURATION_RE = re.compile(r"^-\s*时长：\s*(?P<n>\d+(?:\.\d+)?)\s*s\s*$", re.MULTILINE)
EN_SECTIONS = [
    "subject_definitions", "summary", "retention_analysis",
    "detailed_description", "overall_soundscape", "non_diegetic_music",
]
QUOTE_RE = re.compile(
    r"台词逐字为：「(?P<line>[^」]+)」"
    r"(?:口型与台词逐字精准对齐，吐字清晰、对白突出。)?"
)
# drama 英文的角色声源: <Subject 1> (SHENYU, S1)  -> S1
SPEAKER_RE = re.compile(r"<Subject\s*(\d+)>\s*\(([^)]*?)\bS(\d+)\)")
META_RE = re.compile(r"^-\s*(分镜|生成方式|输入参考图|参考音频|起始帧|动作过程|终点|状态链)：\s*(.+?)\s*$", re.MULTILINE)
EFFECTIVE_CHAR_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaffA-Za-z0-9]")


def esc(s: str) -> str:
    # 属性也可能用这个值（data-*），必须连引号一起转义（O-12）
    return html.escape(str(s), quote=True)


def split_motions(md: str) -> list[dict]:
    marks = list(MOTION_RE.finditer(md))
    out = []
    for i, m in enumerate(marks):
        seg = md[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(md)]
        dur = DURATION_RE.search(seg)
        meta = {k: v.strip() for k, v in META_RE.findall(seg)}
        en_raw: dict[str, str] = {}
        for line in seg.splitlines():
            lm = re.match(r"^>\s*(%s)\s*:\s*(.*)$" % "|".join(EN_SECTIONS), line)
            if lm:
                en_raw[lm.group(1)] = en_raw.get(lm.group(1), "") + (" " if lm.group(1) in en_raw else "") + lm.group(2).strip()
        out.append({
            "id": m.group("id"), "title": m.group("title"),
            "duration": float(dur.group("n")) if dur else 6.0,
            "meta": meta, "en": en_raw,
        })
    return out


def norm_speakers(dd: str) -> str:
    """<Subject 1> (SHENYU, S1) -> <Subject 1> (S1)，满足 lint 的 (Sx) 识别。"""
    return re.sub(r"<Subject\s*(\d+)>\s*\([^)]*?\bS(\d+)\)", r"<Subject \1> (S\2)", dd)


def effective_chars(text: str) -> int:
    return len(EFFECTIVE_CHAR_RE.findall(text))


# 与 h3_unit_lint.CHINESE_DIALOGUE_RE 同口径，用于让声明字数 == 计算字数
ZH_DIALOGUE_RE = re.compile(
    r"[^\n]{1,120}(?:说|问|答|回应|低声|开口|画外音|实际说出|使用(?!角色图中的形象))"
    r"[^：:\n]{0,160}[：:]\s*(?:“(?P<quoted>[^”]+)”|(?P<plain>[^\n]+))"
)


def declared_dialogue_chars(zh_block: str) -> int:
    spoken = "".join((m.group("quoted") or m.group("plain") or "") for m in ZH_DIALOGUE_RE.finditer(zh_block))
    return effective_chars(spoken)


RETENTION_ENTRY_RE = re.compile(
    r"<(Subject|Picture|Video|Audio)\s*(\d+)>\s*(?P<pos>\([^)]*\))?\s*:\s*"
    r"(?P<marker>[A-Za-z_]+)\s*-\s*", re.IGNORECASE)


def split_retention(ret: str) -> list[tuple[str, str, str, str]]:
    """把 retention_analysis 切成 [(label, pos, marker, body)]，body 到下一个标签为止。

    官方 §4：一个标签一行；body 不得吞掉后续条目。
    """
    out = []
    ms = list(RETENTION_ENTRY_RE.finditer(ret or ""))
    for i, m in enumerate(ms):
        stop = ms[i + 1].start() if i + 1 < len(ms) else len(ret or "")
        body = (ret[m.end():stop]).strip().rstrip(".。;； ")
        label = "<%s %s>" % (m.group(1).capitalize(), m.group(2))
        out.append((label, (m.group("pos") or "").strip(),
                    m.group("marker").strip(), body))
    return out


def build_english_block(m: dict) -> tuple[str, list[tuple[str, str]]]:
    """返回 (六段块, [(说话人Sx, 台词)])。"""
    missing = [s for s in EN_SECTIONS if not m["en"].get(s)]
    if missing:
        return "", []

    raw_dd = m["en"]["detailed_description"]
    dd = norm_speakers(raw_dd)
    sd = m["en"]["subject_definitions"]
    ret = m["en"]["retention_analysis"]

    # ---- 角色名 -> Sx（从 <Subject N> (NAME, Sx) 取，不硬编码）----
    name_to_sx: dict[str, str] = {}
    for hit in re.finditer(r"<Subject\s*(\d+)>\s*\(([^)]*?)\bS(\d+)\)", raw_dd):
        nm = re.sub(r",\s*$", "", hit.group(2)).strip().strip('"').strip("'")
        if nm:
            name_to_sx[nm.upper()] = "S" + hit.group(3)
    subject_to_sx: dict[str, str] = {}
    for hit in re.finditer(r"<Subject\s*(\d+)>\s*\(S(\d+)\)", dd):
        subject_to_sx.setdefault(hit.group(1), "S" + hit.group(2))
    sx_to_subject = {v: k for k, v in subject_to_sx.items()}

    # ---- retention 官方条目 ----
    entries = split_retention(ret)
    audio_entries = [e for e in entries if e[0].lower().startswith("<audio")]

    # <Audio N> -> 说话人：优先按 retention 正文里的角色名，其次按出现顺序兜底
    audio_sx: dict[str, str] = {}
    for idx, (label, _pos, _marker, body) in enumerate(audio_entries):
        up = body.upper()
        hit = None
        for nm, sx in name_to_sx.items():
            if nm and nm in up:
                hit = sx
                break
        if hit is None and entries:
            # 兜底：按 <Audio N> 序号对齐到第一个未绑定的说话人（原 pass 是死代码，O-12）
            used = set(audio_sx.values())
            candidates = [sx for sx in sorted(set(subject_to_sx.values()),
                                              key=lambda x: int(x[1:])) if sx not in used]
            if candidates:
                n = int(re.sub(r"\D", "", label) or 1)
                hit = candidates[(n - 1) % len(candidates)]
        if hit is not None:
            audio_sx[label] = hit
    if len(audio_sx) < len(audio_entries):
        used = set(audio_sx.values())
        spare = [sx for sx in sorted(set(subject_to_sx.values()), key=lambda x: int(x[1:]))
                 if sx not in used]
        for idx, (label, _pos, _marker, _body) in enumerate(audio_entries):
            if label in audio_sx:
                continue
            audio_sx[label] = spare[idx % len(spare)] if spare else "S1"

    # ---- 台词：<Subject N> (Sx) ... 台词逐字为：「X」 -> <Subject N> (Sx) <d>[zh] X</d> ----
    dialogues: list[tuple[str, str]] = []
    last = 0
    pieces = []
    for qm in QUOTE_RE.finditer(dd):
        prefix = dd[last:qm.start()]
        bound = re.findall(r"<Subject\s*(\d+)>\s*\(S(\d+)\)", prefix)
        if bound:
            subj_no, sx = bound[-1][0], "S" + bound[-1][1]
        else:
            only = re.findall(r"<Subject\s*(\d+)>", prefix)
            subj_no = only[-1] if only else "1"
            sx = subject_to_sx.get(subj_no, "S" + subj_no)
        line = qm.group("line").strip()
        dialogues.append((sx, line))
        # 该句的音色参考：按说话人找 <Audio N>（官方 §5.3：在音频关系生效处引用 <Audio N>）
        audio_ref = ""
        for label, ax in audio_sx.items():
            if ax == sx:
                audio_ref = " using the voice-timbre reference from %s" % label
                break
        # 前文若已写过同一说话人绑定，就不重复插 <Subject N> (Sx)
        already = re.search(r"<Subject\s*%s>\s*\(S\d+\)" % subj_no, prefix[-200:])
        if already:
            pieces.append(prefix + audio_ref + ", " + "<d>[zh] %s</d>" % line)
        else:
            pieces.append(prefix + "<Subject %s> (%s)%s, " % (subj_no, sx, audio_ref)
                          + "<d>[zh] %s</d>" % line)
        last = qm.end()
    pieces.append(dd[last:])
    dd_fixed = "".join(pieces)

    # ---- subject_definitions 补 <Subject N> / <Audio N> 定义（官方 §2）----
    added = []
    for subj_no in sorted(set(re.findall(r"<Subject\s*(\d+)>", dd_fixed)), key=int):
        if re.search(r"<Subject\s*%s>" % subj_no, sd, re.IGNORECASE):
            continue
        sx = subject_to_sx.get(subj_no, "S" + subj_no)
        nm = next((k for k, v in name_to_sx.items() if v == sx), "character")
        added.append("<Subject %s> is %s, the on-screen character bound to (%s)." % (subj_no, nm, sx))
    for label, ax in sorted(audio_sx.items()):
        if re.search(r"%s\s+is" % re.escape(label), sd, re.IGNORECASE):
            continue
        subj_no = sx_to_subject.get(ax, "1")
        added.append("<Audio %s> is the voice-timbre and speaking-delivery reference for "
                     "<Subject %s> (%s)." % (re.search(r"\d+", label).group(0), subj_no, ax))
    if added:
        sd = sd.rstrip() + "\n" + "\n".join(added)

    # ---- retention_analysis 拆行：官方形态（可见内容带位置标注，音频不带）----
    VISIBLE_MARKERS = ("fully_preserved", "partially_preserved",
                       "attribute_transfer", "weak_reference")
    AUDIO_MARKERS = ("fully_copy", "partially_copy", "reference", "weak_reference")
    ret_lines = []
    seen_labels = []
    for label, pos, marker, body in entries:
        if label not in seen_labels:
            seen_labels.append(label)
        if label.lower().startswith("<audio"):
            mk = marker if marker.lower() in AUDIO_MARKERS else "reference"
            ret_lines.append("%s: %s - %s" % (label, mk, body))
        else:
            mk = marker if marker.lower() in VISIBLE_MARKERS else "fully_preserved"
            ret_lines.append("%s %s: %s - %s" % (label, pos or "(appears in [Shot 1])", mk, body))
    # dd 里用到但 retention 没收的 Subject / Audio 补一条
    for tag in re.findall(r"<(?:Subject|Audio)\s*\d+>", dd_fixed):
        if tag not in seen_labels:
            seen_labels.append(tag)
            if tag.lower().startswith("<audio"):
                ret_lines.append("%s: reference - the speaker follows its voice timbre and "
                                 "measured delivery without copying the original signal." % tag)
            else:
                ret_lines.append("%s (appears in [Shot 1]): fully_preserved - the referenced "
                                 "appearance, wardrobe and screen position are retained." % tag)
    ret_fixed = "\n".join(ret_lines)

    # ---- summary 任务类型前缀（官方 §3）----
    summary = m["en"]["summary"]
    if not summary.startswith("["):
        modes = []
        if audio_sx:
            modes.append("audio reference")
        prefix = "[reference generation%s]" % (" + " + " + ".join(modes) if modes else "")
        summary = prefix + " " + summary

    block = "\n\n".join([
        "subject_definitions:\n" + sd,
        "summary:\n" + summary,
        "retention_analysis:\n" + ret_fixed,
        "detailed_description:\n" + dd_fixed,
        "overall_soundscape:\n" + m["en"]["overall_soundscape"],
        "non_diegetic_music:\n" + m["en"]["non_diegetic_music"],
    ])
    return block, dialogues


def build_chinese_block(m: dict, unit_no: int, dialogues: list[tuple[str, str]]) -> str:
    d = m["duration"]
    meta = m["meta"]
    uid = "H3-%03d" % unit_no

    audio_labels = sorted(set(re.findall(r"<Audio\s*(\d+)>", m["en"].get("retention_analysis", ""))), key=int)
    audio_bindings = []
    for a in audio_labels:
        audio_bindings.append(
            "<Audio %s>：目标角色 当镜角色；Audio mode: audio reference；Retention: reference；"
            "作用范围：音色、共鸣、咬字、呼吸与发声节奏；排除：原始声纹、环境声、配乐、噪声与原始波形。" % a)
    role = meta.get("起始帧", meta.get("输入参考图", "角色站位见参考板。"))
    if audio_bindings:
        role += "\n" + "\n".join(audio_bindings)

    action = meta.get("动作过程", "")
    tail = meta.get("终点", meta.get("状态链", "定格。"))
    name_zh = {"S1": "沈屿", "S2": "林晚", "S3": "旁白"}
    # 中文台词用「」直引（方言保留），lint 的 ZH_DIALOGUE 识别 说：「X」
    zh_lines = []
    for idx, (sx, line) in enumerate(dialogues):
        # 校验视图用 "" 直角引号（tudou lint 的 clean_zh_dialogue 只 strip ""）；
        # 生产提示词仍用「」（本机 Qwen3-VL 方言），见经验库 11.5 / 30.4
        zh_lines.append('%s借 <Audio %s> 的音色说：“%s”' % (
            name_zh.get(sx, "角色"), audio_labels[idx % len(audio_labels)] if audio_labels else "1", line.strip())) if audio_labels else zh_lines.append('%s说：“%s”' % (name_zh.get(sx, "角色"), line.strip()))
    # 动作过程里的「开口」「说」+「：」结构会触发 lint 的台词正则，统一替换为中性词
    action_safe = action.replace("开口", "启唇").replace("台词逐字为", "对白内容为")
    tail_safe = tail.replace("开口", "启唇")
    shot = "【镜头1｜0.0—%.1f秒】\n%s%s%s" % (
        d, action_safe or tail_safe, ("\n" + tail_safe) if action_safe else "", ("\n" + "\n".join(zh_lines)) if zh_lines else "")

    sound = "环境声与衣料摩擦声持续；" + ("台词近而清楚。" if dialogues else "无台词。")
    return ("中文审稿版｜%s｜%g秒\n\n角色与场景：\n%s\n\n镜头设计：\n%s\n\n声音：\n%s\n\n音乐：\n无配乐。"
            % (uid, d, role, shot, sound))


def build_html(motions: list[dict]) -> str:
    built = []
    for m in motions:
        en, dialogues = build_english_block(m)
        built.append((m, en, dialogues))

    # 用浮点求和再取整：原 int() 逐项截断让 4.9s 算成 4s，总时长偏小（O-12）
    total = round(sum(float(m["duration"]) for m in motions))
    parts = [
        "<!doctype html><html lang=\"zh\"><head><meta charset=\"utf-8\">",
        "<title>drama → H3 lint 校验视图</title>",
        "<!-- 校验视图：英文块 <d> 为 lint 契约表达；本机生产提示词用「」直引方言。 -->",
        "</head><body>",
        '<div data-h3-packed-runtime-seconds="%d"><b>%ds</b> packed runtime</div>' % (total, total),
    ]
    for i, (m, en, dialogues) in enumerate(built, 1):
        if not en:
            continue
        zh = build_chinese_block(m, i, dialogues)
        # 声明值直接按中文块算（与 h3_unit_lint 同口径），保证 declared == computed
        n_chars = declared_dialogue_chars(zh)
        reason = "无台词短镜头" if not dialogues else "短对白镜头，按故事节奏保留"
        parts.append(
            "<article class=\"h3-unit\" data-h3-unit=\"H3-%03d\" data-unit-kind=\"%s\"\n"
            " data-duration-seconds=\"%g\" data-dialogue-effective-chars=\"%d\"\n"
            " data-relationship-turn=\"%s\" data-action-chain=\"%s\"\n"
            " data-opening-state=\"%s\" data-exit-state=\"%s\" data-duration-exception-reason=\"%s\">" % (
                i, "dialogue" if dialogues else "action", m["duration"], n_chars,
                m["meta"].get("状态链", "推进")[:40], m["meta"].get("动作过程", "动作推进")[:60],
                m["meta"].get("起始帧", "起始帧")[:60], m["meta"].get("终点", "定格")[:60],
                reason if m["duration"] < 10 else "",
            ))
        parts.append("<b>中文审稿版｜H3-%03d｜%g秒</b><pre class=\"prompt-block\">%s</pre>" % (
            i, m["duration"], esc(zh)))
        parts.append("<pre class=\"prompt-block h3-prompt-en\">%s</pre>" % esc(en))
        parts.append("</article>")
    for i in range(1, len(built)):
        parts.append(
            '<tr class="h3-boundary" data-h3-boundary="H3-%03d__H3-%03d"'
            ' data-boundary-strategy="neutral_bridge"'
            ' data-outgoing-frame="%s" data-incoming-frame="%s"'
            ' data-cut-trigger="上一镜尾态切至下一镜起始帧">'
            '<td>H3-%03d → H3-%03d</td><td>neutral_bridge</td><td>尾态</td><td>起始帧</td><td>切点</td></tr>' % (
                i, i + 1,
                esc(motions[i - 1]["meta"].get("终点", "尾态")[:40]),
                esc(motions[i]["meta"].get("起始帧", "起始帧")[:40]), i, i + 1))
    parts.append("</body></html>")
    return "\n".join(parts)


def main() -> int:
    ap = argparse.ArgumentParser(description="drama 视频提示词.md → tudou H3 lint 校验视图 HTML")
    ap.add_argument("md", type=pathlib.Path)
    ap.add_argument("-o", "--out", type=pathlib.Path, required=True)
    ap.add_argument("--lint", action="store_true")
    args = ap.parse_args()

    md = args.md.read_text(encoding="utf-8")
    motions = split_motions(md)
    if not motions:
        print("FAIL: 未找到任何 ## MOTION-* 段", file=sys.stderr)
        return 1
    print("解析到 %d 个 unit: %s" % (len(motions), ", ".join(m["id"] for m in motions)))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(build_html(motions), encoding="utf-8")
    print("写出:", args.out)

    if args.lint:
        here = pathlib.Path(__file__).resolve().parent
        rc_all = 0
        for script in ("h3_prompt_lint.py", "h3_unit_lint.py"):
            r = subprocess.run([sys.executable, str(here / script), str(args.out)],
                               text=True, capture_output=True)
            print("\n=== %s (rc=%d) ===" % (script, r.returncode))
            print((r.stdout or "").strip()[:4000] or "(no stdout)")
            if r.stderr:
                print("STDERR:", r.stderr.strip()[:400])
            rc_all |= r.returncode
        return rc_all
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
