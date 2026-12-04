# 12 · H3 导演台 H3MD（1113800942）

> 上游：`github.com/1113800942/comfy-h3md-director`（HF 下载镜像：`huggingface.co/yj0942/H3MD-Director`）
> 收录时间：2026-12-04 · 来源提交：`cf434c3`（main 浅克隆快照） · 许可：AGPL-3.0

与 01/02 号 AIMixer 原版最大的不同：原版是「切段 → 顺序渲染 → 段间引导缝合」，H3MD 是**链式上下文窗口（CCW）把整条时间线连续渲染**，重叠区由上一窗口交棒给下一窗口，不取平均、不重复、不漂移，硬切保持干净硬切。接缝问题从根上解决，代价是比链式旧法多花约 25% 时间（导演台上可关开关回退）。

## 一、六条工作流对照

| 文件（本库重命名） | 上游原名 | 干什么 |
|---|---|---|
| `H3MD-01-导演台-清爽版.json` | `H3MD Director simple.json` | **日常主入口**：Control Panel + Director + 预览，三节点起步 |
| `H3MD-02-导演台-完全体.json` | `H3MD Director.json` | 全功能版 |
| `H3MD-03-导演台-Advance-逐镜LoRA.json` | `H3MD Director Advance.json` | 每个镜头独立 LoRA 表（勾选 + 强度），叠加全片 LoRA 列表 |
| `H3MD-04-导演台-Remake-视频换人.json` | `H3MD Director Remake.json` | 真人视频换成本地角色（Viggle Remake 路线） |
| `H3MD-05-关键帧-多人换人.json` | `H3MD_Keyframe_MultiSwap_0.6.0.json` | 1~5 人换人关键帧工作流：演员表连图 → AI 写关键帧提示词 → H3 Image 重绘 → Director 执行 |
| `H3MD-06-参考拼接-RefSplice.json` | `H3MD_Ref_Splice_0.6.2.json` | 从参考视频剪多段动作重排/重复、加转场，让自己的角色演绎 |

`_上游原始文件名/` 内另含上游计划包 zip（Eve MV《Above the Clouds》11 镜头 2分40秒、银甲武士 1 分钟、三人舞者换人等），可在导演台 `Import plan… → Plan + all settings` 一键跑通。

## 二、核心能力

- **一次直出 2~3 分钟 1080p**（实测：2分20秒 MV、1920x1088、RTX 5090 用时 2h18m、显存峰值 11.1GB；单段 2K 2560x1408 15s 可直出）
- **逐秒修复**：H3MD Redraw 只重画成片里坏的几秒（可先改该镜提示词/参考图）；rerun_segments 重渲整段并与前后段锁定；磁盘缓存保留已完成部分
- **lowres_anchor**：长单镜头色彩与面部稳定，不漂色
- **边跑边看（0.6.5）**：Live Preview 从低清第 3 步起实时播放，不对就点取消
- 动作复刻：深度图 + SAM3 + Fun ControlNet 提供动作，长相来自自己的照片
- 一键试跑（0.6.7）：low-res only 先出低清验证一段，结果缓存供全量运行复用

## 三、安装与硬件

- 解压节点包到 `ComfyUI/custom_nodes/`（或 ComfyUI Manager 搜 "H3MD Director"）；ComfyUI 0.43+，**CCW 无缝长视频需 0.44+**
- 显存最低 16GB，推荐 24GB+
- 模型权重不含在插件内，手动下载（HF `Comfy-Org/MiniMax-H3`），缺模型时 ComfyUI 会弹下载
- 国内加速：huggingface.co 换成 hf-mirror.com

## 四、与现有流程的关系

- 与 01/02 号 AIMixer 原版**可共存**，互不影响
- 换人路线与 inswapper 三视图资产互补：inswapper 管参考板图（换脸），H3MD 管视频内换人（保动作/口型/声音）
