---
name: produce
description: 在创作者明确确认后执行图片/视频/TTS/配乐生产任务，把结果与精简运行记录落回项目。用户提出"生成这张图/这段视频/这句配音/配乐/开始跑图跑视频"时使用；不创作提示词/镜头/台词，绝不把预览或既有接受状态当本次付费确认。
source_skill: vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-produce
merged_from: drama produce
cinema_element: 技术执行
---

# S13 · 媒体生产

> 从 drama `short-drama-produce` 原样拆出。这是**硬闸门 skill**，职责单一：按已确认提示词跑媒体。

## 输入 / 输出

- 读：`视频提示词.md`、`图片提示词.md`、`shotlist.csv`
- 写：媒体素材/ + 精简运行记录
- 门禁：`--gate frames` / `--gate assemble`

## 硬闸门（不可绕过）

四步，顺序不可合并（drama produce 原文）：
1. 建立有边界 job；
2. `prepare` 展示完整预览；
3. 等创作者**看到这份预览之后**明确确认——"继续/都做完/预算没问题"、上游已接受、之前确认过另一版，**都不算本次生产确认**；
4. `run`。成功或失败后再次执行都必须重新确认（防失败重试产生第二笔费用）。

**逐镜帧类批量出图另受 C10-b 逐镜站位粗图门约束**（规则源：`05-视觉资产/SKILL.md`，2026-12-06 补）：锚定帧过审后先出站位粗图批 → 拼粗审总览（只审站位/景别/构图/结构元素）→ 人工通过后才转正进换脸/放大；turbo 快路线粗图=正式候选同批转正，不重跑两次。站位粗审未过，视频生产链不放批。

### C12 视频 prompt 契约门（2026-12-10 补，明明知道相思苦）

**规则：视频提交导演台前，必须先跑 prompt 契约机器自检；不过不放批、不提交。** 把创作者试跑抓到的两处问题前置成机器门（与 C0/C11「先自检后审核」同构）。

1. **自检脚本**：`SKILLS/check_video_prompt_contract.py`（fl2v/r2v 通用，接 N10 gates），回归 `SKILLS/video_prompt_contract_tests.py`（16 项）。
2. **机器判据（FAIL-closed）**：①N12 六段式元描述标记残留（`<Picture N>`/`<Subject N>`/`subject_definitions:`/`retention_analysis:`/`cast reference sheet`/`identity locked per panel`/`fully_preserved`/其余段名）；②中文台词烧字指令（`台词逐字为`/`口型与台词`）；③缺禁烧字尾句（`No text`/`no watermark`/`subtitles burned`/`added in post`）。`detailed_description:` 段名残留、`「」`台词缺 Spoken dialogue 表述只 WARN。
3. **视频层适配不算违反**：N12 六段式源 prompt 经 `video_prompt()` 只取 `detailed_description` 动作段、台词转 `Spoken dialogue`、追加禁烧字尾句后——这是正确的视频层适配（身后撑伞验证做法），不改 N12 已 PASS 源文档。门拦的是「没做适配直接喂源 prompt」。
4. **不可机检、留人工**：模型自由生成的画面内文字（如 S101 手机弹窗的韩文 UI——H3 文字弱点，剧情需要屏幕内容，后期 UI 覆层解决，不锁黑屏）。脚本只拦源 prompt 里可机械判定的元描述/烧字指令，不冒充画面理解。
5. **为什么补**：相思苦视频试跑中，S006 首跑把整张 CAST 四角色表画进画面（F73），二跑把中文台词「没的事。」烧进画面（F74），均因 N12 六段式元描述/台词指令被导演台当画面内容渲染。当时靠人工抽帧发现，本门把这两条契约锁进 FAIL-closed，防下个项目整批烧卡后才发现。权威根因见 `7_经验库/视频层prompt契约与文字弱点_20261210.md`。
6. **用法**：`check_video_prompt_contract.py --timeline <timeline_*.json 或 api_*.json，可多传/传目录>` 或 `--shot-file <prompt.txt>`；报告落 `_视频prompt契约机器自检.json`。

### C12-a 字幕↔语音同源权衡规则（2026-12-11 补，本次记录不重跑）

**规则：对白镜的「画面烧字」与「H3 原生普通话语音」是同一份 verbatim 中文台词文本的两个副产品，此消彼长——生成前必须二选一，不得事后两全。**（创作者 2026-12-11 裁决：本次《相思苦》**保持现状、不执行**，仅固化为后续项目规则。）

1. **同源机理**：verbatim 中文台词喂 H3 → ①被当画面文字烧成字幕（错字连篇）；②TTS 拿它当朗读稿 → 普通话语音。去掉 verbatim → 字幕消失，但 TTS 失去朗读稿 → 语音变外语（听感非普通话）。**同源同开关，无 prompt 层两全解。**
2. **两条互斥路线（视频层生成前裁决）**：
   - **路线 V（原生普通话优先，默认）**：保留 verbatim → 生成视频即普通话语音 ✓，烧字 20+ 镜 ✗ → 烧字全部列入**后期 inpainting 擦除工单**（逐镜定位字幕框 + 逐帧修复，动态镜有痕风险），擦净后剪辑层再加正确字幕。适合"生成即普通话、不另做配音"的片子。
   - **路线 P（画面干净优先，需明确点名）**：去 verbatim → 无烧字 ✓，语音是外语 ✗ → 后期用**角色参考音频做普通话配音 mux** 覆盖外语轨（参考音频：`7_经验库` 记录的角色声音准备流程）。仅当创作者明确接受"生成时非普通话、靠后期配音"时走此路。
3. **默认裁决（2026-12-11 创作者修正）**：**无明确相反要求时一律走路线 V——保证生成视频就是普通话**；只有创作者明确说"接受生成时外语、后期配音"才走 P。
4. **契约联动**：走 P 时起始帧 `clean_desc()` 与视频 `video_prompt()` **都不得含 verbatim 台词**（缺一即烧字，F80 三层根因）；走 V 时两处都保留台词但接受擦除工单。
5. **不可机检项**：语音语言（普通话/外语）机器门判不了，必须人工听审抽验；烧字镜数量按镜型预警、以复扫画面定论。
6. **本次处理（2026-12-11）**：《相思苦》保持 F80 治本链后现状——路线 P 的画面（无 verbatim、烧字 8 镜残余幻觉）+ 原生语音为外语；**本次不重跑、不擦字幕、不配音**，残余 8 镜与语音问题留待进入剪辑层时一并处置（届时若选 V 需重跑 + 擦除工单；选 P 则在配音环节 mux 覆盖）。

### C12-b 生成即普通话对白·画面零字幕规则（2026-12-11 补，取代 C12-a 二选一）

**规则：对白镜生成目标固定为「普通话语音对白 + 画面零烧字」，字幕只在剪辑层加。这是硬要求，不是二选一权衡。**（创作者 2026-12-11 裁决，后续项目默认执行；本次《相思苦》11 镜按此重跑验证。）

1. **推翻 C12-a 的二选一结论**：C12-a 认定 verbatim 同源导致"普通话 ↔ 无烧字"不可兼得。S004 实测——保留 verbatim 台词（普通话转写准确）+ **无**禁烧字尾句，画面依然零烧字。证明烧字是 H3 的**概率性文字生成弱点**，不是 verbatim 的必然副产品；保 verbatim 拿普通话是对的，不必删台词。**但概率弱点压不到零**：S006 用完整三件套（verbatim + 强禁字尾句 + 净首帧）仍在后段 f33–f50 烧出「没的事」。故三件套只降概率、不保证零，第 3 条逐帧复扫是硬性兜底，不得因"加了强尾句"就免检。
2. **生成三件套（缺一不可）**：
   - ① `video_prompt()` **保留 verbatim 中文台词**（TTS 朗读稿 → 普通话语音），但**必须剥掉台词后的元指令尾巴**「口型与台词逐字精准对齐，吐字清晰、对白突出」——F82：H3 TTS 会把这段元指令连同台词一起念进音轨（实测 S006 念出"可与台词逐字精准对出"），只留「X」台词本体；
   - ② `video_prompt()` **强制追加禁烧字尾句**：`No on-screen text, no captions, no subtitles, no burned-in words of any language; the dialogue is spoken aloud in Mandarin Chinese only, all subtitles are added in post-production.`；
   - ③ 起始帧 `clean_desc()` **剥台词**（防 Z-Image 把台词烧进首帧泄漏，F80 三层根因）。
3. **生成后 FAIL-closed 自检（强制关口，不得省、不得事后补审；2026-12-22 F196）**：
   - **语音**：`SKILLS/check_asr_subtitles.py --asr-txt <转写> --srt <台词字幕> [--expect-language zh]`——脚本已支持 ASR 逐字/时间对齐，2026-12-22 补「非目标语言字符占比」判据（韩文/假名/西里尔等），非普通话 → FAIL；无台词段若吐碎词，静音化处理（§6.5）后复验。无 ASR 文本时脚本报 TODO，**TODO 不视为通过**，必须补抽验。
   - **画面**：`SKILLS/detect_burned_subtitles.py --video-dir <分段目录> [--template ...] --shots ... --json <报告>`——机器网格检测烧字，命中 → FAIL，进擦除/覆盖工单；机器门只做机械筛查，最终逐镜大图人工复看仍必须做，结论写入审片报告「烧字放行结论：放行/不放行」行。
   - **两门都挂 delivery 阶段强制**：给了 `--review-dir` / 分段目录即跑，缺报告或 FAIL 阻断交付。**注意**：语言与画面文字的完整语义理解机器判不了，脚本"通过"不等于签核——审片报告必须落人工结论行；执行脚本是「必须走的程序」，不是「可跳过的参考」。
4. **路线归并**：C12-a 路线 V（verbatim + 擦除工单）与路线 P（去 verbatim + 后期配音）合并为本规则单一路线——verbatim + 禁字尾句 + 自检兜底。路线 P 仅在创作者明确要求"生成时外语、后期配音"时启用。

来源选择器：job 的 `source` 必须指向拥有该提示词的当前 Markdown，`source_entry` 只认
`IMG-*`（图片）/`MOTION-*`（视频）/`SHOT-*`（分镜首帧正文取 `### 冻结关键帧提示词`）。
尾帧须先由图片提示词阶段建成独立 `IMG-*` 状态图条目。带参考图但无 role 绑定（first_frame/last_frame/reference_image/video/audio）的 job 直接失败，不猜测。

不负责创作提示词/镜头/台词/歌词/声音身份。
**禁止擅改来源动作**：不得把"一拳砸在脸上血顺着下巴滴"擅自换成"一拳挥空对方侧身避开"——这已改变来源动作，漂移问题回报 owner 层。

## 中断续跑恢复序（来源：drama short-drama-produce）

异步视频任务提交后就可能产生费用；轮询和下载中断**不代表供应商没有执行**。中断后按以下顺序恢复：

- **`audit`**：把带着任务 ID 的未完成尝试报成 **`orphaned_provider_job`**，`action` 是 **`collect_before_retry`**——看到它先 collect，不先重投。
- **`collect`**：用那个任务 ID 取回结果并把这次尝试标成成功；只取回**已经提交过、已经计费**的那次任务，不重新提交、也不消费新的生产确认（它只轮询和下载既有任务）。
- **重投**：只有确认原任务已终态失败、无需继续取回时，才重新预览和确认后重投；暂时无法轮询或下载仍应先排查取回路径。同一 job 存在未决 `running` attempt 时禁止重新 prepare、confirm 或 run，先等待完成或排查遗留 attempt。

## 本机 ComfyUI 导演台直连

三道门，缺一不跑全量：素材门（图音资产板齐备，缺任一张不得用相近素材顶替）→ 单段门（先跑 1 段最复杂镜：单人台词+最长时长，做对白转写+画面抽帧）→ 全量门（每 12 段抽 1 段转写，不合格立即停）。

### 六条踩坑（绕过 adapter 直连本机导演台时逐条执行，来源 drama produce）

1. **分段导出，不要合并导出**：`timeline_data.output.exportMode` 写 `"segments"`。合并导出把所有段像素同时留在内存等拼接（960×544 float32 单帧约 6.3 MB，总时长超约 40 秒撞内存墙），崩溃点在 VideoVAE 解码，日志只有 `access violation`，极易误判成显存不足。分段导出每段解码后立即释放，内存恒定；代价是段间不复用采样缓存——「只重跑部分段」在合并导出下不省内存，未选中的段仍被读回填进成片。
2. **启动参数固定**：`--disable-cuda-malloc --reserve-vram 2.0`；**不要用 `--highvram`**（走直连显存加载路径会直接失败）。
3. **提交前跑机械门**：`Σ length == totalFrames`、每段 `length ≡ (5−ctx) mod 17`（默认 `ctx=22` 即取 17 倍数，否则每段多 12 帧）、一镜一条 `refAudios` 且无 `index`、`global_prompt` 为空、参考图与音频真实存在、参考音频采样率统一——任一条不过不提交。
4. **参考音频先标准化再喂**：插件按源文件原生采样率解码、不做响度归一、不裁时长；同剧多条素材混着 24k/48k 或响度差 20 dB，音色克隆频响基准就漂，表现为「音色像但咬字发虚」。统一 **32 kHz / -18 LUFS / 峰值 ≤ -3 dBFS / 5–8 秒纯说话**。
5. **守护进程要能判"卡死"**：清理段缓存时一次删 50 个文件撞批量删除确认阈值，后台进程无人应答就永久挂起——表现为 CPU 归零、日志无报错、队列一直 `running`。除"进度是否推进"外，另加 **`CPU 增量 = 0 且持续 > 3 分钟`** 判据；渲染前自行小批量（每次 ≤10 个文件）清空段缓存目录可避开阈值。
6. **拼接后核帧数，不核容器时长**：`ffmpeg -f concat -c copy` 会累积每段 AAC 编码延迟，容器 `Duration` 偏长；要逐段数视频帧求和与 `Σ export_frames` 比对。逐段帧数还能反算帧长是否按 `17k` 取值——每段多 12 帧就是取了 `17k+5`。

### 本机现成脚本（H3 导演台目录，按顺序用不跳步）

`preflight_h3.py`（提交前查帧长网格/方言/`global_prompt`/`refAudios`/素材/采样率/磁盘）→ `normalize_ref_audio.py`（去静音、截 8 秒、-18 LUFS、-3 dBTP、32k mono 输出到 `normalized/`，不覆盖原件）→ `run_ep.py --gate N`（单段门）→ `run_ep.py`（全量，内置判卡死 `--stall-min 3` + 自动中断 + `--clear-cache` 每批 10 个文件清缓存）→ `verify_delivery.py --dir ... --workflow ...`（逐段数帧/查音轨/测响度对账）。
验收口径：逐段帧数与预测差 **≤1 帧**算编码舍入，**≥2 帧**才算失败；任一声音平均响度低于 **-40 dB** 直接判该段无对白。

### 对白转写不合格的分流（不进整段重跑队列）

字符相似度 ≥0.5 可用、0.2–0.5 含糊、<0.2 或空判无语音。**含糊与无语音的段不进整段重跑队列**：
先判是不是镜型问题（同框双人说话属结构性失败，重跑必然同样失败，回分镜拆镜），
其余走 **TTS 补配收口**，音色复用《视觉设定.md》登记的声音参考。
**同一镜连续两条不合格时停止重试**（不再盲目重投）。`audit` 的 `repeated_content` / `running_attempt` 语义：报出 `orphaned_provider_job` 时先 `collect`（只轮询下载、不提交新请求、不消费新确认）。

> 脚本本体不复制（按 registry `drama_root:` 前缀回参考源调用），六条踩坑/脚本序列/分流规则为正文摘编。
> 本地新增装配器：`export_h3_timeline.py`（双路线 timeline 导出，测试 `export_h3_timeline_tests.py`）。

## 路线装配分档（fl2v / r2v timeline 导出，2026-12-05 补）

`视频提示词.md` 是人读+门禁审的真值文档，**不能直接导入导演台**；导演台装载的是 timeline JSON，
且 **fl2v 与 r2v 的装载格式和提示词方向都不同**。装配由本节点脚本完成：

```bash
python export_h3_timeline.py 视频提示词.md --route fl2v -o timeline.json \
    --image-root EP001/frames [--scene-bible 场景圣经.txt] [--input-root $COMFYUI_INPUT] [--strict]
python export_h3_timeline.py 视频提示词.md --route r2v -o timeline.json \
    [--scene-bible 场景圣经.txt] [--input-root $COMFYUI_INPUT] [--strict]
```

| | fl2v 档（首帧像素锁） | r2v 档（参考注入） |
|---|---|---|
| schema | `shots[]`（startImage/durationSec/prompt） | `segments[]`（length/refs/refAudios） |
| 音色 | **refAudios 全部剥离告警**（伪能力，A/B 实测挂不挂波形 md5 相同）；靠画面+命名+台词文本，逐字贴真声走 source 档 TTS+mux | refAudios 真注入；`refs[].index` 1-based、`refAudios` 不带 index 字段；一镜 ≤1 条 |
| 场景锁 | **必须前置进每段 prompt**（--scene-bible；fl2v 下 global.prompt 不进模型） | `global.prompt`+`commonEnabled=true`（--scene-bible）；不传则留空（单段提交档），两档不可混用 |
| startImage | 相对 input 根的全路径（--image-root 前缀），不认 subfolder；段 refs 被剥离重建为仅 index0 首帧，多余参考逐条告警 | refs 支持 subfolder；不存在文件报 gate |
| 帧网格 | 时长不在 (17k+5)/24 网格逐镜告警（导演台会 snap，字幕轴须按 snap 后重算） | `length=round(时长*24)` 必须为 17 的倍数（ctx=22），否则报错并给最近合法值 |
| 共用机械门 | 「」每段 ≤1 对；`<d>` 标签告警（Qwen3-VL 不认）；「待续接」镜报 gate 不可提交；`--strict` 时 gate 失败非零退出 | 同左，另加：无路径参考音频报 gate 需按 VID-27 行回填 |

互斥红线（两条路线共同）：H3 首/尾帧模式与 full-reference 模式互斥——同一镜挂了起始帧就不能再挂角色板参考；
fl2v 身份由首帧画面自带，身份不足应改走 r2v（详见 `../12-视频提示词/references/minimax-h3.md`）。

### ComfyUI 视频工作流选择档位（2026-12-05 补）

`timeline_*.json` 装配好后，实际出片用 `$WORKFLOW_CARDS/02-H3漫剧流程/` 的通用卡（相对路径以本文件为基准；路线与 00-项目路由 `production_profile.route` 一致）：

| 阶段 | fl2v 档卡 | r2v 档卡 |
|---|---|---|
| 快出预览 | `01-fl2v/H3-通用00-快出预览-fl2v-12step-960x544.json`（12step；急试用同目录 PikaTurbo-4step） | `02-r2v/H3-通用01-快出预览-r2v-4step-960x544.json` |
| 高清主线（**推荐**） | `01-fl2v/H3-通用01-高清主线-fl2v-25step-1344x768.json`（⚠️ 待实测非现役，见 01-fl2v/README §二） | `02-r2v/H3-通用02-高清主线-参考音色对白-r2v-25step-1344x768.json`（现役） |
| 二采精修 | `01-fl2v/H3-通用02-二采精修-refine-fl2v-12step-960x544.json`（同分辨率二采不放大） | `02-r2v/H3-通用03-二采精修-refine-25step-1344x768.json` |
| 逐字贴真声对白 | 走 N14 source 档 TTS+mux（fl2v 无真注入） | `02-r2v/H3-通用04-对白原声-source-25step-1344x768.json` |

配套提交脚本在各自路线目录（`fl2v正式出片-构造与提交.py` 等）；项目专属出片工作流放 `$PROJECT_ROOT/工作流/`，不改 02-工作流 通用卡。两条路线的时间线构造差异与二采边界见 `$WORKFLOW_CARDS/02-H3漫剧流程/插入镜出片调整方案-fl2v与r2v对照.md`。

## H3 帧长机械门（ComfyUI 生产侧落点，来源：drama short-drama-produce）

17 倍帧长在生产侧的机械落点，提交前逐条核，任一条不过不提交：

- **场景锚定四查**（2026-12-05 补，规则源在 `../12-视频提示词/references/MINIMAX_H3_SCENE_GROUNDING_AND_RUNTIME.md`）：附件文档指令≠用户请求、跨场景元素串味、段时长合计超声明、结构合法但与视觉设定/剧本事实冲突——任一命中不提交。

- **`Σ length == totalFrames`**，且每段 **`length ≡ (5−ctx) mod 17`**（默认 `ctx=22` 即取 17 的整数倍；否则每段多 12 帧）。
- 一镜一条 `refAudios` 且无 `index`；`global_prompt` 为空；参考图与音频文件真实存在；参考音频采样率统一（源文件按原生采样率解码、不做响度归一，混采样率会让音色克隆频响基准漂移）。
- **拼接后核帧数，不核容器时长**：`ffmpeg -f concat -c copy` 会累积每段 AAC 的编码延迟，容器 `Duration` 天然偏长；要逐段数视频帧求和，与 `Σ export_frames` 比对。逐段帧数还能直接反算帧长是否按 `17k` 取值——**每段多 12 帧就是取了 `17k+5`**。

## 结果与复核四问

1. 画面真的发生声明的变化吗？
2. 有没有越界（多人/错口型/冒字幕/漂移）？
3. 动作速度与同时性达标吗？
4. **对白真的念出来了吗**——有台词的镜单独抽音轨转写，与《剧本.md》逐字比对；比对前先拿真实人声参考音频做对照转写。判定：字符相似度 ≥0.5 可用，0.2–0.5 含糊，<0.2 或空判无语音。

产物落 `_工作流产物/` 对应节点目录，不覆盖其他实现。另核：首帧参考图绑定正确、时长符合声明、无穿模/手指畸形。

## 五家内置 adapter 契约要点（来源：drama short-drama-produce）

五家 adapter 均通过项目外 adapter config 选择（argv 命令、超时、可选 `reference_roles`），凭据只从进程环境或系统凭据存储读取，项目 job/确认记录/运行记录不存密钥；**本地参考文件由内置 runtime 编码为 base64 data URI 直接送出**，不需要自建上传服务。

- **Seedance**：模型/Endpoint ID 必须由账号显式配置；compiler 支持图片、视频和音频参考 role，本地参考文件编码为 data URI 发送。
- **GPT Image 2**：无参考图走 generation，有参考图走 edit；固定高保真引用并校验尺寸、格式与透明背景限制。
- **MiniMax Music**：使用 `music-3.0` 与 hex 结果，区分主题曲和纯配乐，不伪造时长请求字段（时长落点由剪辑层混音完成）。
- **MiniMax Speech**：`tts` 模态；模型与 `voice_id` 都必须由账号与文档显式给出，不内置音色清单；只从预置音色合成、不做声音克隆，prompt 逐字作为台词。
- **MiniMax H3 视频**：模型 ID、分辨率集合与时长区间必须由账号显式配置；提示词进 `content` 的 text 项，本地参考按显式 role 绑定并编码为 data URI；与画面同一次生成声音。
- **通用硬规则**：带参考图但无 role 绑定的 job 直接失败，不猜测——内置视频 adapter 只接受已实现取值 `first_frame`/`last_frame`/`reference_image`/`reference_video`/`reference_audio`（profile 未声明 `reference_audio` 时 `run` 在提交前失败）。

## 边界

生成失败或漂移时**不自行改提示词绕过**，回报给对应要素 skill owner（运镜漂移→`07`，表演漂移→`08`，一致性漂移→`05`）。

## 合并来源

| 来源 | 内容 |
|---|---|
| drama produce | 硬闸门、三道门、ComfyUI 直连、结果与复核、中断续跑 |
| drama produce（补遗） | 中断续跑恢复序（audit→collect→重投）、五家 adapter 契约要点、H3 帧长机械门 |
| drama produce（ComfyUI 踩坑，本轮补齐） | 六条踩坑（分段导出/启动参数/机械门/参考音频标准化/卡死判据/核帧数）、本机脚本序列、对白转写不合格分流 |
| H3 导演台实战库（2026-12-05 补） | 路线装配分档：fl2v shots[]/r2v segments[] 双路线导出器 `export_h3_timeline.py`（+tests），MOTION md → 导演台可装载 timeline JSON |

## references 细节资产

> 源：`vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-produce`（refs 7 个）。
> 原则：SKILL.md 只增不改；references 精选复制＋全量指针；agents/、scripts/ 不搬（`production_tool.py` 等工具脚本按 registry `drama_root:` 前缀回参考源调用）。

### 已复制（本地）

| 文件 | 内容 |
|---|---|
| references/adapter-contract.md | Adapter 契约：项目外 adapter config、role 绑定取值、base64 data URI 直送与续接视频选择器缺口（正文"adapter 边界/通用硬规则"直接依赖）。 |
| references/builtin-providers.md | 内置生成接口说明：`provider_adapters.py` 仅标准库＋公开 HTTP、参考素材体积限制入口。 |
| references/providers/seedance.md | Seedance adapter：模型/Endpoint 显式配置，图片、视频与音频参考 role，本地参考编码 data URI。 |
| references/providers/gpt-image-2.md | GPT Image 2 adapter：无参考图走 generation、有参考图走 edit，高保真引用与尺寸/透明背景校验。 |
| references/providers/minimax-music.md | MiniMax Music adapter：`music-3.0` 与 hex 结果，区分主题曲/纯配乐，不伪造时长请求字段。 |
| references/providers/minimax-speech.md | MiniMax Speech adapter：`tts` 模态，模型与 `voice_id` 显式给出，只从预置音色合成、不做声音克隆。 |
| references/providers/minimax-h3-video.md | MiniMax H3 视频 adapter：模型 ID/分辨率集合/时长区间显式配置，提示词进 `content` text 项，role 绑定 data URI。 |
| references/动作库-动作到物理事实映射表.md | **动作库（F130–F149 沉淀，2026-12-13 建）**：动作意图 → 禁用写法 → 物理事实链+机位/骨架三件套的映射表、镜型分档、教室强先验清单；SOP 第①a步三问与第⑥步转层决策的可查表形态。 |
| actlib_lookup.py | **动作库真查表模块（常驻，2026-12-13 从《哥哥回来了》验证目录抽离）**：表演文本→五十六节索引→节内物理事实句，供 N12 提示词装配层注入 detailed_description。相对 `__file__` 定位 `references/动作库-动作到物理事实映射表.md`；`lookup(perf_text, actlib_text, top=2)` 返回英文物理事实句列表，无命中返回 []。新增/改 _FACTS 事实句必须先改权威库对应节再同步本文件，保两处一致（当前 verified 12/12）。动词锚补丁已废弃不收录。 |
| references/去AI味分环节接线表.md | **去AI味分环节接线（F158，2026-12-13）**：小说→quAI-novel／剧本通用→de-AI-writing／精修→anti-ai-polish／提示词→redline 门禁／图像→动作库 17.5／视频→动作库十八节；附 Humanizer-zh 31 模式与 lieflat 检测先行方法论摘录（X 级否决清单防误改）。 |

### 未复制（见参考源）

（无——produce 全部 7 个 references 均已复制（另加自有动作库 1 份）；`scripts/`（fixture_adapter.py、production_tool.py、provider_adapters.py、selftest.py）与 `agents/` 不复制，见参考源与 README"四、保留不动"。ComfyUI 踩坑六条、脚本序列与对白转写分流**已逐条收录进本 SKILL 正文**（见"本机 ComfyUI 导演台直连"节，2026-12-04 补齐）；H3 侧执行端细则另见 `../12-视频提示词/references/minimax-h3.md`；写词层景别/运镜/光影词汇另见 `../12-视频提示词/references/镜头词汇检索表-awesome-prompts摘录.md`。）

---

## 装配/提交/跨机工具层与可复现基线（2026-12-05 自 fl2v/r2v 实跑态增补）

### B8 出片参数可复现基线与耗时纪律（fl2v 路线）

- 参数照抄即用：960×544 / 12 step / cfg 1.0 / res_multistep / simple / shift video 12.0 + audio 3.0 / seed 42 / 24fps。**唯一锁身份档位，升 1344 必漂**。
- **8 step 已验证失败，禁止降步数**。
- 耗时纪律：16 段全片实测 30min32s、预览档 17 段 46min——**排队/超时按 30min 给，别按 2–4min 设 timeout 就中断**。
- SaveVideo 归档"整片"只落尾段，正片必须取分段文件。

### D1 装配器深度能力（r2v csv_to_timeline.py 的实测回灌，AutoSkills export_h3_timeline.py 对照）

r2v 成熟装配器（`vendor/引用/实跑脚本/r2v/csv_to_timeline.py`）多出的能力，迁移/重写装配器时逐项对照：
- **路线自适应**：按底座 `global.taskType` 自动判 fl2v/r2v，两版规则不互通。
- **`--dual` 双份装配 + `--compare` 逐字段一致性校验**（只放宽渲染档差异）。
- **`--check-only` 体检**：路径契约三段式 ERROR、`qc_status` 非通过 WARN、段长 vs 台词朗读时长、prompt 完全一致缓存检测、角色板全片唯一、音频标签与音色配套、**input 根不存在时明确报"检查未执行"不静默跳过**。
- **fl2v 场景锁前置 `common_prefix`**（源码订正）：导演台 fl2v 路径不做 `concat_common_segment_prompt`，段有 prompt 时 `global.prompt` 不进模型——装配器必须把引导句+场景圣经前置进每段，否则 `--scene-bible` **静默失效**。
- **`refAudioStamp` 破缓存 + "零漂移 FAIL 是误报"判别法**：字段级 diff 应只有 stamp 差异——通用铁律：**任何一致性断言先列已知合法可变字段白名单**。
- source 镜 length 按对白时间线反推再对齐网格。

### D2 render_submit.py 提交与断点续跑层

- 消费 `--per-shot` 单镜 workflow 逐镜提交轮询；`>200KB 判完成`断点续跑。
- **产物成对识别**：SaveVideo 的 output/ 与导演台另写的 minimax_seg_export/ 都算新产物，命名 -1 分段版优先 / -2 归档版。
- 单镜失败隔离不中断批量；CSV 状态回写；`--ref-base 1` 换导演台先 `probe_refs.py` 单镜实测。

### D3 probe_refs.py 单镜口径探针

对"refs 基数 0 基还是 1 基 / imageFile-subfolder 写法 / Audio 槽位"这类**文档与实跑打架**的分歧：生成两份探针 workflow（0/1 基各一份）人工跑片定口径——**不猜、实测定**。换导演台版本时的口径校准方法，可迁移。

### D5 pipeline_common.py 公共常量模块（O-15 原则）

"只收多脚本重复且口径必须一致的定义"：H3Director widgets_values 语义索引（W_TASK_TYPE=0…）、镜号解析、帧网格、路径拆分。底座 widget 顺序变更只改一处。写新脚本前先查此模块，防口径漂移。

### D6 prepare_project.py 上游生成器（md→中游材料草稿）

`视频提示词.md` → shotlist.csv / n5_inputs.json / scene_bible.txt **三件套草稿**：
- 解析不到的字段留空并标注，**绝不从 detailed_description 反推起始帧**（经验库边界）。
- scene_bible 是草稿，必须人工补"位置级道具锁定"再用于装配。

### G4 渲染前环境体检

渲染前跑：磁盘空间 + Windows commit + pagefile 配置前置体检（渲染 16 段约 30 分钟，中途崩一次排查成本远高于清理成本）；测试产物定期清理。


### 装配器引号台词门口径订正（2026-12-12，非发布样本 N10 实跑）

**背景**：`export_h3_timeline.py` 的 `check_dialogue_budget` 旧实现裸数整段六段式 prompt 的「」字符，`count>2`（>1 对）即 FAIL。但六段式模板**合法地**在 `detailed_description`（画面口型直引）与 `overall_soundscape`（声音轨）各写一次同一句台词，再叠加地点标记 `「IMG-LOC-xxx」` 与拆镜子镜绰号短引号，非发布样本 73 镜中 53 块被误杀——这是**门禁口径与六段式结构矛盾**，非产物缺陷。

**新口径（已落地 + 测试锁住）**：只数 `detailed_description:` 行内的台词直引，排除全大写标识符（`IMG-`/`PLAN-`/`REF-`），同一句在两字段复写或含绰号子串只算一次；detailed 为空时回退 `overall_soundscape`、再回退 `summary`（兼容旧 fixture）。**防吞字原意不变**——detailed 内塞两句不同台词仍 FAIL。回归：`export_h3_timeline_tests.py` 26/26（新增 2 例：双写+地点标记不报错、两句不同台词仍报错）；非发布样本装配 53 处 GATE-FAIL → 0。


### 三门禁输入形态对照（2026-12-12 非发布样本体检，防假 FAIL）

对装配产物跑 N10 三门禁前，**必须先对齐每道门吃的输入形态**——三种形态互不相同，拿错必然假 FAIL：

| 门禁 | 正确输入形态 | 拿到错误形态时的假 FAIL |
|---|---|---|
| `check_fl2v_timeline.py` | **ComfyUI 完整工作流 JSON**（顶层 `nodes[]`，`MiniMaxH3Director.widgets_values[]` 内嵌 timeline_data，用 `segments[]`）；由 `fl2v正式出片-构造与提交.py` 把轻量 timeline 包成。参考 `$AISD_ROOT` 源端经验样本《身后撑伞》主件（11 nodes，路径见 `vendor/SOURCE_MAP.json`） | 喂 `export_h3_timeline.py` 产出的轻量 `{timeline_data:{shots[]}}` → 报"未找到含 segments 的 MiniMaxH3Director"，是输入用错非装配缺陷 |
| `check_video_prompt_contract.py` | **视频层适配后的 prompt**（`gen_video_trial.py::video_prompt()`：只取 detailed_description 动作段、剥 `<Picture N>` 元描述、按 F80 不喂台词文本/追加禁烧字尾句）；身后撑伞已用此适配成功出片 | 喂未适配的六段式原文 timeline → 73 条元描述/烧字 FAIL，这是门的设计行为（commit 34f9416"适配后 PASS/原始 FAIL 正反验证"），不是装配器缺适配层 |
| `check_theme_song_track.py` | N11 剪辑单.md（含 `## 混音记录`）+ 主题曲登记 | N10 阶段无剪辑单 → 预期 SKIP，非失败 |

**真实生产链**：视频提示词.md（六段式原文）→ `export_h3_timeline.py`（装配轻量 timeline，六段式原文）→ 视频层适配 `video_prompt()` + `fl2v正式出片-构造与提交.py`（包 ComfyUI 工作流）→ 导演台。装配器产出六段式原文是**设计如此的中间产物**，不是缺陷。


## 出片驱动固化脚本（SKILLS/ 公共层，2026-12-13 固化，任意剧本直接调用）

生产驱动不再每项目复制改脚本：以下固化脚本全部参数化，项目专属内容走**计划 JSON**（填计划，不改脚本）。

| 脚本 | 用途 | 项目专属输入 |
|---|---|---|
| `comfy_api.py` | 公共客户端：排队/轮询/就绪等待/free/GUI卡转API/Z-Image工作流构造/批量跟踪 | — |
| `gen_plates_api.py` | 资产板出图（角色/场景/道具） | `--plan` 资产计划 JSON + `--out-prefix` |
| `gen_start_frames_api.py` | 首帧出图（剥台词F80/人数锁/无字形F54 内置） | `--csv` shotlist + `--plan` 锚计划 JSON |
| `swap_faces_driver.py` | ReActor 换脸（性别过滤双 pass 链式） | `--plan` 换脸计划 JSON |
| `h3_render_driver.py` | H3 导演台渲染（分批 chunk/断点续跑/ffmpeg 合并） | `--workflow` 导演台 GUI JSON + `--chunks` |
| `verify_all_videos.py` | 全批成片自检（画幅/17k+5 帧档/抽帧接触表） | `--manifest` 或 `--template` |
| `asr_one.py` | 单段对白 ASR 转写（faster-whisper） | wav 路径 |
| `detect_burned_subtitles.py` | 全画面烧字检测（白色横条判据） | `--video` 或 `--video-dir`+`--shots` |
| `burn_subtitles_safe.py` | 安全烧字幕（av 逐帧+ffmpeg mux 音轨） | `--video/--srt/--out` |
| `build_swap_overview.py` | 换脸前后对比总览（C11 人工审核层） | `--frames-dir/--swap-dir/--log` |
| `diagnose_swap_quality.py` | 换脸画质诊断（变糊<0.85/外溢>0.15，原版口径） | `--before-dir/--after-dir` |
| `erase_burned_subtitles.py` | 烧字字幕擦除（inpainting 逐帧，修复模式） | `--plan` {SID:{video,y0,y1}} |

补齐锚点（2026-12-13 二轮）：build_asset_overview 增锚定帧层（--anchors-json，晚风范式 14 张实测）；build_swap_overview EP002 实测 32 镜 0 缺失；diagnose 与原版同刻 import 对拍 32/32 四指标一致；erase 实测 S021 56 帧擦 31 帧；swap_faces_driver 计划支持第 4 元 input_faces_index。验收锚点：h3_render_driver 对晚风 chunk1 拆分与原版逐字段一致（987帧/7段/seed42002）；gen_start_frames_api 对第二样本 25 镜提示词与原版逐字一致（含 S009/S021/S022 人数覆盖）。台账 JSON 与 build_asset_overview/check_asset_review 消费格式同构，出图→总览→审核防漏门一条链。

经验锚点：clear_vram_between_segments 默认 False（量化权重卸载 access violation）；17k+5 帧档仅单段镜，chunk 合并片加 --skip-frame-grid；/tmp 路径给 Windows Python 会炸，计划文件一律用 `$PROJECT_ROOT` 锚定的绝对路径（跨机可设环境变量，禁止写死盘符）。

## 生图标准七步 SOP（F139 固化，F149 修订加入现实自检与多候选；条文详见经验库 §92.11/§92.18）

逐镜首帧/资产出图一律按此序执行，**提示词不单扛所有约束**：

1. **填计划 JSON**（内容层）：歧义描述 `prompt_overrides` 整段覆盖；人数/身份锚 `override_roles`；教室规则集 `backdrop_by_shot` + 质感 `style_boost` 已固化全局，不用重复填。
   **①a 现实场景自检三问（F149，写 prompt 前必答）**：这个动作在真实场景里长什么样（上课提醒=捅肘/传纸条，不是转身说话）？机位在哪、物理上谁能看到什么（后排机位看到的全是背影）？这个镜触发哪些强先验（教室→黑板+老师/讲台→站人/学生→露脸）——触发的直接用已验证对策，不裸跑。**动作先查 `references/动作库-动作到物理事实映射表.md`：命中已验证动作直接抄"物理事实链+机位/骨架"三件套，未命中推演验证后回填。**
   **①b 危险词根机检（2026-12-13，写词后出图前过一遍）**：`check_prompt_redline.py --csv shotlist.csv --all`——出图链危险词根 WARN 当场拦：lean 词根（起身弯腰语义源 F145）、强先验否定句（cfg=1.0 概念注入 F132/F134）、「blank X with no characters」对冲式（F132③）；命中按提示改删概念/大写状态句，不烧卡试错。
2. **判镜型**：单人/双人对话镜走原链；多人群像、布局历史翻车镜**必挂 `pose_by_shot`**。判据：几何关系（谁坐哪/朝哪/几排几列）"说清楚也压不住"的，归骨架管。
   **方向类约束（F149）**：凡"面对黑板/面向前"，一律机位贴人物身后+`seen fully from behind` 双写（背影=最稳构图先验，1 次命中），禁止"正面拍+提示词压露脸"。
3. **挂骨架必配护栏句**：`pose_tail` 朝向句与骨架图成对出现（OpenPose 正背对称锁不住朝向——骨架管布局、提示词管朝向，缺一必翻车）；`pose_strength` 0.65–0.8。
4. **出图·多候选并行（F149）**：每镜**并行出 2~3 个 seed**（seed_base 与 ±100 各跑一次再恢复），有方案分歧的镜再加 1 套备选构图；出完放对比页挑，**不做"出 1 张→看→改→再出"的串行返工**（单镜 7 秒，3 候选 21 秒 vs 一轮返工 3~5 分钟）。全量批量仍用 `--all`。
   **④b 失败自动兜底（2026-12-13，awesome-prompts 工具层约定内化）**：`gen_start_frames_api.py` 默认 `--auto-retry 2`——执行失败（提交失败/生成 error/超时）的镜按**基准工作流**自动重提，seed 偏移 +1000×轮次避免原样复现，最多 2 轮全败才人工介入；`--auto-retry 0` 关闭。注意：自动重试只管**执行层失败**，画面内容不合格仍走第⑥步转层。
5. **自查**：`build_asset_overview.py` 刷逐镜总览（带镜号徽标），按清单查朝向/满员/校服/人数/无乱码/构图；取图必须 mtime 最新（F133）。**自查清单与用户验收标准同源**（出图前列出本镜 3~5 条验收点）。
6. **返工止损**：提示词返工**上限 2 轮**，措辞=把"不要什么"改写"是什么"（EXACTLY ONE / podium COMPLETELY EMPTY / plain empty white wall）；2 轮压不住按类型转层——内容类先验→`qwen_edit_erase_api.py` 擦除，布局类→挂骨架，**镜头语言问题→换机位/构图**（S005 侧面 5 轮的教训：第 2 轮就该换），不再卷提示词。
7. **放行**：自查达标→人工复看总览→审核报告改「放行」→`check_asset_review.py` PASS→进视频生产。
