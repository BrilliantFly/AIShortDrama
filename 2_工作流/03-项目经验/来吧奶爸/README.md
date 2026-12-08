# 《来吧奶爸》EP01 · H3 导演台最终工作流（实际出片配置）

> 存档日期：2026-12-08。项目正文：`D:/剧本及分镜/来吧奶爸/`。四集同构，本目录冻结 EP01 定稿配置。
> 最终成片路线：r2v 参考主体生视频 + 音色参考（generate 档）；一采 576×1024 → 二采 lanczos 放大 896×1600。

## 为什么是一份，不是 13 份

H3 导演台是**一个**，导演台里的 `timeline_data.segments` 是 13 段的完整时间轴。实际出片时脚本按段提交（逐段渲染 + concat demuxer 拼接），因为 r2v 每段挂不同的参考图/音色，单次提交只能渲一段。本目录归档的是**合成后的完整导演台工作流**：一份工作流文件，节点 12 `MiniMaxH3Director` 含全部 13 段，节点 38 `MiniMaxH3DirectorRefine` 接二采放大链。

## 目录内容（4 个文件）

| 文件 | 作用 |
|---|---|
| `H3-来吧奶爸EP01-r2v-竖屏-一采576x1024-对白定稿-出片工作流.json` | **标清出片主件（二采前）**：ComfyUI GUI 可直接打开的最终出片卡。节点 12 已填入 540 字干净 scene bible + 13 段完整 `timeline_data`，对白四层写法 + S05/S08 加时长全部定稿（13 节点 / 11 连线）。**实际标清定稿成片就是它出的** |
| `H3-来吧奶爸EP01-r2v-竖屏-一采576x1024-二采896x1600-导演台完整工作流.json` | **高清二采主件**：在上面这张卡基础上接节点 38 `MiniMaxH3DirectorRefine`（15 节点 / 15 连线），一采 576×1024 → 二采 lanczos 放大 896×1600，音频 latent 原样保留 |
| `timeline_EP01_final.json` | 导演台真源：`route=r2v` + `timeline_data`（13 段，含 prompt / refs / refAudios / 帧网格） |
| `README.md` | 本说明 |

两张主件是**同一份 13 段 timeline**，区别只在是否挂 Refine 二采链：要标清快速出片用「对白定稿」，要高清用「二采放大」。切 generate/source 档另有 `_source-final.json`（17 段，见「复用边界」）。

## 主件内容要点

- **13 段 segments**：24fps，1615 帧 / 67.292s；S05 加长到 136 帧、S08 170 帧，其余 119 帧。帧网格遵循 17k+5（`ctx=22` 时 `length ≡ 0 mod 17`）。
- **一采参数**：576×1024（9:16，32 倍数）/ 25step / seed 101001 fixed / `timelineMode=prompt_batch` / `taskType=r2v` / `audioMode=generate` / 连续段重叠 22 帧。
- **二采参数（节点 38）**：`mode=upscale` + `lanczos` + `megapixels=1.4` → 896×1600；`seed_mode=inherit`；beta 调度 3 步 denoise；`enable_latent_chunking=True`。**音频 latent 原样保留，对白不受影响**。插件忽略自定义宽高，放大尺寸只由 megapixels + 一采比例决定。
- **资产三段式**：`<项目>/<类别>/<文件名>`，类别 frames/chars/scenes/props/voices；`refs[].index` 与 `refAudios[].index` 均 0 基；录屏/定版镜不挂角色定妆板。
- **对白四层写法**（全部经单段 A/B + large-v3 转写验收）：
  1. 官方 `<d>[Chinese] 逐字台词</d>`，禁元指令/说话人名；
  2. 表演括注与声音描述全部写在 `says:` **之前**，`</d>` 后只接画面动作；
  3. `</d>` 后写明「闭嘴 + 剩余时长无任何语音」防补话（S11）；
  4. 固定声音文字描述层（爸爸 `warm low male voice, measured unhurried delivery...`，妈妈 `clear mid-range female voice, level steady delivery...`），跨集一字不改。
- **台词字数 vs 镜头容量**：官方约 4.1 字/秒；S05/S08 原 119 帧装不下 → 加时长根治（ASR 错→全对）。

## 复用边界

- **复盘 / 教学**：直接打开「对白定稿」看二采前最终出片卡；打开「二采放大」看加了 Refine 链的高清导演台。
- **新项目不要直接改这里出片**：应从 `02-漫剧/02-H3漫剧流程/02-r2v/` 现役卡（含通用03 Refine）+ 新项目 timeline 重新构造。本目录冻结的是本项目当时的配置与文案，不是新模板。
- **EP02–EP04**：沿用同一对男女主时，声音描述层与定妆板跨集复用；台词超载镜参见 `小说/005-节奏审计.md`。

## 本项目踩坑 → 经验库锚点

| 现象 | 结论 / 锚点 |
|---|---|
| 3371 字设定塞 `global.prompt` → 串台/复制人/自烧字幕 | 清成 540 字场景锚点；r2v §5.20 / 公共库 §69 |
| 方言元指令被念出来 | 官方 `<d>` 标签；r2v §5.21 / 公共库 §70 |
| 20s 只转首句 | 逐句转换 + d 标签数量校验；r2v §5.21 |
| 多次生成内容不同 | 换 seed / 改 global.prompt / 切音频档；本地同栈同 seed 逐帧复现。r2v §5.22 / 公共库 §70 |
| 男主赶词、吞字 | 台词字数 vs 4.96s 容量错配，加时长（S05 136 帧 / S08 170 帧）；方案 1A |
| `</d>` 后文字被念 | 括注移到 `says:` 前；r2v §5.24 / 公共库 §72 / 总手册 §18.14 |
| 话说完嘴还在动、模型补话 | 静音句；r2v §5.25 / 公共库 §73 / 总手册 §18.15 |
| 跨集声音漂移 | 固定声音文字描述层；r2v §5.26 / 公共库 §74 / 总手册 §18.16 |
| SaveVideo 只落首段 | minimax_seg_export 分片 concat demuxer + `-c copy` |
| 4step 糊/无声 | 25step |
| 二采 2.4MP/1.8MP OOM 静默回退一采 | CPU float32 整段分配上限；定档 megapixels=1.4；r2v §5.27 / 公共库 §75 |
| 全片二采 S06 卡死 | safe-delete 50 次/turn 阈值触发（缓存 .tmp 删除失败→FAIL_CLOSED），非参数问题；分批复跑 |
| 路线选型：generate vs source | generate 档音色模仿（成片路线）；source 档 IndexTTS2 真声 fully_copy（逐字可靠但口型/尾音问题），17 段结构另存 `_source-final.json` |

## 出片状态（截至 2026-12-08 22:15）

- 定稿标清成片：`EP01-正式片-generate档-括注前置+静音句+声音描述-final.mp4`（76.0s / 13.08MB）。
- 高清二采全片：已渲染 S00–S05 六段（896×1600），S06 因环境 safe-delete 阈值卡死，用户要求暂停；未拼接全片。
- 前 6 段高清预览：`EP01-高清二采-前6段预览.mp4`（34.2s / 11.81MB），目检锐度提升明显、无伪影。
- 恢复路径：重启 ComfyUI 清队列 → `runSelection=[6..12]` 补渲 → concat 拼接；建议分两批、批间重启规避阈值。
