# 13 · H3 导演台 WhaleTrans（jingyu000）

> 上游：`github.com/jingyu000/ComfyUI-MiniMaxH3-WhaleTrans-Director`
> 收录时间：2026-12-04 · 来源提交：`ec9b45f`（main 浅克隆快照） · 许可：GPL
> ⚠️ 注意上游关系：**这是 Songssx TimelineDirector（本库 10 号文件夹）的二开**，不是 AIMixer 系。

在保留 Songssx 原作者全部节点（时间线导演台、素材规划台、规划编码器、Omni 提示词桥、循环分段提示词等）的基础上，新增 6 个自有节点 + 大量 UI/管理增强。核心差异是**循环分段用 ComfyUI 官方 expand 递归展开实现**，不需要融合第三方 generic-loops 方案，ComfyUI 升级不受影响。

## 一、工作流对照

| 文件（本库重命名） | 上游原名 | 干什么 |
|---|---|---|
| `WhaleTrans-01-循环长视频-基础版.json` | `MiniMax循环长视频基础版示例工作流.json` | **本插件主入口**：循环分段长视频基础版 |

`_上游原始文件名/` 内另含原作者两条参考工作流（全功能合一完全体、时间规划+Prompt 生成），与本库 10 号文件夹同源，仅作参考。

## 二、相对 10 号（Songssx 原版）的增强

**循环与显存**
- WhaleTrans 3 节点循环系统：Loop / LoopVariable / AccumulateSaveVideo（累积保存视频，每次迭代追加帧，最后一次才编码）
- **全局 latent 缓存 + key 字符串引用**：避免 N 段迭代复制 N 份大张量导致显存爆炸
- H3 HIGH 二次采样引导（H3HighRefineGuide）：解决导演台条件下 3D 潜空间放大后二次采样尺寸不匹配
- H3 Latent 分辨率 / 空间缩放：支持 NestedTensor（视频+音频打包）；配 LBH-123-AI 3D latent 放大器 1.0x–4.0x（手动下载，放 `models/latent_upscale_models/`，基础版用 1.5x）

**分段管理**
- 批量提示词导入：粘贴分段提示词自动按顺序填入
- 框选成组：框选多段右键新建分组，文件夹式管理长视频，支持重命名/解散/移动
- 批量启用/禁用：小眼睛一键开关，只跑某几段调试
- 原音全链路锁定；分段单独保存，中断自动重置从第 1 段开始

**提示词辅助**
- @ 提及菜单快速插入素材引用；素材分类（人物/道具/场景/音频/音乐）
- 内置智谱 / xFlow / Ollama / 阿里云 / DeepSeek / 豆包 API + 10 条优化规则自定义

## 三、安装

- ComfyUI 0.35.1+；Releases 下载 zip 解压到 `custom_nodes/`，或 git clone
- 3D latent 放大器权重手动下载：HF `LBH-123-AI/Minimax_h3_latent_Upscaler`（推荐 fp16，约 691MB）
- H3 模型权重同 01 号文件夹，通用，不在库内分发
