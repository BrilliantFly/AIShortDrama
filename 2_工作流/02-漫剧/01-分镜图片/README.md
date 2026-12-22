# 01-分镜图片 · 后续出图现役工作流（2026-11-21 二次重组）

> 本目录是 `2_工作流/02-漫剧/` 下 **N4 出板的唯一现役目录**。
> **2026-11-21 二次重组（用户确认）**：后续出图**实际用 7 个工作流**，全部平铺在本目录
> **根下**并统一命名；5 个原版板卡原件与原子目录整体移入 `_备份/历史内容/_原版卡备份/`（**未删除、可回退**）。
> GUI 同步副本：`D:/ComfyUI-aki-v3.2/ComfyUI/user/default/workflows/01-分镜图片/`，结构一致。

## 一、后续出图用哪 7 个（现役清单）

| 序号 | 文件名 | 用途 / 产物 | 引擎与参数 | 路线 |
|---|---|---|---|---|
| 01 | `01-角色板-A1底板生成-ZImageTurbo.json` | 三视图底板排版，输出 `底板-脚全`（要求全身、露脚/鞋/地面） | Z-Image Turbo **bf16** · 8 / cfg 1.0 / res_multistep+simple | **A①** |
| 02 | `02-角色板-A2三参考换人-QwenEdit.json` | 消费 01 产物 + `ref_band_flat` / `ref_face_hd`，三参考换人锁脸，输出 `参考板-换人成品` | Qwen-Image-Edit 2509 · 20 / cfg 3.0 / euler / shift 3 | **A②**（接 A①） |
| 03 | `03-三视图-B独立电影合成-QwenEdit.json` | 独立电影感路线：三视图条 + 表情条 → `合成参考板` | Qwen-Image-Edit 2509 · 双 KSampler 20 / cfg 4.0 / euler / shift 3 | **B（独立）** |
| 04 | `04-场景板-1344x768-ZImageTurbo.json` | 场景板 `*-PLATE` | Z-Image Turbo int8_convrot · 1344×768 | 单图 T2I |
| 05 | `05-道具板-1024x1024-ZImageTurbo.json` | 道具板 `*-PAIR` | 同上 · 1024×1024 | 单图 T2I |
| 06 | `06-人像正面-832x1216-ZImageTurbo.json` | 人像正面参考 | 同上 · 832×1216 | 单图 T2I |
| 07 | `07-人像侧脸-832x1216-ZImageTurbo.json` | 人像侧脸参考 | 同上 · 832×1216 | 单图 T2I |

**为什么是这 7 个**：出图链只产 `IMG-*-SHEET`（角色板 / 三视图 / 表情板），
**不产** `PLATE`（场景板）、`PAIR`（道具板）、人像正/侧单图；这 4 类目前仍只有
Z-Image Turbo 单图板卡能出，且主干 `工作流底座/n5_zimage_single.json`（N5 每镜起始帧）
与它们同族（**板帧同源**）。因此角色板入口切到出图链，4 个板卡保留现役。

**命名规则**：`序号-用途-路线/规格-引擎`。`A1/A2` 表示串行两步，`B` 表示独立并行路线；
引擎后缀区分 Z-Image Turbo 板卡族与 Qwen-Image-Edit 编辑族，避免参数跨族套用。
仅改**文件名**，7 个 JSON **内容一字未改**（工作流内部 SaveImage 前缀仍是 `28张/0X-*`
或 `底板-脚全` 等，不影响使用与既有产物）。

## 二、路线真相（重要）

**不是 `01→02→03` 三步连跑**：01 → 02 是串行（02 的 `LoadImage #10` 明确消费 01 产物
`底板-脚全.png`）；**03 是独立并行路线**，从自己的 `LoadImage`（目标人物照片）重新开始，
与 01/02 无连线，输出前缀也不同。两条路线按需二选一，或分别出图后人工择优。
完整链路、模型清单、参数分族、输入图准备见 **`N4出图链-使用说明.md`**。

## 三、备份：`_备份/历史内容/_原版卡备份/`

| 内容 | 说明 |
|---|---|
| `01-角色板-1344x768.json` ~ `05-道具板-1024x1024.json`（5 个） | 原版板卡**原件**，原始命名与内容均未改。其中 `01-角色板` 已被出图链替换，仅作对照 / 回退；`02`~`05` 的能力由现役 `04`~`07` 承接 |
| `_原N4出图链-三视图/` | 原子目录整体搬入，含 3 个**原始命名** JSON（`v1版式` / `v8` / `电影v3`）与原 README |
| `README.md` | 备份说明与回退方法 |

出图链还有一份原始命名副本在 `2_工作流/01-基础源/06-QwenEdit-三视图/`（**源目录未改动**），
归档 `2_工作流/_备份/历史内容/归档/workflows/02-漫剧/01-分镜图片/` 另有 5 个 `28张-*` 同 MD5 副本。
**三重可回退**，需要旧命名时直接复制回来即可。

## 四、参数分族（三族互不可套用）

| 族 | 成员 | steps / cfg / sampler / scheduler | shift | 负向 |
|---|---|---|---|---|
| Z-Image Turbo 板卡 | 现役 01、04~07 + N5 `n5_zimage_single.json` | 8 / 1.0 / res_multistep / simple | 3 | `ConditioningZeroOut`，不加负向（2026-12-22 起 01 也已对齐） |
| Qwen-Image-Edit 编辑 | 现役 02、03、08 | 20 / 3.0~4.0 / euler / simple | **3.1**（2026-12-22 对齐官方） | 约 10 词（均已挂参考图+index_timestep_zero） |
| H3 高清主线 | `02-H3漫剧流程/02-r2v/通用02`（不在此目录） | 25 / 1.0 / BasicGuider / res_multistep+simple | 12–3 | — |

经验库 6.1「20 steps / cfg 4.0 / euler+simple / shift 3.0 / negative ≤10 词」属**第二族**，
不适用于本目录的 Z-Image Turbo 板卡，也不适用于 H3 视频主线。

## 五、与其他目录的关系

- `2_工作流/01-基础源/06-QwenEdit-三视图/`：出图链**来源**（专项能力备份），不改。
- `4_漫剧资产库/1_人物三视图/`：做漫剧时选角 / 锁脸 / 锁音色的**参考资产**（46 张三视图 + 提示词），是查表用的参考图，不是产线工作流。
- `工作流底座/n5_zimage_single.json`：N5 每镜起始帧模板，与现役 04~07 同族。
- `02-H3漫剧流程/`：出片工作流与出片脚本（按路线分 `01-fl2v/` `02-r2v/` `03-公共/`），与出图链无关。

## 六、怎么用

1. ComfyUI 侧边栏 Workflows → `01-分镜图片/`，直接点开 7 个现役 JSON（GUI 副本 MD5 一致）。
2. 路线 A：跑 01 → 输出改名 `底板-脚全.png` 放 `input/`；准备 `ref_band_flat.png` / `ref_face_hd.png` → 跑 02，得 `参考板-换人成品`。
3. 路线 B（独立）：换掉 03 的 `LoadImage` 目标人物照片 → 一次出三视图条、表情条、合成参考板。
4. 场景 / 道具 / 人像按 `图片提示词.md` 的 `PLATE` / `PAIR` 提示词分别跑 04~07。
5. 产物按 N0 契约落 `input/<项目>/{chars,scenes,props}/IMG-*.png`，再进 N5 / N9 的 `<Picture 2/3/4>`；跨图锁脸按需跑 `faceswap.py --mode board`。

⚠️ **辅助脚本缺失**：`prep_ref2.py` / `prep_ref3.py` / `n4_faceswap.py` 全库检索均无，
`ref_band_flat.png` / `ref_face_hd.png` 现阶段需手工准备（详见使用说明第三节）。
模型权重按用户口径**自行下载**，清单见使用说明第三节。

## 七、变更记录

- 2026-12-22 官方2511对齐改造（对照 ComfyUI 官方 2511 模板 + lightx2v Lightning）：
  - 01：负向长串 → `ConditioningZeroOut`（cfg1.0 下负向不参与计算）；补 `ModelSamplingAuraFlow shift 3`。
  - 02/03/08：加 `CFGNorm` + `FluxKontextMultiReferenceLatentMethod(index_timestep_zero)`（正负两路），
    shift 3.0 → 3.1；03 的三个编码节点统一转 `TextEncodeQwenImageEditPlus`；02 输出 latent 改 `GetImageSize` 动态跟随底板。
  - 02/03：加 `LoraLoaderModelOnly`（**旁路**，Lightning 8步 LoRA，下载后启用并改 8 步/cfg 1.0）；08 保持 20 步质量锚。
  - 2026-12-22 追加：LoRA `Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors`（810MB，ModelScope lightx2v 源）
    已下载至 `models/loras/`，02/03 节点**已启用**，KSampler 改 **8 步 / cfg 1.0**（cfg1.0 下负向自动失效）；
    改前状态备份在 `_备份/文件备份/*.bak-20261222-启用Lightning前`。08 保持 20 步质量锚。
  - 改造前原件：`_备份/文件备份/*.bak-20261222-official2511对齐`；GUI 副本已同步（MD5 一致）。
- 2026-11-21 首次定线：新增出图链子目录、部分替换（角色板入口切换，5 原 JSON 保留不删）。
- 2026-11-21 二次重组（本次）：用户确认「实际用的平铺到分镜图片下并合理命名、原版卡放备份」→
  5 原版卡 + 原出图链子目录移入 `_备份/历史内容/_原版卡备份/`；7 个现役平铺根下并统一命名；GUI 同步；
  全库文档口径同步，经验库追加 10.10。
