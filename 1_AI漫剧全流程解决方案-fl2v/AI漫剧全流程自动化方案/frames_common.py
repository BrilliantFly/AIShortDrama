#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
frames_common.py — 前半段「逐镜漫画格」出帧脚本的共享层

被两个前端复用：
  * frames_from_shotlist_comfy.py  (默认：本地 ComfyUI /prompt，三阶段)
  * frames_from_shotlist.py        (备选：火山方舟 Seedream /images/generations)

职责（不碰 H3 装配层）：
  1. 读同一份 shotlist.csv（直接复用 csv_to_timeline.load_rows，保证 19 字段契约唯一真源）
  2. 四段重组出图 prompt（drama 冻结关键帧 + C 身份块 + 全片画风句 + 约束）
  3. 相对 input/ 根的路径契约校验（复用装配器的 PATH_CONTRACT / check_path_contract）
  4. 每镜路径推导、三阶段 seed、frame_key 回填、归档 manifest

重要边界
--------
* drama 的「### 冻结关键帧提示词」与 C/S/P 编号块**不在 shotlist.csv 里**（CSV 装的是 H3
  六段式视频 prompt）。因此四段重组所需材料由 --inputs 指向的 JSON 提供，脚本绝不从
  detailed_description 臆造起始帧——那是动作结果，画进 <Picture 1> 会毁掉整镜。
  用 --emit-inputs-template 生成待填模板。
* N5 只回填 frame_key；三张板、音色、六段式由 N4/N6/drama 负责，脚本不越界改这些列。
* 默认本地 ComfyUI 路线里，底图与 Pass 1 中间帧是内部产物，落 work/，不进 frames/、不挂 H3。
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

# 路径契约与 CSV 读取直接复用后半段装配器，避免两处口径漂移
from csv_to_timeline import (  # noqa: E402
    PATH_CONTRACT,
    check_path_contract,
    load_rows as load_shotlist_rows,
)
from blocking import (  # noqa: E402
    blocking_to_english,
    parse_blocking,
    subject_definitions_map,
    subject_is_character,
)

BASE = Path(__file__).resolve().parent
DEFAULT_CSV = BASE / "shotlist_vibe_template.csv"
DEFAULT_MANIFEST = BASE / "out" / "frames_manifest.jsonl"

DEFAULT_CONSTRAINTS = (
    "16:9 landscape; no speech bubbles, no subtitles, no text, no logo, "
    "no panel lines, no watermark; no extra persons"
)
# 站位段（2026-11-30 新增）：出图 prompt 必须写死「谁在画面左、谁在画面右」。
# 旧版把这条塞进全片通用约束（"if two characters share the frame they face
# each other left and right, never side by side"），只约束**相对朝向**、不指定
# **谁左谁右** → 模型每镜自由决定 → 跨镜左右跳变，正是"站位经常不对"的根因。
# 现在改为：通用约束只管"别并排"，具体左右由 [2 站位] 段逐镜声明。
BLOCKING_CONSTRAINTS = (
    "The two characters must occupy exactly the screen sides stated in the "
    "blocking line above; never swap left and right, never overlap, never "
    "stand side by side"
)
# v2 修正（2026-11-30 第三轮排查）：**单人镜不能用双人的约束句**。
#
# 上面那句写死了 "The two characters"——落到单人物镜的 prompt 里，
# 模型看到"两个角色"就可能凭空补出第二个人，或把本该居中的单人
# 挪成并肩站位。症状正是「多人物场景切换到单人物场景」时画面里
# 冒出多余人物 / 人物相对场景的位置方向乱变。
#
# 单人镜另配一句：只锁"这个人站在哪、朝哪、贴着哪个地标"，
# 明确禁止画面里出现第二个人。
BLOCKING_CONSTRAINTS_SOLO = (
    "This shot contains exactly one character, who must stay at the screen "
    "position and depth stated in the blocking line above; do not add any "
    "second person, no background figure, no reflection of another character"
)
# v2（2026-11-30 第二轮）：朝向 + 场景地标约束。
#
# 症状：多人物场景切换到单人物场景时，人物相对场景的位置、方向也会变。
# 根因：契约只写了"谁左谁右"，没有写"面朝哪"和"站在场景的哪个固定物旁"，
#       且单人镜一度豁免契约 → 切镜时模型无据可依。
#
# 这两句把 v2 的两个新维度也钉进像素：
#   · 方向锁定：不得背对/转向，与上面声明的 facing 一致
#   · 位置锁定：人物必须留在上面声明的场景地标旁，不得挪到场景别处
BLOCKING_DIRECTION_CONSTRAINT = (
    "Keep every character's facing direction exactly as stated in the "
    "blocking line above; do not turn them around, do not show them from "
    "the opposite side"
)
BLOCKING_ANCHOR_CONSTRAINT = (
    "Keep every character beside the scene landmark stated in the blocking "
    "line above; do not relocate them elsewhere in the scene"
)
DEFAULT_EDIT1 = (
    "Preserve exactly the opening composition, subject placement and light "
    "direction of image_1. Lock the character identity, face shape, hairstyle "
    "and costume from image_2 (character sheet). Lock the space, depth and "
    "window order from image_3 (scene plate). Keep every character on the "
    "same screen side as in image_1; never swap left and right. Do not change "
    "camera angle or pose; add no motion, no text."
)
DEFAULT_EDIT2 = (
    "Keep identity and composition from image_1, including the exact screen "
    "side of each character. Match the outfit details and the two-person "
    "standing positions from image_2 (costume pair board). "
    "No text, no speech bubbles, no extra persons."
)

# 出图工具不认的 H3 / drama 语义标签（操作卡 Step 2 验收）
H3_LABELS = re.compile(
    r"<Picture\s*\d+>|<Subject\s*\d+>|<Audio\s*\d+>|REF-[A-Z0-9\-]+|"
    r"顺序\s*[：:]|视觉依据\s*[：:]|用途\s*[：:]"
)

# 契约里的角色标识 → 出图侧名字。
#
# v2 新增场景：站位契约的 blocking 列里，角色名常写成 `<Subject N>`
# （那是 **H3 侧**的标签，出图工具不认——H3_LABELS 会拦下）。
# 但 blocking 是从分镜/CSV 抄来的，不能在契约层强制改名（会破坏与
# subject_definitions、门禁、跨镜继承的对齐）。
#
# 折中：**出图这一层做一次翻译**——把 `<Subject N>` 换成该镜 subject_definitions
# 里对应的**描述短语**（如 "the qin player"），出图模型能理解，且仍逐镜可核。
# 换不到时退化为 "Subject 1" 这种无尖括号的写法（不含 H3 标签，不会被拦）。
#
# v2 修正：Subject 解析统一走 blocking.subject_definitions_map —— 旧版在本文件
# 另存了一份正则，只排除了半角 ";"，遇真实数据里的**全角「；」**就会把
# `<Subject 2>` 的描述吞进 `<Subject 1>` → 该 Subject 整个消失 →
# 出图 prompt 残留 "Subject 2"（模型不知道那是谁，站位语义直接丢失）。


def _subject_display_names(row: dict) -> dict[str, str]:
    """<Subject N> → 出图侧可读的名字（只取**人物** Subject）。

    场景/道具/参考板不是人物，绝不能翻译成 "the corridor stands at ..." ——
    那会让模型把场景当成一个角色来摆位。
    非人物 Subject 一律降级为中性写法 "the <描述>"（去掉 H3 尖括号即可）。
    """
    out: dict[str, str] = {}
    for idx, raw_desc in subject_definitions_map(row).items():
        desc = raw_desc.strip()
        # 描述里常带 "as shown in <Picture 2>" 之类从句，取第一个名词短语
        desc = re.split(r"\s+(?:as shown|in <Picture|whose|with)\b", desc)[0].strip()
        if not desc:
            continue
        tag = f"<Subject {idx}>"
        if subject_is_character(desc):
            out[tag] = desc
        else:
            # 非人物：标成中性短语，出图 prompt 里只作场景/道具，不参与"站位"。
            # 描述本身常已带冠词（"the third-floor corridor"），再拼 "the "
            # 会得到 "the the third-floor corridor" → 去掉重复冠词。
            low = desc.lower()
            neutral = desc if low.startswith(("the ", "a ", "an ")) else f"the {desc}"
            out[tag] = neutral
    return out


def _localize_blocking_names(blocking_text: str, row: dict) -> str:
    """把契约里的 `<Subject N>` 换成出图侧可读的名字。"""
    if not blocking_text or "<Subject" not in blocking_text:
        return blocking_text or ""
    names = _subject_display_names(row)
    if not names:
        # 换不到描述 → 去掉尖括号（保留 H3 标签语义但不再触发门禁）
        return re.sub(r"<Subject\s*(\d+)>", r"Subject \1", blocking_text)
    def repl(m: re.Match) -> str:
        tag = f"<Subject {m.group(1)}>"
        return names.get(tag) or re.sub(r"<Subject\s*(\d+)>", r"Subject \1", tag)
    return re.sub(r"<Subject\s*(\d+)>", repl, blocking_text)


def out(msg: str) -> None:
    print(msg, flush=True)


def die(msg: str) -> None:
    print(f"[ERROR] {msg}", file=sys.stderr, flush=True)
    sys.exit(2)


# ---------------------------------------------------------------- 材料（四段重组）

def default_inputs_template(rows: list[dict]) -> dict:
    return {
        "_note": (
            "逐镜出图材料。identity_block 逐字复制 drama 导出/asset-blocks.md 的 C 编号块；"
            "frozen_keyframe 取该镜 分镜.md 的 ### 冻结关键帧提示词（去掉 <Picture N>/REF-/顺序 等 "
            "H3 标签，只写这一瞬间看得见的）；style_sentence 全片同一句；constraints 全片同一份。"
            "不要把 视频提示词.md 的六段式或台词填进来。"
            "blocking 留空即可——站位以 CSV 的 blocking 列为准（那是唯一真源）；"
            "只有当 CSV 没这一列时才在这里补，格式："
            "'<角色名> frame LEFT foreground [facing LEFT] [anchor 地标]'。"
            "facing 写朝向（LEFT/RIGHT/CAMERA/AWAY），anchor 写场景地标（舟首/矮几/石台）。"
        ),
        "style_sentence": "<项目视觉方向 + comic-keyframe-lexicon 基底，全片同一句>",
        "constraints": DEFAULT_CONSTRAINTS,
        "edit1_instruction": DEFAULT_EDIT1,
        "edit2_instruction": DEFAULT_EDIT2,
        "shots": {
            r["shot_id"]: {
                "identity_block": "<C 编号块逐字复制：脸型／发型／服装／辨识物，全片不变>",
                "frozen_keyframe": "<该镜冻结关键帧提示词，去掉 H3 标签，只写这一瞬间>",
                "blocking": "<可选：画面坐标站位 + 朝向 + 场景地标；优先用 CSV blocking 列>",
            }
            for r in rows
        },
    }


def emit_inputs_template(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(default_inputs_template(rows), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    out(f"[OK] 已生成待填材料模板：{path}")
    out("     填好 identity_block / frozen_keyframe / style_sentence 后，用 --inputs 指回它。")


def load_n5_inputs(path: Path | None) -> dict | None:
    if path is None:
        return None
    if not path.is_file():
        die(f"--inputs 指向的材料文件不存在：{path}")
    doc = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or not isinstance(doc.get("shots"), dict):
        die("--inputs JSON 必须含 shots 字典（键为 shot_id）")
    return doc


def _shot_people_count(row: dict, items: list) -> int:
    """本镜的**出场人数**（用于选单人/双人约束句）。

    口径与 blocking.shot_roster 一致：优先 subject_definitions（权威出场表），
    场景/道具/参考板不算人；判不出时回落到契约里写了几个角色。
    两者取较大值——契约可能只写了一部分人，不能据此认为这是单人物镜。
    """
    n_contract = len(items)
    n_roster = 0
    for idx, desc in subject_definitions_map(row).items():
        head = re.split(r"\s+(?:as shown|in <Picture|whose|with)\b", desc.strip())[0]
        if subject_is_character(head):
            n_roster += 1
    return max(n_contract, n_roster)


def _replace_names(blocking_line: str, items: list, row: dict) -> str:
    """把英文站位句里的 `<Subject N>` 换成出图侧可读名字。

    blocking_to_english 用的是契约原始名（可能是 `<Subject 1>`），
    出图层需要可读名。逐项替换，长名优先（避免 `<Subject 1>` 误替换
    `<Subject 10>` 的前缀）。
    """
    names = _subject_display_names(row)
    if not names:
        return re.sub(r"<Subject\s*(\d+)>", r"Subject \1", blocking_line)
    # 按名字长度倒序替换，保证 `<Subject 10>` 先于 `<Subject 1>`
    for tag in sorted(names, key=len, reverse=True):
        blocking_line = blocking_line.replace(tag, names[tag])
    return re.sub(r"<Subject\s*(\d+)>", r"Subject \1", blocking_line)


def compose_prompt(inputs: dict | None, shot_id: str,
                   errors: list[str], blocking_text: str = "",
                   row: dict | None = None) -> str | None:
    """五段重组（2026-11-30 起由四段扩为五段，新增 [2 站位]；同日 v2 扩为四维契约）。

    材料缺失时返回 None 并把原因写进 errors（由调用方决定阻断还是演示）。

    blocking_text：CSV `blocking` 列的站位契约（画面坐标 + 朝向 + 场景地标）。
    出图端是**唯一能把站位钉死成像素的环节**——H3 侧只能继承首帧，
    因此站位必须在这里以绝对画面坐标写进 prompt。

    row：可选，本镜 CSV 行。用于把契约里的 `<Subject N>`（H3 侧标签，
    出图工具不认）翻译成 subject_definitions 里的可读名字。
    """
    if inputs is None:
        errors.append(
            f"{shot_id}: 缺 --inputs 材料（drama 冻结关键帧 / C 编号块 / 画风句）；"
            "先用 --emit-inputs-template 生成并填好，再用 --inputs 指回"
        )
        return None
    shots = inputs.get("shots", {})
    m = shots.get(shot_id)
    if not isinstance(m, dict):
        errors.append(f"{shot_id}: --inputs 里没有该镜的四段材料")
        return None
    identity = (m.get("identity_block") or "").strip()
    keyframe = (m.get("frozen_keyframe") or "").strip()
    style = (inputs.get("style_sentence") or "").strip()
    constraints = (inputs.get("constraints") or DEFAULT_CONSTRAINTS).strip()
    for label, value in (("identity_block", identity),
                         ("frozen_keyframe", keyframe),
                         ("style_sentence", style)):
        if not value or value.startswith("<"):
            errors.append(f"{shot_id}: {label} 未填写（仍是占位符）")

    # ---- 站位段：画面坐标（谁左谁右）必须逐镜写死 ----
    # 数据源优先级：CSV blocking 列 > --inputs 里该镜的 blocking 字段。
    # CSV 是唯一真源（19 字段契约的同族），--inputs 只是兜底。
    raw_blocking = (blocking_text or "").strip() or (m.get("blocking") or "").strip()
    items = parse_blocking(raw_blocking)
    if raw_blocking and not items:
        errors.append(
            f"{shot_id}: blocking 非空但格式无法解析：{raw_blocking!r}"
            "（须为 '<角色名> frame LEFT foreground [facing LEFT] [anchor 地标]'）"
        )
    # v2：契约里的 `<Subject N>` 是 H3 侧标签，出图工具不认 → 在出图层翻译成
    # subject_definitions 里的可读名字（"the qin player" 之类）。
    # 翻译只影响**送进模型的文本**，CSV 原值不动 → 门禁与跨镜继承不受影响。
    prompt_blocking = _localize_blocking_names(raw_blocking, row or {})
    blocking_line = blocking_to_english(items)
    if blocking_line:
        # 用翻译后的名字重建英文句（英文句由 items 生成，故按名替换）
        blocking_line = _replace_names(blocking_line, items, row or {})
        # v2 修正：**按本镜人数选约束句**。单人物镜套用双人约束句
        # （"The two characters must occupy…"）会让模型凭空补出第二个人，
        # 或把本该居中的单人挪成并肩站位——正是「多→单切换」的画面崩坏。
        n_people = _shot_people_count(row or {}, items)
        base = (BLOCKING_CONSTRAINTS_SOLO if n_people == 1
                else BLOCKING_CONSTRAINTS)
        constraints = (constraints.rstrip(" .;") + ". " + base).strip()
        # v2：按契约实际声明的维度追加对应约束——
        # 只有契约写了朝向/地标时才加对应约束句，否则是空话（还会稀释约束强度）。
        if any(b.has_direction for b in items):
            constraints = (constraints.rstrip(" .;") + ". "
                           + BLOCKING_DIRECTION_CONSTRAINT).strip()
        if any(b.has_anchor for b in items):
            constraints = (constraints.rstrip(" .;") + ". "
                           + BLOCKING_ANCHOR_CONSTRAINT).strip()

    sections = [
        f"[1 身份锚]\n{identity}",
        f"[2 站位]\n{blocking_line}" if blocking_line else "",
        f"[3 本镜正文]\n{keyframe}",
        f"[4 画风句]\n{style}",
        f"[5 约束]\n{constraints}",
    ]
    prompt = "\n\n".join(s for s in sections if s)
    bad = sorted(set(H3_LABELS.findall(prompt)))
    if bad:
        errors.append(f"{shot_id}: 重组后 prompt 仍含 H3/drama 标签 {bad}，出图工具不认")
    return prompt


def edit_instructions(inputs: dict | None) -> tuple[str, str]:
    if not inputs:
        return DEFAULT_EDIT1, DEFAULT_EDIT2
    return (
        (inputs.get("edit1_instruction") or DEFAULT_EDIT1).strip(),
        (inputs.get("edit2_instruction") or DEFAULT_EDIT2).strip(),
    )


# ---------------------------------------------------------------- 路径与 seed

def project_of(row: dict) -> str:
    for col in ("frame_key", "ref_role_sheet", "ref_scene_plate",
                "ref_costume_pair", "ref_voice"):
        v = (row.get(col) or "").replace("\\", "/")
        if v:
            return v.split("/")[0]
    return "PROJECT"


def frame_rel(row: dict) -> str:
    """最终帧相对 input/ 根的路径；CSV 已填则用 CSV，否则按 <项目>/frames/ 推导。"""
    v = (row.get("frame_key") or "").replace("\\", "/")
    if v:
        return v
    proj = project_of(row)
    num = re.sub(r"\D", "", row["shot_id"]) or row["shot_id"]
    return f"{proj}/frames/SHOT-{proj}-{num.zfill(3)}.png"


def work_rel(row: dict, suffix: str) -> str:
    """中间产物：<项目>/work/<帧名>_<suffix>.png（不进 frames/、不挂 H3）。"""
    p = frame_rel(row).split("/")
    stem = Path(p[-1]).stem
    return "/".join(p[:-2] + ["work", f"{stem}_{suffix}.png"])


def board_paths(row: dict) -> tuple[str, str, str]:
    return (
        (row.get("ref_role_sheet") or "").replace("\\", "/"),
        (row.get("ref_scene_plate") or "").replace("\\", "/"),
        (row.get("ref_costume_pair") or "").replace("\\", "/"),
    )


def shot_number(row: dict) -> int:
    """从 shot_id 提取稳定镜号（S004→4 / SHOT-EP001-004→4）。
    seed 必须由镜号派生，不能用筛选后的序号——否则 --only 单镜重跑会撞车/漂移。"""
    digits = re.sub(r"\D", "", row.get("shot_id", ""))
    if not digits:
        die(f"shot_id 里没有数字，无法派生稳定 seed：{row.get('shot_id')!r}")
    return int(digits)


def seeds(base_seed: int, shot_id_or_row) -> tuple[int, int, int]:
    """三阶段各一个 seed，破缓存且可回溯（实现卡 3 章）。

    实跑回灌 2026-11-21：seed 从 shot_id 数字派生，保证全量跑与 --only 单镜重跑
    得到相同 seed（旧版用 enumerate(selected,1) 序号，单镜重跑 seed 漂移且撞车）。
    兼容传入 int（旧调用）但此时不保证跨筛选稳定，建议一律传 shot_id/row。
    """
    if isinstance(shot_id_or_row, dict):
        num = shot_number(shot_id_or_row)
    elif isinstance(shot_id_or_row, int):
        num = shot_id_or_row
    else:
        m = re.sub(r"\D", "", str(shot_id_or_row))
        num = int(m) if m else 1
    s = base_seed + num * 3
    return s, s + 1, s + 2


def validate_rows(rows: list[dict]) -> list[str]:
    errors: list[str] = []
    for r in rows:
        check_path_contract(r, errors)
        sheet, plate, pair = board_paths(r)
        if not sheet or not plate or not pair:
            errors.append(
                f"{r['shot_id']}: 三张板路径未填齐（SHEET/PLATE/PAIR），禁止按镜重排或前移补位"
            )
    return errors


# ---------------------------------------------------------------- 回填与归档

def fill_frame_key(csv_path: Path, shot_id: str, rel: str) -> None:
    """只改 frame_key 一列，其余列逐字保留。

    实跑回灌：原版读 utf-8-sig / 写 utf-8 无 BOM，回填后 Excel 打开中文乱码；
    且非原子写，中途失败会损坏 CSV。改为保留 BOM + 临时文件原子替换。
    """
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    hit = 0
    for r in rows:
        if (r.get("shot_id") or "").strip() == shot_id:
            r["frame_key"] = rel
            hit += 1
    if not hit:
        die(f"回填失败：CSV 里找不到 shot_id={shot_id}")
    if hit > 1:
        out(f"  [WARN] shot_id={shot_id} 有 {hit} 行，已全部回填 frame_key（请检查是否重复行）")
    tmp = csv_path.with_suffix(csv_path.suffix + ".tmp")
    # utf-8-sig 写回 BOM，Excel 中文不乱码；先写临时文件再原子替换
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    tmp.replace(csv_path)


def append_manifest(path: Path, record: dict, dedup_key: str = "") -> None:
    """归档 JSONL。dedup_key 非空时按该字段去重（同 shot 重跑不重复追加历史）。

    实跑回灌：断点续跑重出某镜会再写一行 manifest，导致同一镜多条历史；
    传 dedup_key='shot_id' 可让最新一条覆盖同键旧记录，manifest 保持每镜一行。
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []
    if dedup_key and path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
        records = [r for r in records if r.get(dedup_key) != record.get(dedup_key)]
    elif path.exists():
        return _append_raw(path, record)
    records.append(record)
    with path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def _append_raw(path: Path, record: dict) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def selected_rows(rows: list[dict], group: str, only: list[str]) -> list[dict]:
    result = [r for r in rows if (not group or r["continuity_group"] == group)]
    if only:
        wanted = set(only)
        missing = wanted - {r["shot_id"] for r in result}
        if missing:
            die(f"--only 指定的镜号不存在：{', '.join(sorted(missing))}")
        result = [r for r in result if r["shot_id"] in wanted]
    return result
