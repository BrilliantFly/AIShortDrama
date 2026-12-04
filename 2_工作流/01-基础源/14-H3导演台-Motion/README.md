# 14 · H3 导演台 Motion（j955229）

> 上游：`github.com/j955229/ComfyUI-MiniMax-H3-Motion-Director`（活跃 fork：The5toryofthe5ecret5tar5ystem）
> 收录时间：2026-12-04 · 来源提交：`f993906`（main 浅克隆快照，上游 v1.2.0；fork 已到 v1.12.0） · 许可：GPL-3.0
> ⚠️ 上游仓库**不带示例工作流 JSON**——整套工作流都在 Director 节点 UI 内搭建，按官方指南从零配置即可。

主打**硬件调优与无人值守跑批**：VRAM 预算检查、OOM 一键重试、漂移量化报告、后期降级运行。

## 一、技术路线

在一个生产界面完成 `T2V / I2V / FL2V / R2V / V2V / RV2V`，**Mixed Mode 允许每个片段独立选生成方式**，片段边界分别控制画面/音频连续性；Selective Run 只重跑选中的片段；跨段连续性靠 Motion Context、Context Frames、Latent Scale Lock、生成音频延续、Color Re-anchor。

## 二、核心增强（对比 AIMixer 原版）

**VRAM 与稳定性**
- VRAM fit check：Validate 阶段给出 ok / tight / over 与具体数字及修复建议（参考尺寸 → 帧数上限 → 画布），仅警告不阻断
- 四条 CUDA OOM 路径统一报错 + **OOM 后一键重试**（如 "Retry S4 at 243 frames" / "Set reference size to 1024 px and retry"）
- drift_report：链式漂移报告（接缝/色彩/细节/噪声/结构指纹），CPU-only，渲染中也能跑

**角色替换链**
- 生成行（kind:generate）：无源窗口、按自身提示词/参考渲染，可插在链中段或素材末尾之外，作为 r2v 上下文或字面首帧接入
- 面板 G/W 标记，长视频重切时保留生成行

**Story to segments**
- 一个 brief → 共享世界观段落 + 每段一个 beat → 先增强再审查再落盘（t2v / i2v / r2v / Long-form 可用）

**后处理降级运行**
- RTX VSR / Deblur / Face Refine / 放大模型，某阶段跑不动就保留上一阶段可用结果，不丢弃生成
- v1.12 修复 UI 卡死（DOM 重建风暴 13,950 次/秒 → 99 次/秒）

## 三、收录内容

- `_上游文档/README.md`、`README_zh.md`：上游总览
- `_上游文档/docs/USER_GUIDE.md`、`USER_GUIDE_zh.md`：官方使用指南（工作流从零搭建步骤）

## 四、安装

- ComfyUI custom_nodes 安装；H3 权重自带不分发，手动下载（同 01 号文件夹通用）
- fork 版（The5tory）额外含后处理与 drift_report，按需在 fork 仓库取用
