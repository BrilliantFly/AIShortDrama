# -*- coding: utf-8 -*-
"""跨脚本公共常量与工具（O-15：消除重复实现与口径漂移）。

被以下脚本引用：
  - csv_to_timeline.py   主装配器（权威定义处，行为保持原样）
  - render_submit.py     提交器（widget 索引/音频指纹/镜号解析）
  - probe_refs.py        探针（路径拆分）
  - h3_lint/check_segment_length.py  拆段门禁（帧网格/时长容差）

设计原则：只收「多脚本重复且口径必须一致」的定义；不收单脚本专用逻辑。
改动本文件等于同时改动所有引用方——底座 widget 顺序变更时只改这里。
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

# ---- H3Director 节点 widgets_values 语义索引（实跑 n7_submit 验证过，勿随意改）----
W_TASK_TYPE = 0
W_GLOBAL_PROMPT = 1
W_CFG = 3
W_SEED = 4
W_FRAMERATE = 6
W_WIDTH = 7
W_HEIGHT = 8
W_REF_MAX_SIZE = 9
W_TOTALFRAMES = 10
W_TIMELINE = 11
W_STEPS = 13

# ---- 帧网格与 duration 容差（装配器与拆段门禁共用，杜绝 0.011 vs 0.1 漂移）----
GRID_BASE = 17
DUR_TOL = 0.011

SHOT_FILE_RE = re.compile(r"^SHOT-(\d{3}[A-Z]?)\.json$")
SHOT_ANY_RE = re.compile(r"(?<!\d)(\d{3}[A-Z]?)(?!\d)")


def split_input_path(rel: str) -> tuple[str, str]:
    """<项目>/<类别>/<文件名> → (subfolder, imageFile)。实机引用分开两字段。"""
    p = (rel or "").replace("\\", "/").strip()
    if not p:
        return "", ""
    if "/" in p:
        sub, name = p.rsplit("/", 1)
        return sub, name
    return "", p


def shot_anywhere(name: str) -> str | None:
    """从任意写法（SHOT-004-hd-1.mp4 / S004 / 006B）提取 3 位镜号，边界防 1004 误命中。"""
    m = SHOT_ANY_RE.search(str(name))
    return m.group(1) if m else None


def audio_stamp(audios: list[dict], input_root: Path | None) -> str:
    """同名替换参考音频时破缓存：每条 md5[:10]-size，| 拼接，不进提示词。"""
    if not input_root or not audios:
        return ""
    parts: list[str] = []
    for a in audios:
        sub = a.get("subfolder", "")
        name = a.get("audioFile", "")
        p = input_root / sub / name
        if not p.is_file():
            continue
        h = hashlib.md5(p.read_bytes()).hexdigest()[:10]
        parts.append(f"{a['index']}:{h}-{p.stat().st_size}")
    return "|".join(parts)
