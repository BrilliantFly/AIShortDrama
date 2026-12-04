# 15 · H3 导演台 Enhanced（huchukato）

> 上游：`github.com/huchukato/ComfyUI-MiniMaxH3-Director-Enhanced`
> 收录时间：2026-12-04 · 来源提交：`1ca4845`（main 浅克隆快照） · 定位：提示词工程向

把 LTX Director（WhatDreamsCost）的时间轴编辑器移植到 MiniMax H3：时间轴分段即镜头、拖图即关键帧/参考、音频即参考或成片配乐，**提示词实时编译、渲染前可读**。主打分镜提示词结构化与自动扩写，长视频成片能力弱于 H3MD（12 号）。

## 一、十条工作流对照（上游编号即文件名）

| 文件（本库重命名） | 上游原名 | 干什么 |
|---|---|---|
| `Enhanced-01-文生视频.json` | `H3 Director - 1 Text to video` | 纯文生音视频 |
| `Enhanced-02-角色与声音.json` | `H3 Director - 2 Characters and voice` | 角色参考 + 声音锁定 |
| `Enhanced-03-音乐视频-锁歌.json` | `H3 Director - 3 Music video` | 对口型锁定歌曲 |
| `Enhanced-04-图片分镜.json` | `H3 Director - 4 Shots from pictures` | 逐图出镜头 |
| `Enhanced-05-参考图生视频.json` | `H3 Director - 5 Pictures` | 参考图生视频 |
| `Enhanced-06-故事板.json` | `H3 Director - 6 Storyboard` | 编号分镜板（含 Qwen Image 出图） |
| `Enhanced-07-控制视频.json` | `H3 Director - 7 Control video` | Pose/边缘/深度控制 |
| `Enhanced-08-替换人物-遮罩Inpaint.json` | `H3 Director - 8 Inpaint (replace a figure)` | 遮罩换人 |
| `Enhanced-09-自定义采样.json` | `H3 Director - 9 Custom sampling (advanced)` | 高级自定义采样 |
| `Enhanced-10-Legacy时间线版.json` | `MiniMax H3 Director (Legacy)` | 旧版时间轴 |

## 二、核心特色

- **提示词自动编译**：分镜写成结构化引用，@ref1 槽位带类型（scene / prop / style…）与**保留强度标记**（fully_preserved → weak_reference），每种参考可自写"接下来一句"
- **Enhance Prompt 节点**：本地视觉模型把参考图 + 一句话想法转成导演台提示词，并把图透传给 H3
- 对白自动分配 speaker ID：`@ref1 says: …` 自动打标签，台词保持在原书写位置
- 分辨率面板：H3 envelope 全画幅预设（双方向 × 两档尺寸），或按比例 + MP 预算自动算画布
- Save Last Frame 节点；音频可标注说话人身份；Analyze 可接云端模型（API key 存 ComfyUI 设置）

## 三、安装

- 节点包从上游仓库安装（custom_nodes / ComfyUI Registry）
- H3 权重手动下载，与 01 号文件夹通用
- 上游详细文档见 `_上游文档/`（README / GUIDE / SKILL / NG 系列节点说明 / legacy-director）
