# 04-换脸与角色一致性 · 工作流卡速查

> 更新时间：2026-11-29
> 定位：分镜/关键帧/视频的人物身份一致性工具箱。四张卡按「改动强度」从小到大排列。

| 卡 | 机制 | 改动强度 | 适用 |
|---|---|---|---|
| 01_inswapper_参考脸换脸_图片版.json | ReActor + inswapper_128，只换脸不动其他 | 最小 | 构图、姿势都对了，只差一张脸 |
| 02_inswapper_参考脸换脸_视频版.json | 同上，视频版 | 最小 | 成片段落内的脸修正 |
| 03_脸模批量复用_一角色全片锁脸.json | 脸模批量套用 | 批量 | 全片同一角色统一锁脸 |
| 04_QwenEdit2509_三参考锁身份_静帧重生成.json | Qwen-Image-Edit 2511 三参考（构图底图 + 男角三视图 + 女角三视图） | 中（可换脸+发型+服装） | 分镜静帧人物身份整体修正（重生成级） |

## 04_QwenEdit2509_三参考锁身份_静帧重生成.json（2026-11-29 更新）

- **来源**：未说出口 EP001 分镜重生成实战链（`_regen_v2.py` → `_regen_v4_sheet.py` 固化），案例 SHOT-005/008。
- **★ 原流程参考图顺序（严格照此，否则人物会错）**：图片1 构图底图（本镜分镜帧）／图片2 **男角三视图 IMG-SHENYU-SHEET**／图片3 **女角三视图 IMG-LINWAN-SHEET**。用双角色三视图（不是身份板单张），与原始 frames_v2 一致。
- **★ 最大的坑：禁止回喂**——QwenEdit 输出写回 input/frames 后再当底图跑，会产生霓虹色彩伪影（确定性，非硬件）。每次重生成前必须先用 Z-Image Turbo 重出干净底图，再跑本卡。
- **latent 通路**：VAEEncode(底图)（与 02-角色板-A2 的 EmptyLatent 整图重生成不同，本卡为构图保持服务；EmptySD3LatentImage 保留备用）。
- **参数族**：Qwen-Image-Edit 2511 —— 20 步 / cfg 3.0 / euler+simple / shift 3.1 / 负向约 10 词且**不放颜色词**（不可跨族套用到 Z-Image Turbo 或 H3 视频主线）。
- **2026-12-22 官方2511对齐**：模型链改为 `UNET(2511 fp8mixed)→Lightning LoRA(旁路)→AuraFlow(shift 3.1)→CFGNorm→KSampler`；正负两路 conditioning 均经 `FluxKontextMultiReferenceLatentMethod(index_timestep_zero)` 注入参考latent；负向升级 `TextEncodeQwenImageEditPlus` 并挂底图。Lightning 启用方法与 02/03 号卡相同（8步/cfg1.0）。改造前原件在 `_备份/文件备份/`。
- **denoise 规则（关键教训）**：锁身份/换脸必须 **1.0**（<1.0 换不动脸），姿势表情靠正向逐字锁定兜住；轻编辑（光照/小物件）用 0.5~0.66。
- **身份锚点写成三视图里的真实形象**：林晚=深棕高马尾+空气刘海+米白针织背心+白衬衫棕领带+棕百褶裙；沈屿=黑中分长发+银耳线+深蓝西装棕领带。
- **模型依赖**：`diffusion_models/qwen_image_edit_2511_fp8mixed.safetensors`、`text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors`（type=qwen_image）、`vae/qwen_image_vae.safetensors`。
- **示例图已就位**（ComfyUI input）：`未说出口/frames/SHOT-EP001-005.png`、`未说出口/chars/IMG-SHENYU-SHEET.png`、`未说出口/chars/IMG-LINWAN-SHEET.png`，打开即可跑。
