# -*- coding: utf-8 -*-
"""修正 fl2v 预览工作流模板：LoRA 接进主链 + 字段名 strength_model。

⚠️ 历史脚本（2026-11-28）：8step 版卡已废弃（LoRA 路线实测失败），
现役卡是 `H3-通用00-快出预览-fl2v-12step-960x544.json`。
本脚本指向历史内容目录下的 `.bak-v1-LoRA失败` 归档版，仅作历史留档与复现手段，
**不进生产**。路径从 __file__ 向上探测，不硬编码盘符（2026-11-30 P1-8）。

2026-11-30 目录归置：备份/历史内容统一落到各目录 `_备份/` 下
（`_备份/文件备份/` + `_备份/历史内容/`），查找逻辑同时兼容新旧结构。
"""
import json, os, shutil
from pathlib import Path


def find_archived(name: str) -> Path:
    """从脚本位置向上找历史内容目录下的指定备份卡（跨机可移植）。

    新结构（2026-11-30 起）：<上级>/_备份/历史内容/**/<name>
    旧结构（兼容）：        <上级>/_历史备份/**/<name>
    """
    here = Path(__file__).resolve()
    for parent in here.parents:
        for rel in (Path("_备份") / "历史内容", Path("_历史备份")):
            arch = parent / rel
            if arch.is_dir():
                hits = list(arch.rglob(name))
                if hits:
                    return hits[0]
    raise RuntimeError(
        f"找不到归档备份 {name}：请确认 _备份/历史内容/ 已随仓库同步")


P = find_archived("H3-通用00-快出预览-fl2v-8step-960x544.json.bak-v1-LoRA失败")
GUI = None
if os.environ.get("COMFYUI_ROOT"):
    GUI = (Path(os.environ["COMFYUI_ROOT"]) / "user" / "default" / "workflows"
           / "02-H3漫剧流程" / "01-fl2v" / P.name)
d = json.load(open(P, encoding='utf-8'))

# 1. LoRA 节点17 inputs 补 lora_name/strength_model 的 widget 标记（让 gui_to_api 能自动映射）
n17 = next(n for n in d['nodes'] if n['id'] == 17)
n17['widgets_values'] = ['minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors', 1.0]
# ComfyUI GUI 的 LoraLoaderModelOnly inputs 通常带 widget 标记；若无则补
for i in n17.get('inputs', []):
    if i['name'] == 'model':
        i['link'] = 22

# 2. 把节点14(PathchSageAttentionKJ) 的 model 输入从 link22(UNET直连) 改到 link24(LoRA输出)
links = d['links']
# 先删旧 link22（1->17 保留即可；14 的 link22 是错误直连）
# link 22 = [22, 1, 0, 17, 0] 是 UNET->LoRA，正确
# 需要新增/改：14 的 model 应连 17 的输出
n14 = next(n for n in d['nodes'] if n['id'] == 14)
mi = next(i for i in n14['inputs'] if i['name'] == 'model')
old_link = mi['link']
mi['link'] = 24
# link24 已存在 [24,17,0,14,0]，正好是 17->14，复用即可
print('节点14 model link:', old_link, '->', 24)

# 3. widgets_values 保证 2 个（lora_name, strength_model）
print('LoRA widgets:', n17['widgets_values'])

json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
if GUI and GUI.exists():
    shutil.copy2(P, GUI)
    print('已修正并同步 GUI 副本：' + str(GUI))
else:
    print('已修正归档备份（未设 COMFYUI_ROOT 或 GUI 副本不存在，跳过同步）：' + str(P))
