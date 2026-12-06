#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""站位粗图门脚本化（05 SKILL C10-b，2026-12-06）。

C10-b 规则：锚定帧层过审后、逐镜成帧转正前，必须先出「逐镜站位粗图」
拼粗审总览并人工审核通过，才可转正（换脸/放大/进视频）。
晚风经过跑道 v4/v5 两轮整批返工的防线。

本脚本把流程做成 FAIL-closed 硬壳：
  - ERROR 粗审总览文件缺失
  - ERROR 审核记录缺失，或记录含未通过标记（FAIL/未通过/不通过/待补）
  - ERROR 总览未覆盖全部镜号（--shots 传入时期望镜号逐一核对）
  - WARN 审核记录缺「通过」结论字样

用法：
  python check_staging_coarse.py --overview 分镜/资产/资产总览-逐镜站位粗审.html \
      --record 分镜/资产/站位粗审记录_v1.md --shots SHOT-001,SHOT-002,...
"""
import argparse
import json
import re
import sys
from pathlib import Path

FAIL_WORDS = ("FAIL", "未通过", "不通过", "待补", "重 roll 未清")
PASS_WORDS = ("通过", "PASS")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="逐镜站位粗图门（C10-b 四项人工审的流程硬壳）")
    ap.add_argument("--overview", required=True, help="站位粗审总览 HTML 路径")
    ap.add_argument("--record", required=True, help="人工审核记录 markdown 路径")
    ap.add_argument("--shots", help="期望镜号列表（逗号分隔）或 JSON 文件路径")
    a = ap.parse_args(argv)

    errs, warns = [], []
    ov = Path(a.overview)
    if not ov.exists():
        errs.append(f"站位粗审总览不存在：{ov}——先出逐镜粗图拼总览（C10-b）")
    else:
        ov_text = ov.read_text(encoding="utf-8", errors="replace")
        if len(ov_text) < 500:
            errs.append(f"粗审总览过小（{len(ov_text)} 字节）——疑为空壳")

    rec = Path(a.record)
    rec_text = ""
    if not rec.exists():
        errs.append(f"站位粗审人工记录不存在：{rec}——审核结论必须落盘")
    else:
        rec_text = rec.read_text(encoding="utf-8", errors="replace")
        hits = [w for w in FAIL_WORDS if w in rec_text]
        if hits:
            errs.append(f"审核记录含未通过标记：{', '.join(hits)}——先清重 roll 再转正")
        if not any(w in rec_text for w in PASS_WORDS):
            warns.append("审核记录缺「通过」结论字样——请补审核结论")

    # 镜号覆盖核对
    shot_ids = []
    if a.shots:
        sp = Path(a.shots)
        if sp.exists():
            data = json.loads(sp.read_text(encoding="utf-8"))
            shot_ids = data if isinstance(data, list) else list(data.keys())
        else:
            shot_ids = [s.strip() for s in a.shots.split(",") if s.strip()]
    if shot_ids and ov.exists():
        ov_text = ov.read_text(encoding="utf-8", errors="replace")
        missing = [s for s in shot_ids if s not in ov_text]
        if missing:
            errs.append(f"粗审总览未覆盖 {len(missing)} 镜：{', '.join(missing[:8])}"
                        + ("…" if len(missing) > 8 else ""))

    print(f"=== 站位粗图门：总览={ov.name}，记录={rec.name}，期望 {len(shot_ids)} 镜 ===")
    for w in warns:
        print("WARN:", w)
    if errs:
        for e in errs:
            print("ERROR:", e)
        print(f"FAIL {len(errs)} 项——禁止换脸/放大/进视频转正")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
