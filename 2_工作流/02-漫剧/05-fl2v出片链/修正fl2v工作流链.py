# -*- coding: utf-8 -*-
"""修正 fl2v 预览工作流模板：LoRA 接进主链 + 字段名 strength_model。"""
import json, os, shutil

P = r'D:\AIShortDrama\2_工作流\02-漫剧\02-H3漫剧流程\H3-通用00-快出预览-fl2v-8step-960x544.json'
GUI = r'D:\ComfyUI-aki-v3.2\ComfyUI\user\default\workflows\02-H3漫剧流程\H3-通用00-快出预览-fl2v-8step-960x544.json'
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
if os.path.exists(GUI):
    shutil.copy2(P, GUI)
print('已修正并同步 GUI 副本')
