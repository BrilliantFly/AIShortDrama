#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP002 慢节奏源头重排脚本（v2）——保镜号、改时长分配。

依据：公共经验库《工作流优化经验库》§83（F84）+ 06 层镜均时长下限条文。
策略：35 个镜号/台词 key 全部保留（不断链、不作废已生成资产），只做两件事：
  1) 把时长调到镜均≥3.0s（叙事镜≥3.0、对白镜按台词字数/4.5+1.1s 给足）；
  2) 给被拉长的镜，在表演段补一个"停顿/呼吸"节点，在时码三窗补余波，
     让拉长的时长有可见表演填充，而不是空镜。

不改：镜号、台词逐字、beat、景别、机位、光线、对位、视觉依据。
输入：分镜.md（当前 v1 原版），台词文本.json
输出：分镜.md（原地更新，改动前已由人工备份到 backup/）
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJ = HERE.parent.parent
MD = HERE / "分镜.md"
TD = PROJ / "13-媒体生产/视频试跑/台词文本.json"
SD = PROJ / "short-drama.json"

td_raw = json.loads(TD.read_text(encoding="utf-8"))
# 台词表混有 EP001 遗留 key（004/005/018…），本脚本只处理 EP002 镜号段 S101-S135
td = {k: v for k, v in td_raw.items() if 101 <= int(k) <= 135}

# 1) 计算新时长映射
text = MD.read_text(encoding="utf-8")
lines = text.splitlines(keepends=True)
shots = {}          # sid -> {old, new}
cur_sid = None
for ln in lines:
    m = re.match(r"^## SHOT-(S\d+)", ln)
    if m:
        cur_sid = m.group(1)
        shots[cur_sid] = {"old": None, "new": None}
        continue
    if cur_sid is None:
        continue
    md = re.match(r"^\s*-\s*时长[:：]\s*([\d.]+)", ln)
    if md and shots[cur_sid]["old"] is None:
        shots[cur_sid]["old"] = float(md.group(1))

for sid, d in shots.items():
    need = 3.0
    if sid[1:] in td:
        need = max(need, round(len(td[sid[1:]]) / 4.5 + 1.1, 1))
    d["new"] = round(max(d["old"], need), 1)

# 2) 逐块重写
out = []
cur_sid = None
changed = []
for ln in lines:
    m = re.match(r"^## SHOT-(S\d+)", ln)
    if m:
        cur_sid = m.group(1)
        out.append(ln)
        continue
    if cur_sid is None:
        out.append(ln)
        continue
    d = shots[cur_sid]
    delta = round(d["new"] - d["old"], 1)

    # 时长字段
    md = re.match(r"^(\s*-\s*时长[:：]\s*)([\d.]+)(\s*秒\s*)$", ln.rstrip("\n"))
    if md:
        newline = "\n" if ln.endswith("\n") else ""
        out.append(f"{md.group(1)}{d['new']}{md.group(3)}{newline}")
        if delta > 0:
            changed.append(cur_sid)
        continue

    # 表演段：拉长的镜 (>=0.4s 增量) 在 [动作] 与 [落点] 之间补一个停顿节拍
    mp = re.match(r"^(\s*-\s*表演[:：]\s*)(.*?)(\s*)$", ln.rstrip("\n"))
    if mp and delta >= 0.4:
        body = mp.group(2)
        newline = "\n" if ln.endswith("\n") else ""
        if "[动作]" in body and "[落点]" in body and "呼吸" not in body and "[停顿]" not in body:
            pause = round(min(1.2, delta), 1)
            body2 = body.replace(" → [落点]", f" → [停顿] 呼吸/目光留一拍（{pause}s） → [落点]", 1)
            out.append(f"{mp.group(1)}{body2}{newline}")
            continue

    # 预算行：按 节点数×0.6s ≤ 新镜长 重算
    mb = re.match(r"^(\s*-\s*预算[:：]\s*)(节点\s*)(\d+)(\s*×\s*最低耗时\s*)([\d.]+)(s\s*=\s*)([\d.]+)(s\s*≤\s*镜长\s*)[\d.]+(s?\s*秒?)(\s*)$", ln.rstrip("\n"))
    if mb:
        nodes = int(mb.group(3))
        unit = mb.group(5)
        need_min = round(nodes * float(unit), 1)
        newline = "\n" if ln.endswith("\n") else ""
        out.append(f"{mb.group(1)}{mb.group(2)}{nodes}{mb.group(4)}{unit}{mb.group(6)}{need_min}{mb.group(8)}{d['new']}{mb.group(10)}{newline}")
        continue

    out.append(ln)

MD.write_text("".join(out), encoding="utf-8")

# 3) 更新项目声明：镜均目标与时长档
sd = json.loads(SD.read_text(encoding="utf-8"))
sd["creator_authority"]["rhythm_profile"]["target_avg_shot_seconds"] = 3.0
sd["creator_authority"]["rhythm_profile"]["source"] = "02:108 默认档→2026-12-11 慢节奏源头重排（F84，镜均 2.5→3.0）"
sd["creator_authority"]["rhythm_profile"]["set_by"] = "auto（2026-12-11 EP002 慢节奏重排，用户裁决保镜号改时长分配）"
sd["format"]["target_seconds_per_episode"]["band"] = "60-120s 档（2026-12-11 慢节奏重排后放宽，镜均≥3.0 优先；人工目标参考非门禁）"
SD.write_text(json.dumps(sd, ensure_ascii=False, indent=2), encoding="utf-8")

total_old = round(sum(d["old"] for d in shots.values()), 1)
total_new = round(sum(d["new"] for d in shots.values()), 1)
print(f"镜数={len(shots)}  总时长 {total_old}→{total_new}s  镜均 {round(total_new/len(shots),2)}s")
print(f"改动镜数={len(changed)}: {','.join(changed)}")
