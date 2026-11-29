# -*- coding: utf-8 -*-
"""在 N17 之后插入 fl2v 专属实战章节（EP001 全链验证 + 官方优化项）。"""
import io

F = r"D:\AIShortDrama\1_AI漫剧全流程解决方案-fl2v\AI漫剧全流程自动化方案\H3-vibe-生产线操作手册.md"
src = io.open(F, encoding="utf-8").read()

anchor = "\n---\n\n## 3. drama 产物 → vibe 输入契约 ★"
if anchor not in src:
    raise SystemExit("锚点未找到")

block = """
---

## 2bis. fl2v 实战专章（EP001 全链验证 · 2026-11-29）

> 本章是 **fl2v 路线的实战落地细则**，全部结论来自《未说出口》EP001 十六段全链实跑（30min32s 重渲 + 合并 + 转录 + 逐帧审片），并经 H3 源码交叉核验。
> 配套文档：`7_经验库/未说出口EP001_fl2v实战经验_20261129.md`。

### 2bis.1 一条完整的 fl2v 段落是怎么长的

| 位置 | 内容 | 写法 |
|---|---|---|
| ① 首句 | 画面描述（英文或中文均可），交代景别、机位、人物、动作、道具 | 「Close-up, 35mm, shallow depth of field. The man in the grey coat lifts a paper cup...」 |
| ② 人数锁 | 与首帧**实际人数一致** | `EXACTLY TWO people in frame.` |
| ③ 台词句 | 对白（**必须含语种锚点**） | `Spoken dialogue, spoken verbatim in Mandarin Chinese by SHENYU: 「你还是加两块。」 using voice reference <Audio 1>.` |
| ④ 音频声明 | 环境音 | `Audio: coffee shop ambience, light rain against the window.` |
| ⑤ 负向词 | 官方默认 `bad video`，可加本镜专属 | `bad video, duplicated face, extra limbs` |

**单段一条台词**，台词写完不再加第二个 `Spoken dialogue`（多句会串音、模型分配不清）。

### 2bis.2 对白四件套（缺一不可）

| # | 项 | 落点 | 缺失后果 |
|---|---|---|---|
| 1 | 台词文本 | `segments[].prompt` 内，英文指令 + 中文引号直引 | 没人说话 / 念成别的内容 |
| 2 | **语种锚点** | 同句内 `in Mandarin Chinese` | **被念成韩语**（EP001 全片 13 句实测） |
| 3 | 音色引用 | `refAudios[].audioFile` + prompt 内 `<Audio N>` | 音色随机 / 全片同一音色 |
| 4 | `output.audioMode` | `generate` | 无音轨 / 无人声 |

**关键区分**：`refAudios` 提供的是**音色身份标识**，不是音频波形。fl2v 分支不会把音频送进模型条件（`executor_core.py` 第 211 行 `ref_audios = None`），模型是**看着标签自己生成**一段符合描述的男声/女声。所以：

- **能控的**：性别、音色大致气质（写 `<Audio 1>` 对应男声、`<Audio 2>` 对应女声即可稳定复现）。
- **控不了的**：音色的精确频谱、语速、逐句情绪。EP001 实测：资产沈屿 F0=133.9Hz，生成段 105–114Hz；资产林晚 F0=323.2Hz，生成段 180–229Hz——**性别分层清晰、数值不贴参考**。
- **想要逐字贴真声**：走 source 档（通用04）+ 后期 mux 桥接，或 N14A 的 IndexTTS2 + LatentSync 路线。

### 2bis.3 无台词段的正确处理（韩语碎词根治）

**现象**：fl2v + `audioMode='generate'` 下，**没有台词的环境镜也会吐音频**，且因为没有台词文本锚定，模型自由发挥 → 冒出韩语/乱语碎词（EP001 实测 3 个环境镜段冒出「Ma의」「那gamaitis」「My goddess」「有noitis」）。

**三种方案的实测结论**：

| 方案 | 做法 | 结论 |
|---|---|---|
| ❌ `audioMode='mute'` | 节点层硬关语音 | **不可用**：触发 SaveVideo `[Errno 12] Cannot allocate memory`（av 无音频流编码 bug），EP001 三段全失败 |
| ❌ 只写 `Audio: none` | prompt 层声明无音 | **无效**：generate 模式仍强制生成，模型仍自由发挥 |
| ✅ **后期替换音轨为静音** | 画面照常出片，拼接前 ffmpeg 把该段音轨换成静音 | **推荐**：`-c:v copy`（画面零改动、零重渲）+ `anullsrc`；EP001 实测音轨 −160dB 全静音、台词段 −0.2dB 正常 |

**落地脚本**：EP001 为 `分镜/out/静音化处理.py`；通用做法是把无台词段复制到独立目录，ffmpeg 加 `anullsrc` 音轨，合并时指向该目录。

### 2bis.4 字幕规范（强制）

**问题根源**：画面里出现"有的镜有字幕、有的没有"——那**不是字幕轨**，是模型把台词**画进了画面像素**。根因是台词句里的 `On-screen dialogue`：`On-screen` 被模型的文本编码器理解成"显示在屏幕上"，触发文字渲染。而文字渲染是不稳定能力，同样措辞有的段成功画出字、有的画不出来（EP001 实测 13 句里随机 2 句中招，表现为 18s 与 44s 两处）。

**规范（两条，缺一不可）**：

| 层 | 做法 |
|---|---|
| **生成端** | 台词句一律写 `Spoken dialogue, ...`，**禁用 `On-screen`**。已中招的段必须重渲（只改 prompt 不改文字渲染行为的随机性）。 |
| **后期端** | **字幕一律后期统一加**，不让模型烧字。用转录时间戳生成 SRT → `burn_subtitles.py` 烧录（白字 + 黑描边、底部居中、原音轨保真）。 |

**`burn_subtitles.py` 的三个 av16 坑（照抄即可，别重踩）**：

1. `out.add_stream('libx264', rate=fps)` —— `rate` 必须是 `Fraction`，传 float 会报类型错。
2. `float(vs.time_base.den)` —— `time_base` 是 `Fraction`，**没有 `.den`**；正确写法 `float(pts * float(vs.time_base))`。
3. **音轨复制必须用单 demux 循环** —— 先 `inp.decode(vs)` 消费视频流后再 `inp.demux(audio)` 会耗尽 demux 流，**音轨直接丢失**。正确写法：`for packet in inp.demux():` 分流，视频包解码后编码，音频包直接 mux。

> ffmpeg 若是精简构建（imageio-ffmpeg 自带版）**没有 `drawtext` / `subtitles` / libass 滤镜**——此时只能走 PIL 逐帧画字 + av 写回（本节脚本即此实现）。

### 2bis.5 多版本抓片（合并期常见事故）

同一镜号多次重渲会产生 `SHOT-005_00003_.mp4` / `SHOT-005_00004_.mp4` 等多个文件。**字典序取「第一个」会抓到旧版**——EP001 曾因此把 seg007 的旧版拼进成片（人物是旧的）。

**规则**：合并脚本一律用 **`--latest`**（按 mtime 取最新）。本仓库的 `concat_xfade.py` 已加 `--latest` 参数。

### 2bis.6 拼接与时间轴

| 项 | 值 |
|---|---|
| 画面转场 | `xfade=transition=fade:duration=0.35` |
| 音频交叉 | `acrossfade`（时长同上） |
| 段数 | 16 段 |
| 成片规格 | 960×544 / 24fps / 58.62s / AAC 32kHz stereo |

**时间轴纪律**：段边界 = 段帧数 / 24 累加，叠化 0.35s 会让每段实际起点前移 0.35s。字幕时间轴**以转录时间戳为准**（实测语音紧贴段边界），不要用段边界直接推算。

### 2bis.7 官方 fl2v 优化项核查结论（2026-11-29 源码核验）

| 官方项 | 源码位置 | 结论 / 是否值得做 |
|---|---|---|
| **`shots[]` 首选 schema** | `fl2v_timeline.py` 头部注释 + `_normalize_shots()` | **暂不迁移**。`shots[]` 会按官方公式把帧数 snap 到 `17k+5`（`_duration_to_minimax_frames`），段长全变 → 字幕时间轴与拼接参数必须全部重算。legacy `segments[]` 仍完全支持且帧数按请求值精确生成（102 帧 = 4.25s）。**除非要做长视频自动分段，否则维持现状。** |
| **帧数 `17k+5` 对齐** | `_duration_to_minimax_frames()` | 仅作用于 `shots[]` 路径。当前 legacy 路径**不 snap**，与我们的 SRT 对齐。若未来迁移需同步改字幕。 |
| **`reinforce_fl2v_prompt()` 不再注入锁帧句** | `fl2v_timeline.py` | **重要**：官方认为关键帧以 latent 硬锁，prompt 只写用户描述。我们手写的英文锁帧句（"The provided first frame is the exact pixel starting point..."）属**冗余**——可保留（实测稳定）但不是必需；**中文锁帧句（"完全保持首帧"）会被官方剥离，等于白写**。 |
| **`output.mode` = fixed / long_edge** | `build_fl2v_director_plan()` | 用 `fixed`（960×544）。`long_edge` 会按源图长边自适应，长边 ≤848 的源图会降分辨率。 |
| **`continuityEnabled` / `continuityOverlapFrames`** | `segment_continuity.py` + `executor_core.py:556` | fl2v **在支持列表内**（"t2v/i2v/fl2v/r2v/v2v/rv2v"）。但**单段提交时显示 OFF**——因为段索引 0 没有"上一段尾帧"可接力。多段放进**同一 timeline 一次提交**才会启用 latent 接力。EP001 为逐段独立提交（便于单段重渲），故 OFF 属预期。 |
| **`runSelection` 选跑** | `executor_core.py:543` | 支持勾选只跑部分段，**本路线用不上**（逐段独立提交更利于返工）。 |
| **`endImage` 尾帧软锚** | `_build_fl2v_endpoint_source()` | 尾帧取上一段成片按时间点抽（人物仍在、构图已推进）。**是软约束，治本靠拆段。** |
| **负向词默认 `bad video`** | `fl2v_timeline.py:DEFAULT_FL2V_NEGATIVE` | 保留默认，另加本镜专属负向词（如 `duplicated face`）。 |
| **fl2v 不注入真实音频** | `executor_core.py:211` | **已确认**：`ref_audios = None`。见 2bis.2。 |

### 2bis.8 本轮踩坑清单（照着避）

| # | 坑 | 正确做法 |
|---|---|---|
| 1 | 台词被念成**韩语** | 台词句加 `in Mandarin Chinese` |
| 2 | 中文元指令词（"台词逐字为"）被念出来 | 改用全英文指令 `Spoken dialogue, spoken verbatim...` |
| 3 | 画面随机出现烧录字幕 | `On-screen dialogue` → `Spoken dialogue`；字幕一律后期统一加 |
| 4 | 无台词段冒韩语碎词 | 后期替换音轨为静音（**不要**用 `mute` 模式，有节点 bug） |
| 5 | 合并抓到旧版片段 | 合并用 `--latest` |
| 6 | 改分辨率/步数导致首帧身份漂移 | 锁定 960×544 / 12 step |
| 7 | 人物在视频阶段变了 | 回 N5 重出静帧，**不要**在视频阶段换脸/加参考板 |
| 8 | 音色不对 | `<Audio N>` 编号与 `refAudios` 下标对齐；fl2v 只能控性别与气质 |
| 9 | 段长改动后字幕全错位 | 改帧数后必须重转录 + 重生成 SRT |
| 10 | 脚本 import 失败 | `render_submit` / `concat_xfade` 已拆到 `1_AI漫剧全流程解决方案-fl2v` / `-r2v` 两个目录，**按路线选对路径** |

"""

src = src.replace(anchor, block + anchor, 1)
io.open(F, "w", encoding="utf-8").write(src)
print("OK: 已插入 2bis fl2v 实战专章")
