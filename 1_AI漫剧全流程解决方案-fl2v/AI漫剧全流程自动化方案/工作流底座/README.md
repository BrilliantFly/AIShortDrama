# 工作流底座 —— fl2v 出片底座（2026-11-29 专属化）

> **本目录是 `1_AI漫剧全流程解决方案-fl2v` 的装配基底。fl2v 是本路线唯一出片方式。**
> 2026-11-29 前本 README 是 r2v 视角（三个 r2v 底座 + `--dual` 双档设计），已按 EP001 完整实跑重写为 fl2v 专属版。

## 一、fl2v 底座怎么选（只有一个）

| 文件 | 步数 | 分辨率 | 声音模式 | 用在什么镜头 | 单段耗时 |
|---|---|---|---|---|---|
| **H3-通用00-快出预览-fl2v-12step-960x544** | **12** | **960×544** | `audioMode='generate'` | **全部镜头**（含对白镜）。fl2v 无"预览/出片"双档——12 step 即出片档 | 约 2 min/段 |

**规格锁定，不得改动**（EP001 实测）：

- **960×544 / 12 step 是唯一验证过的组合**。试过 1344×768 / 25 step → **首帧身份漂移**，且保存输出始终回落 960×544（等于白折腾）。
- **8 step 已验证失败**（见 `.bak-v1-LoRA失败` 备份），不要为提速下调。
- fl2v 用 `output.mode='fixed'`（指定宽高）；`long_edge` 会按源图长边自适应，长边 ≤848 的源图会降分辨率。

**目录内的 r2v 底座（通用01/02/03/04）是历史资产，本路线不用**：
- `H3-通用01-快出预览-r2v-4step-960x544.json`
- `H3-通用02-高清主线-参考音色对白-r2v-25step-1344x768.json`
- `H3-通用03-二采精修-refine-25step-1344x768.json`
- `H3-通用04-对白原声-source-25step-1344x768.json`

保留它们是因为 `1_AI漫剧全流程解决方案-r2v` 目录仍以它们为底座（Ref2VA 官方语义路线）。**fl2v 路线不要拿它们当底座改**——r2v 走 `ref_image_0~3` 语义条件逐帧重画，会丢掉首帧像素锁、身份漂移（EP001 同期 r2v 实测：003/009 段角色变店员/陌生人、002/004 段构图并排漂移，多次重渲未收敛）。

## 二、fl2v 底座的必要配置（缺一不可）

| 配置 | 值 | 缺失后果 |
|---|---|---|
| `segments[].genImage.imageFile` | 相对 `input/` 的**全路径**，如 `未说出口/frames/SHOT-EP001-005.png` | 报 `Generation segment image could not be loaded` |
| `segments[].refAudios[].audioFile` | 角色音色 wav（`refAudios[0]` = `<Audio 1>`） | 音色随机 / 不开口 |
| `output.audioMode` | `generate` | 无音轨 / 无人声 |
| `output.continuityEnabled` / `continuityOverlapFrames` | `true` / `9` | 单段提交时实际 OFF（索引 0 无 prev 段），属预期 |
| `global.sourceWidth` / `sourceHeight` | 与输出一致 | 分辨率回落 |

**台词句写法（唯一标准）**：

```
Spoken dialogue, spoken verbatim in Mandarin Chinese by SHENYU: 「你还是加两块。」 using voice reference <Audio 1>.
```

- 缺 `in Mandarin Chinese` → **念成韩语**（EP001 13 句全片实测）
- 用 `On-screen dialogue` → **台词被烧进画面像素**（随机 2/13 段中招）
- 禁中文元指令词紧贴台词（元指令会被 TTS 念出）

## 三、无台词段（环境镜）必须后期静音化

`audioMode='generate'` 下**无台词段也会吐音频**，无台词文本锚定就自由发挥出韩语/乱语碎词。

- ❌ `audioMode='mute'` —— 触发 SaveVideo `[Errno 12] Cannot allocate memory`（av 无音频流编码 bug），实测三段全失败
- ❌ 只写 `Audio: none` —— generate 模式仍生成，模型仍自由发挥
- ✅ **后期 ffmpeg 换静音**：`ffmpeg -i in.mp4 -f lavfi -i anullsrc=... -map 0:v -map 1:a -c:v copy -c:a aac -shortest out.mp4`（画面零改动、零重渲）

## 四、官方 fl2v 机制要点（源码级，2026-11-29 核验）

| 项 | 结论 |
|---|---|
| **首选 schema** | 官方推荐 `timeline.shots[]`（`startImage`/`endImage`/`durationSec`），legacy `segments[]` 仍支持。**当前维持 `segments[]`** —— `shots[]` 会把帧数 snap 到 `17k+5`，段长全变，字幕/拼接/音频对齐要全部重算 |
| **锁帧句** | `reinforce_fl2v_prompt()` **不再注入**任何硬锁提示（关键帧已 latent 硬锁）。**中文锁帧句会被官方剥离，等于白写**；英文那句属冗余，可留 |
| **音色** | fl2v 分支 `ref_audios = None`（`executor_core.py:211`）——**不注入真实音频波形**，音色靠 `<Audio N>` 文本标签引导模型自生成。F0 实测：性别分层清晰（男 105–114Hz / 女 180–229Hz），数值不贴参考（资产 134/323Hz） |
| **continuity** | fl2v 在支持列表内，但 `pinned` 条件是 `seg.index > 0` → **单段提交显示 OFF**，非 bug |
| **尾帧** | `endImage` 是软约束，治本靠拆段；尾帧取上段成片按时间点抽（人物仍在、构图已推进） |
| **负向词** | 官方默认 `bad video`，建议另加本镜专属负向词 |

## 五、四处字节一致（2026-11-21 MD5 核验，以 `2_工作流` 现役库为权威）

- 现役权威：`<资料库根>/2_工作流/02-漫剧/02-H3漫剧流程/`（改这里；根目录名末尾含零宽字符 U+200C）
- 主干装配底座：本目录（`csv_to_timeline.py` 的 `DEFAULT_WORKFLOW` 默认指向此处）
- GUI 同步副本：`D:/ComfyUI-aki-v3.2/ComfyUI/user/default/workflows/02-H3漫剧流程/`（侧边栏直接可见）
- 归档镜像：`<资料库根>/2_工作流/归档/workflows/02-漫剧/02-H3漫剧流程/`（勿用）

> 历史路径 `D:\ComfyUI资产\1-工作流\01-通用-H3\` 实测不存在，勿照抄（2026-11-21 勘误）。

### 工作流修改顺序（用户规定，强制 · 2026-11-21）

> **规定原文：如果修改工作流，先修改工作流下的工作流（现役权威库 `<资料库根>/2_工作流/`），然后再同步到工作流底座（本目录）。**

1. 第一步改 `2_工作流\02-漫剧\`（或 `01-基础源\`）下现役工作流；
2. 第二步把改后的文件同步到本目录，保持与权威库**字节一致**；
3. 涉及 GUI 使用时，第三步同步 `D:\ComfyUI-aki-v3.2\ComfyUI\user\default\workflows\` 下对应副本；
4. **禁止反向操作**（直接改底座或只改底座），**禁止只改一处不同步**。

### 项目卡归属（用户规定，强制 · 2026-11-22）

> **规定原文：项目卡工作流放在5漫剧里面，项目生成的工作流放5漫剧（不包括底座工作流），除非新增、修改工作流，不然一般02工作流一般不变。**

- 项目卡（项目/剧集专属工作流，如 `H3-EP001-出片-*`）归 `<资料库根>/5_漫剧/<项目名>/工作流/`。
- **底座工作流例外**：本目录下的通用卡不迁，仍是 `csv_to_timeline.py` 的 `DEFAULT_WORKFLOW` 默认装配基底。
- `2_工作流/02-漫剧/02-H3漫剧流程/` 只放通用工作流，非新增/修改不动；日常生产只读不改。

## 六、N5 逐镜出帧模板（与上面 H3 出片底座不是一回事）

下面两个是 N5「分镜表 → 起始帧 PNG」的**出图**模板，供 `frames_from_shotlist_comfy.py --workflow-template` 使用：

| 模板 | 用途 | 本机可否实跑 |
|---|---|---|
| `n5_zimage_single.json` | **本机默认**。Z-Image Turbo 单阶段（8 step/cfg1/res_multistep+simple/shift3）。`_single_stage=true` → 脚本只跑 stage0，四段重组 prompt 直接出最终帧，不跑 2511 pass1/pass2、不挂板 | ✅ 已验证结构（源自 N4-03 场景板 11 节点） |
| `n5_three_stage_skeleton.json` | 有 Qwen-Image 2511/2512 的环境的三阶段骨架（Stage0 T2I → Pass1 锁身份/空间 → Pass2 锁服装/站位）。节点 ID 是占位，需按真实 `/object_info` 补齐 | ❌ 本机无 2511，仅供搭建对照 |

占位符：`{{PROMPT}} {{SEED}} {{FILENAME}} {{IMAGE_1}} {{IMAGE_2}} {{IMAGE_3}} {{OUTPUT_NODE}}`。
seed 由 shot_id 派生（全量跑与 `--only` 单镜重跑一致，可复现）。

> **fl2v 的关键红利**：出片阶段只吃「每镜一张首帧」，所以**静帧锁脸是唯一有效的身份防线**——N5 出的图必须锁死，视频阶段没有修脸空间。**严禁**在视频阶段用换脸、身份板、纯文生图替代首帧，那等于放弃 fl2v 的全部优势。

## 七、常见坑（实战沉淀）

1. **改了 prompt 没出新文件**：prompt token 完全一致会触发整图缓存，微调几个字打破。
2. **中文 negative 对 H3 几乎无效**：重要的禁项要写进正向 prompt（模板已内置）。
3. **首帧里的元素会被忠实放大**（血迹、绷带、并肩构图）：出片前先审起始帧素材。
4. **`EXACTLY-N` 的人数必须按真实首帧核对**，不能按剧本文本猜——首帧 2 人、prompt 写 1 人 = 复制人。
5. **段长 vs 台词时长**：对白镜的段必须 ≥ 台词朗读时长，否则音轨被截断（实测：7.3s 台词放进 5.17s 段，结尾被切）。
6. **段长 ≤144 帧**，≥209 帧必漂；长段按 `5+17n` 拆两段，B 段首帧从 A 段成片按时间点抽。
7. **SaveVideo 的 mp4 写完需要几秒**（moov 延迟写入），刚跑完看到 0 字节/48 字节先等几秒再看；可靠成片在 `output/<项目>/<分组>/SHOT-<镜号>_*.mp4`。
8. **多版本抓片**：同一镜号多次重渲会有 `_00003_` / `_00004_`，字典序取第一个会抓到旧版——合并脚本必须用 `--latest`（按 mtime 取最新）。
9. **改段长会移动整条时间轴** → 字幕 SRT 与拼接参数必须同步重算。
10. **脚本 import 失败**：`render_submit` / `concat_xfade` 已拆到 `1_AI漫剧全流程解决方案-fl2v` / `-r2v` 两个目录，按路线选对 `sys.path`；`av` 模块在 `D:/ComfyUI-aki-v3.2/python/python.exe`。

---

**配套文档**：
- 操作手册：`../H3-vibe-生产线操作手册.md`（第 2bis 章「fl2v 实战专章」）
- 经验库：`7_经验库/未说出口EP001_fl2v实战经验_20261129.md`
