#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
电影运镜合理性体检：检查分镜的运镜设计是否**像电影**，而不只是"落地了没有"。

背景：
  现有 check_camera_landing.py 查的是「诊断里写的运镜有没有落进提示词」——
  那是**落地**检查（二元：推/固定，对或不��）。
  本脚本查的是另一层：**这套运镜设计本身合不合电影语言**。

四个维度（均为实测返工根因，不是审美偏好）：

  1. 景别单调度：连续多镜同一景别 → 报。
     电影靠景别跳切制造节奏；5 镜全是"全身中景"= 5 个一样的画面，
     观众没有视觉落点。且「全身入镜」与「特写级落点」自相矛盾
     （如"两指夹住剑锋"在全身中景里根本看不清）。

  1b. 缺特写落点：全片无任何近景/特写 → 报。
     电影的高潮必须有一个"拍得清楚"的落点镜。
     本链路有「全身入镜、露脚踩地」硬约束，全片景别天然偏 FS，
     所以正解是**另起一镜特写插入镜**（加一镜，不改现有镜），
     而不是把现有镜裁成特写（那会违反硬约束）。
     若全片已有焦点转移承担注意力落点，降级为提醒——
     但焦点转移是**同一镜内**的浅景深变化，不能替代景别跳切。

  2. 运镜种类：全片只用了 1–2 种运镜 → 报。
     真实的电影运镜词汇：推(push)/拉(pull)/摇(pan)/移(truck)/
     升(crane)/跟(tracking)/变焦(zoom)/手持(handheld)/固定(static)。
     全片一种 = 视频广告，不是电影。

  3. 焦点转移落地：分镜诊断里写了「焦点：A → B」但提示词里没有
     rack focus / focus shift → 报。
     焦点转移是**最省成本的电影感**手法：不用切镜，观众的注意力
     就能被导演牵着走。写了不落地 = 白设计。

  4. 负面运镜：镜头运动方向与画面内容相悖 → 报。
     例：人物「没入山口」「离场」配「缓推」= 越推越近，跟"走远"打架；
     「背对镜头走远」配推 = 观众想看他走远，镜头却往他脸上怼。

降级开关：
  `--allow-single-size` 把**创作决策类**维度降级为提醒不阻断：
    维度 1「全片同一景别」与 1b「缺特写落点」。
  `--allow-negative-move` 降级维度 4「负面运镜」。
  **焦点转移落地率**是可自动判定的硬项，**任何开关都不能豁免**。
  **一镜景别都解析不出来**属解析失败（非创作决策），**始终阻断**——
  否则工具会「什么都没查到」却报 OK，给出虚假安全感。

用法：
  python check_camera_craft.py 分镜/分镜.md 分镜/视频提示词.md
  python check_camera_craft.py 分镜/分镜.md 分镜/视频提示词.md --strict

退出码：0 = 无冲突（可有提醒）；1 = 有电影语言层面的冲突。
"""
import os
import re
import sys
import argparse
from collections import Counter

SHOT_HEAD = re.compile(r"^##\s+(SHOT-[^\s]+)", re.M)
MOTION_HEAD = re.compile(r"^##\s+(MOTION-[^\s]+)", re.M)
DIAG_START = "【导演运镜诊断"

# ---------------------------------------------------------------- 运镜词汇

#: 诊断层与提示词层的运镜关键词 → 归一化运镜类型
CAMERA_MOVES: tuple[tuple[str, str], ...] = (
    # 推
    ("缓推", "PUSH"), ("极缓推", "PUSH"), ("缓慢推", "PUSH"),
    ("推轨", "PUSH"), ("推近", "PUSH"), ("推进", "PUSH"),
    ("slow push", "PUSH"), ("gentle push", "PUSH"), ("very slow push", "PUSH"),
    ("dolly in", "PUSH"), ("push in", "PUSH"), ("pushes in", "PUSH"),
    # 拉
    ("缓拉", "PULL"), ("拉远", "PULL"), ("后退", "PULL"), ("拉开", "PULL"),
    ("pull back", "PULL"), ("pull out", "PULL"), ("dolly out", "PULL"),
    # 摇
    ("摇镜", "PAN"), ("摇摄", "PAN"), ("横摇", "PAN"), ("摇", "PAN"),
    ("pan ", "PAN"), ("pan.", "PAN"),
    # 移
    ("横移", "TRUCK"), ("平移", "TRUCK"), ("侧移", "TRUCK"), ("移镜", "TRUCK"),
    ("truck", "TRUCK"), ("lateral move", "TRUCK"),
    # 升 / 降
    ("升镜", "CRANE"), ("升起", "CRANE"), ("下降", "CRANE"), ("俯拍升", "CRANE"),
    ("crane", "CRANE"), ("boom", "CRANE"),
    # 跟
    ("跟拍", "TRACK"), ("跟随", "TRACK"), ("跟镜", "TRACK"),
    ("tracking", "TRACK"), ("follows", "TRACK"),
    # 变焦
    ("变焦", "ZOOM"), ("zoom", "ZOOM"),
    # 手持
    ("手持", "HANDHELD"), ("晃动", "HANDHELD"), ("handheld", "HANDHELD"),
)

#: 固定类（"没有运动"本身也是一种运镜选择）
FIXED_WORDS = ("机位锁死", "相机固定", "固定机位", "彻底固定", "固定中景",
               "locked", "static shot", "camera fixed", "no push",
               "does not move", "camera holds", "holds a static")

# ---------------------------------------------------------------- 景别

#: 分镜景别行 → 归一化景别（由近到远）
#:
#: **顺序即优先级，长词在前**——「全身中景」必须先于「中景」命中，
#: 否则「全身中景」会被判成 MS，掩盖"景别零变化"的问题。
#: 同理「中近景」先于「近景」，「大远景」先于「远景」。
#:
#: **「近景」(NC) 是独立景别，不可与「中近景」(MCU) 合并**：
#: 合并会让「从近景升到中近景」这种层级变化被漏检，
#: 且**用「近景」落点的项目会被误判成「全片无任何近景/特写」**
#: （因为「近景」匹配不到任何词 → 解析成空 → 不算落点）。
#: r2v 侧的回归测试曾抓出同类缺陷（当时把「近景」也归 MCU），
#: 此处保持两套词表口径一致。
SHOT_SIZES: tuple[tuple[str, str], ...] = (
    ("大特写", "ECU"), ("大远景", "ELS"),
    ("特写", "CU"), ("面部", "CU"),
    ("中近景", "MCU"), ("胸部以上", "MCU"), ("腰部以上", "MCU"),
    ("近景", "NC"),
    ("全身中景", "FS"), ("全身景", "FS"), ("全身", "FS"),
    ("中全景", "MS"),
    ("中景", "MS"),
    ("全景", "FS"), ("远景", "LS"),
)

#: 可作「视觉落点」的近景档（高潮镜能拍清楚的范围）
#:
#: 含 NC（近景）——否则用「近景」落点的项目会被误报。
CLOSE_SIZES = {"ECU", "CU", "NC", "MCU"}

#: 提示词层的景别线索
SIZE_PROMPT = (
    ("extreme close-up", "CU"), ("close-up", "CU"), ("close up", "CU"),
    ("medium close-up", "MCU"), ("waist-up", "MCU"), ("chest-up", "MCU"),
    ("medium shot", "MS"), ("medium framing", "MS"),
    ("full-body", "FS"), ("full body", "FS"), ("wide shot", "LS"),
    ("long shot", "LS"), ("wide framing", "LS"),
)

# ---------------------------------------------------------------- 焦点

#: 诊断层「焦点：A → B」
FOCUS_LINE = re.compile(r"[-*]\s*焦点\s*[：:]\s*(.+)")
#: 提示词层的焦点转移
FOCUS_PROMPT = re.compile(
    r"rack focus|focus (?:shift|pull|moves|travels|racks)|"
    r"the focus (?:shifts|pulls|moves|racks)|"
    r"brings .* into focus|into focus", re.I)


def blocks_from(text: str, head_re) -> list[tuple[str, str]]:
    matches = list(head_re.finditer(text))
    out = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        out.append((m.group(1), text[m.start():end]))
    return out


def shot_key(shot_id: str) -> str:
    """把 SHOT-/MOTION- 头归一成可对齐的键。

    两边编号体系可能不同：
        分镜    SHOT-S001        → 尾号 001
        提示词  MOTION-DFBZJ-001 → 尾号 001
    所以取**尾部数字**对齐，比取前缀可靠（项目代号可以任意，
    但同一次生产的镜号尾数一定一致）。

    v2（2026-11-30）：支持**插入镜的字母后缀**（S003B / MOTION-DFBZJ-003B）。
    原实现只取尾部数字 → S003B 匹配不到数字、DFBZJ-003B 匹配到 "003"，
    两边键分别是 "S003B" 与 "3"，**配不上** → 插入镜被当成"没有提示词"，
    焦点落地率被误判（实测 83%，实为 100%）。

    规则：取尾部「数字 + 可选字母」整体。
        S003    → 3      DFBZJ-003  → 3
        S003B   → 3B     DFBZJ-003B → 3B
    字母后缀保留，因为它正是"插入镜"的标识——必须与普通镜区分开。
    """
    s = shot_id.strip()
    for pre in ("SHOT-", "MOTION-"):
        if s.startswith(pre):
            s = s[len(pre):]
            break
    # 剥掉项目代号：DFBZJ-003B → 003B（取最后一个「数字+字母」段）
    m = re.search(r"(\d+)([A-Za-z]*)\s*$", s)
    if m:
        num = m.group(1).lstrip("0") or "0"
        return num + m.group(2).upper()
    return s


def diagnosis_of(shot_block: str) -> str:
    """取该镜的【导演运镜诊断】段全文。

    v2 修正（2026-11-30）：诊断段必须**在下一个二级标题处截断**。
    原实现直接 `return shot_block[i:]` → **末镜**（S005）的诊断段会把
    其后的「全场情绪曲线诊断」「审片清单」等整章吞进来。

    后果实测：末镜即使把运镜意图从「缓推」改成「固定机位」，
    后面章节里残留的一句「缓推极慢」仍会把这一镜判成 PUSH——
    **改对了却仍报错**，门禁失去意义（与 §17.7 缺陷 37 同类：
    工具因为文本边界取错而给出与事实相反的结论）。

    与 check_camera_landing.py 的 diagnosis_of 保持同一套边界规则。
    """
    i = shot_block.find(DIAG_START)
    if i < 0:
        return ""
    rest = shot_block[i:]
    m = re.search(r"^##\s+", rest, re.M)
    return rest[:m.start()] if m else rest


#: 「推进/推近」等多义词——中文里可指镜头推进，也可指情节推进。
#:
#: 实测 r2v 的 EP001 S004 诊断原文：
#:
#:     固定：坏掉的灯母题镜（85mm 特写→近景），机位锁死，仅靠灯灭与按两次开关**推进**；
#:
#: 这里「推进」指情节推进（按开关推进），但被 PUSH 词表命中，
#: 而 FIXED 词表同时命中「机位锁死」，旧实现先扫 PUSH → 固定机位镜误判成推镜。
#:
#: 处理办法：**这些多义词只在同段没有 FIXED 命中时才作为 PUSH 证据**。
#: 「机位锁死 / 相机固定」是明确的机位声明，权威性高于多义动词；
#: 但若诊断里同时有明确的推镜词（缓推 / slow push / 推轨…），
#: 则以明确词为准——因为那可能是**在引用旧提示词的问题**
#: （如 r2v S002：「原设计写固定但诊断判定应缓推…提示词此前 camera locked 属运镜未落地」），
#: 此时 FIXED 命中的是被批评的旧文本，不是本镜意图。
#:
#: 歧义无法完全自动化消解，交 `check_camera_landing` 报「需人工消歧」。
AMBIGUOUS_PUSH_WORDS = ("推进", "推近")

#: 明确的推镜词（不含多义词）——命中即认为本镜要推
# v3（2026-12-09）：按**运镜 token** 过滤，而非词面歧义——
# 旧实现把「缓拉」（token=PULL）、「手持」（token=HANDHELD）也收进显式推词，
# 导致：①门禁自己建议的离场 remedy「缓拉」会触发自己的「离场配缓推」违规；
# ②任何诊断提到「手持轻晃」的固定镜都被判成推镜（实测 EP001 S026/S035）。
EXPLICIT_PUSH_WORDS = tuple(
    kw for kw, token in CAMERA_MOVES
    if kw not in AMBIGUOUS_PUSH_WORDS and token == "PUSH"
)


def moves_in(text: str) -> set[str]:
    """文本里出现的运镜类型集合（归一化）。

    **FIXED 与 PUSH 的优先级规则**（2026-11-30 修）：

    1. 命中明确 FIXED 词（机位锁死/相机固定/locked/static shot…）
       且**没有**明确 PUSH 词 → STATIC。
       这修掉了 r2v EP001 S004 的误判：诊断写「机位锁死…按两次开关推进」，
       「推进」是多义词（情节推进），旧实现先扫 PUSH 词表 → 把固定镜判成推镜。

    2. 同时命中明确 FIXED 与明确 PUSH → 以明确 PUSH 为准。
       因为 FIXED 命中可能是在**引用旧提示词的问题**
       （r2v S002：「原设计写固定但诊断判定应缓推…提示词此前 camera locked 属运镜未落地」），
       此时本镜意图是推。这种真歧义交 `check_camera_landing` 报「需人工消歧」。
    """
    if not text:
        return set()
    low = text.lower()

    has_fixed = any(w in low for w in FIXED_WORDS)
    explicit_push = [kw for kw in EXPLICIT_PUSH_WORDS if kw.lower() in low]

    if explicit_push:
        return {"PUSH"}
    if has_fixed:
        return {"STATIC"}

    # 只有多义词命中（PUSH 词表有命中但全是多义词）
    found = set()
    for kw, token in CAMERA_MOVES:
        if kw.lower() in low:
            found.add(token)
    if not found:
        found.add("STATIC")
    return found


def size_in_diag(text: str) -> str:
    """从分镜的「景别：」行取归一化景别。"""
    if not text:
        return ""
    m = re.search(r"[-*]\s*景别\s*[：:]\s*(.+)", text)
    seg = m.group(1) if m else text
    for kw, token in SHOT_SIZES:
        if kw in seg:
            return token
    return ""


def size_in_prompt(text: str) -> str:
    if not text:
        return ""
    for kw, token in SIZE_PROMPT:
        if kw.lower() in text.lower():
            return token
    return ""


def main() -> int:
    ap = argparse.ArgumentParser(description="电影运镜合理性体检")
    ap.add_argument("storyboard", help="分镜.md 路径")
    ap.add_argument("prompts", help="视频提示词.md 路径")
    ap.add_argument("--strict", action="store_true", help="提醒也当失败")
    ap.add_argument("--allow-single-size", action="store_true",
                    help="创作决策类维度只提醒不阻断"
                         "（全片同一景别 + 缺特写落点；"
                         "工程上常有「全身入镜露脚」硬约束，"
                         "景别变化需靠切镜而非裁切，须人工裁决）")
    ap.add_argument("--allow-negative-move", action="store_true",
                    help="豁免「负面运镜」（离场配缓推等创作决策，须人工裁决）")
    args = ap.parse_args()

    for p in (args.storyboard, args.prompts):
        if not os.path.isfile(p):
            print("[ERROR] 文件不存在：%s" % p, file=sys.stderr)
            return 2

    with open(args.storyboard, encoding="utf-8") as f:
        sb = f.read()
    with open(args.prompts, encoding="utf-8") as f:
        pr = f.read()

    shot_blocks = {shot_key(k): v for k, v in blocks_from(sb, SHOT_HEAD)}
    motion_blocks = {shot_key(k): v for k, v in blocks_from(pr, MOTION_HEAD)}

    errors: list[str] = []
    warns: list[str] = []

    # ---------------------------------------------------------- 逐镜体检
    print("=" * 76)
    print("电影运镜合理性体检")
    print("=" * 76)
    print("%-14s %-10s %-10s %-8s %-10s %s" % (
        "SHOT", "运镜", "景别", "焦点", "提示词焦点", "状态"))
    print("-" * 76)

    all_moves: list[str] = []
    all_sizes: list[str] = []

    for sid, sblk in shot_blocks.items():
        diag = diagnosis_of(sblk)
        mblk = motion_blocks.get(sid, "")
        prompt_text = mblk

        # 运镜（诊断层优先，落到提示词层核对）
        d_moves = moves_in(diag)
        p_moves = moves_in(prompt_text)
        move_token = ""
        for pref in ("PUSH", "PULL", "PAN", "TRUCK", "CRANE", "TRACK",
                     "ZOOM", "HANDHELD", "STATIC"):
            if pref in d_moves:
                move_token = pref
                break
        if not move_token and p_moves:
            move_token = sorted(p_moves)[0]
        all_moves.append(move_token)

        # 景别
        size = size_in_diag(sblk) or size_in_prompt(prompt_text)
        all_sizes.append(size)

        # 焦点：诊断里写了没？提示词里落地没？
        fm = FOCUS_LINE.search(diag)
        has_focus_design = bool(fm and "→" in fm.group(1))
        has_focus_prompt = bool(FOCUS_PROMPT.search(prompt_text))
        focus_state = "—" if not has_focus_design else ("已落地" if has_focus_prompt else "未落地")

        state = "OK"
        if has_focus_design and not has_focus_prompt:
            state = "焦点未落地"
            warns.append(
                f"{sid}: 分镜设计了焦点转移（{fm.group(1).strip()[:30]}）"
                f"但提示词里没有 rack focus / focus shift —— "
                f"导演设计白费，观众注意力不会被牵着走"
            )
        if d_moves and p_moves and d_moves != p_moves and "STATIC" not in d_moves:
            # 诊断说要推，提示词没推 → 落地问题，交给 check_camera_landing
            pass

        print("%-14s %-10s %-10s %-8s %-10s %s" % (
            sid, move_token or "-", size or "-",
            "有" if has_focus_design else "-",
            "有" if has_focus_prompt else "-",
            state))

    # ---------------------------------------------------------- 全片体检
    print()
    print("-" * 76)
    print("【全片维度】")

    # 1) 景别单调
    size_seq = [s for s in all_sizes if s]

    # 前置：一镜景别都解析不出来 → 四个景别维度会全部跳过，
    # 工具「什么都没查到」却报 PASS（缺陷 37 那一类假安全感）。
    # **解析失败 ≠ 没问题**，必须阻断。
    if shot_blocks and not size_seq:
        errors.append(
            f"全片 {len(shot_blocks)} 镜都没解析出景别"
            f"（分镜「景别：」行与提示词层均无景别线索），"
            f"无法检查景别阶梯——请补「- 景别：」字段"
        )

    if size_seq:
        runs = 1
        max_run = 1
        for a, b in zip(size_seq, size_seq[1:]):
            runs = runs + 1 if a == b else 1
            max_run = max(max_run, runs)
        counts = Counter(size_seq)
        print("  景别序列: %s" % " → ".join(size_seq))
        if len(counts) == 1 and len(size_seq) >= 3:
            msg = (
                f"全片 {len(size_seq)} 镜全是同一景别（{list(counts)[0]}）——"
                f"景别零变化 = 观众没有视觉落点；"
                f"真实电影靠景别跳切制造节奏，至少要有 2–3 种景别交替"
            )
            (warns if args.allow_single_size else errors).append(msg)
        elif max_run >= 3:
            warns.append(
                f"连续 {max_run} 镜同一景别（{size_seq}）——"
                f"建议插入一镜不同景别做节奏断开"
            )

    # 1b) 缺特写落点
    #
    # 电影的高潮必须有一个「拍得清楚」的落点镜（近景/特写）。
    # 全片只有远景/中景 → 高潮处观众看不清细节，情绪无处附着。
    #
    # **fl2v 的特殊性**：本链路有「全身入镜、露脚踩地」硬约束，
    # 全片景别天然偏 FS。所以这个检查**不是**在要求"把现有镜裁成特写"
    # （那会违反硬约束），而是在提示：**需要另起一镜特写插入镜**
    # ——即"加一镜，不改现有镜"。
    #
    # 与「焦点转移」的关系：焦点转移是**同一镜内**用浅景深换注意力，
    # 是最省成本的替代方案，但它**不能替代景别变化**——
    # 全身中景里"两指夹住剑锋"仍然看不清。所以：
    #   有特写落点            → 通过
    #   无特写但有焦点转移落点 → 提醒（焦点承担了落点，但景别仍平）
    #   无特写也无焦点转移     → 报错（高潮真的无处落地）
    if size_seq:
        close_hits = [s for s in size_seq if s in CLOSE_SIZES]
        if not close_hits:
            # 该片是否有焦点转移落点（焦点转移是同镜内的注意力落点）
            focus_designed = 0
            for sid, sblk in shot_blocks.items():
                fm = FOCUS_LINE.search(diagnosis_of(sblk))
                if fm and "→" in fm.group(1):
                    focus_designed += 1
            if focus_designed:
                warns.append(
                    f"全片无任何近景/特写（{'/'.join(sorted(set(size_seq)))}）——"
                    f"高潮没有景别落点。已有 {focus_designed} 镜用焦点转移承担注意力落点，"
                    f"但焦点转移是**同一镜内**的浅景深变化，"
                    f"不能替代景别跳切（全身景里细节仍看不清）；"
                    f"建议另起一镜特写插入镜（加一镜，不改现有镜）"
                )
            else:
                msg = (
                    f"全片无任何近景/特写（{'/'.join(sorted(set(size_seq)))}）——"
                    f"高潮没有落点：既无特写景别，也无焦点转移，"
                    f"观众在情绪最高点看不清任何细节。"
                    f"本链路有「全身入镜、露脚踩地」硬约束，"
                    f"正解是**另起一镜特写插入镜**（加一镜，不改现有镜）"
                )
                (warns if args.allow_single_size else errors).append(msg)

    # 2) 运镜种类
    mv_counts = Counter([m for m in all_moves if m])
    if mv_counts:
        print("  运镜分布: %s" % dict(mv_counts))
        if len(mv_counts) == 1 and len(all_moves) >= 3:
            errors.append(
                f"全片只用了 1 种运镜（{list(mv_counts)[0]}）——"
                f"单一运镜看起来像视频广告；"
                f"电影运镜词汇至少要有推/拉/摇/移/跟/固定中的 3 种"
            )
        elif len(mv_counts) == 2 and len(all_moves) >= 5:
            warns.append(
                f"全片只用了 2 种运镜（{list(mv_counts)}）——"
                f"建议加入一次「摇」或「移」打破单调"
            )

    # 3) 焦点落地率
    focus_total = 0
    focus_ok = 0
    for sid, sblk in shot_blocks.items():
        diag = diagnosis_of(sblk)
        fm = FOCUS_LINE.search(diag)
        if fm and "→" in fm.group(1):
            focus_total += 1
            if FOCUS_PROMPT.search(motion_blocks.get(sid, "")):
                focus_ok += 1
    if focus_total:
        rate = focus_ok / focus_total
        print("  焦点转移: 设计 %d 镜，落地 %d 镜（%.0f%%）" % (focus_total, focus_ok, rate * 100))
        if focus_ok < focus_total:
            errors.append(
                f"焦点转移落地率 {focus_ok}/{focus_total}——"
                f"分镜设计的焦点必须在提示词里写明（rack focus / focus shifts from X to Y），"
                f"否则镜头语言只剩机位运动，观众注意力无处安放"
            )

    # 4) 负面运镜：运动方向与内容相悖
    for sid, sblk in shot_blocks.items():
        blk = sblk
        diag = diagnosis_of(blk)
        mv = moves_in(diag)
        if "PUSH" not in mv:
            continue
        # 内容在"离场/走远/没入" → 推与之相悖
        # v3（2026-12-09）：扫描范围从整镜块收窄到诊断段——镜块边界只认 SHOT- 头，
        # 末镜会吸收其后的边界台账/全场诊断段，尾部离场词会误报缓推冲突（实测 EP001 S035）。
        if re.search(r"没入|走远|离场|远去|远山|背影.*走|走进", diag):
            msg = (
                f"{sid}: 内容是「离场/走远」却配了**缓推**——"
                f"镜头往里推，人物在画面里变大，与「走远、变小、消失」相悖；"
                f"离场镜宜用固定机位或缓拉（pull back），让负空间吞掉人物"
            )
            (warns if args.allow_negative_move else errors).append(msg)

    # ---------------------------------------------------------- 汇总
    print()
    print("=" * 76)
    if errors:
        print("=== FAIL %d 项 ===" % len(errors))
        for e in errors:
            print("  - %s" % e)
    else:
        print("=== PASS：无电影语言层面的冲突 ===")
    if warns:
        print("  （提醒 %d 项）" % len(warns))
        for w in warns:
            print("  · %s" % w)
    print("=" * 76)

    return 1 if errors or (args.strict and warns) else 0


if __name__ == "__main__":
    sys.exit(main())
