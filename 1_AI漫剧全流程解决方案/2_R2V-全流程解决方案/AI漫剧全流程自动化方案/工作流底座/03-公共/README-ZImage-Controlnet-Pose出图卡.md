# 01-ZImage-Controlnet-Pose出图（F138 落地卡）

## 用途

多人群像/全景镜的**布局锁定**出图卡：Z-Image Turbo + Z-Image-Turbo-Fun-Controlnet-Union 2.1（2602 8steps）。
骨架图锁"每个人在哪、什么体态"，Depth 可选锁空间布局；**朝向语义仍由提示词管**（F138 实测：纯骨架锁不住面部朝向）。

## 双层分工（F138）

- 提示词层：人物/剧情/朝向/质感（`gen_start_frames_api.py` build_prompt 全链）
- 控制图层：站位/布局/坐姿（pose_by_shot 骨架图，strength 甜区 0.65~0.8）
-朝向护栏句（pose_tail）："Every single student is seen from behind ... nobody sits facing the camera ..."

## 驱动用法（生产链，推荐）

```bash
# 计划 JSON 挂钩（与 override_roles/backdrop 同构）：
#   "pose_by_shot": {"S009": "项目名/pose/S009_pose.png"},   # ComfyUI input 相对路径；支持区间键
#   "pose_strength": 0.7,
#   "pose_tail": "Every single student is seen from behind, ..."
python gen_start_frames_api.py --csv shotlist.csv --plan 锚计划.json --out-prefix 项目名/frames --only S009
```

骨架底图生成：`AutoSkills/SKILLS/make_pose_template.py`（教室后排机位范式，可改 rows/cols）。

## 模型手动下载（放 ComfyUI/models/model_patches/）

- `alibaba-pai/Z-Image-Turbo-Fun-Controlnet-Union-2.1`（2602-8steps，6.7GB；显存紧张用 lite 版）
- 预处理（从照片提骨架）才需要 `comfyui_controlnet_aux`；骨架图由模板生成器产出时无需插件

## 实测（S009 A/B，seed 43509 同 prompt）

- A 纯提示词 v5：达标但历经 5 轮返工
- B Pose-only：骨架最远排被诠释成"讲台前面对镜头的学生"→ 骨架不表达朝向，必须配 pose_tail
- **B2 Pose+护栏句：一次到位**（背影统一/讲台空/布局与骨架一致/画质无损）→ 量产层固化 `pose_by_shot` 钩子
