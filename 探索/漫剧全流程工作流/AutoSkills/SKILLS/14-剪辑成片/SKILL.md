---
name: edit
description: 把已生成的镜头剪成成片，记录入出点、镜序、转场、声音、字幕与交付规格（上半·N11 剪辑决策）；并执行成品精修后期链：qc_gate 质检/音轨精修/烧字幕/交付终验（下半·N11A）。用户提出"剪辑/套剪/加字幕/统一响度/调整节奏/质检/终验/导出"时使用；需要补素材或修改故事时转回对应阶段。
source_skill: vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-edit
merged_from: drama edit + director-storyboard(7剪接动机) + tudou(落点切出/四边界)
cinema_element: 剪辑第二度创作 / 转场 / 节奏呼吸
---

# S14 · 剪辑与成片

> 从 drama `short-drama-edit` 拆出。消费媒体素材与 `分镜.md` 的 L4 声音、L5 转场字段。

## 输入 / 输出

- 读：媒体素材/、`分镜.md`（L4 声音闭环、L5 转场手法）、`声音设计`已在分镜内
- 写：`剪辑单.md`、`成片/`
- 门禁：`check_delivery_media.py`（`vendor/门禁/fl2v`，媒体规格门禁：段数/时长/分辨率/码率/尾段误交——导演台归档版只落末段的坑）+ 下半⑥ `delivery_qc.py`（`vendor/引用/交付工具`，10 项内容终验）。**两门禁互补**：前者管文件规格，后者管内容与剧本一致性（2026-12-05 更正：早前审计误判 check_delivery_media.py 悬空，实存于 h3_lint，搜索范围漏目录所致）

## 核心（drama CUT 字段族，机械门依赖）

每段 `## CUT-...` 绑定一个来源 ID（`MOTION-...` 视频段 / `SHOT-...`/`IMG-...` 静帧段）。字段行：
- 交付规格四行：`成片目标时长` / `画幅与帧率` / `交付响度` / `字幕`。
- `- 入点:` `- 出点:` `- 时长:` 三者自洽（出点−入点==时长，全用秒两位小数，不写时间码帧号）。
- `- 取舍：入点=<理由>；出点=<理由>`——写画面具体变化及叙事作用，不只写"节奏需要"。
- `- 画面：<校正>`：亮度/饱和/色温三项任意组合，`；`分隔。
- `- 转场：出|入 · <手法> · <帧数>帧`——同一个缝两侧成对写；声桥同时写进相邻两段"声音"行（预入/拖尾各 ≤2s）。
- `- 后期：<变速处理>`——time-ramp/升格等内置 render 不执行的变速统一记本行；**生成端不写变速**（模型没有速度概念）。
- `- 字幕：`——**每个字取自剧本台词原文，不取自转写**（转写只用来定位时间）；字色按来源（对白白、`[VO] 系统：`青、其他 VO 浅青）。
- `- 画面文字 N：`——样式四类（卡片/系统面板/任务面板/角标），每项须能在剧本 `[画面文字]` 行找到。
- `- 音色：<说话人>（参考音频：…；配音：…）`——**只登记当集素材路径，不定义声音身份**（身份权威在 `05` 的 voice_direction）。
- `- 未采用镜头：<MOTION-…>（理由）`——理由区分文件缺失与质量不可用。
- 静帧段补 `- 运镜：固定|推近 n%|…`。

边界纪律：剪辑可以**取舍**不能**改写**——删镜/缩镜/换顺序归本层；改台词/镜头职责/起终状态回上游。

## 并入方法

### 落点切出（tudou）
在信息/台词的落点切出，不把"停住"误当留白——留白必须可拍。动作走完三段：可见启动、过程变化、观众能读懂的结果。

**画面文字阅读时间（cut-on-the-one 增量，2026-12-09 吸收）**

屏显文字（卡片/系统面板/信件/手机屏等画面文字）的驻留时长按 `0.4s + 汉字数 ÷ 6` 核对（0.4s 阅读启动 + 每秒约 6 字的阅读速度），字多则镜长跟着撑够。本条只管屏显字的驻留，不覆盖台词时长预算（台词口径归 check_timing_budget）。机检已由 `check_beat_grid.py` 的 SHORT_READ 项覆盖（有节拍网格声明时记 ERROR）；无网格项目人工核对。

### 节奏呼吸
按 `04-节奏审计` 的 beat 清单和 `11-转场连续性` 的情绪曲线走法（收紧/松开/破水平）调剪辑节奏。这是"剪辑是第二度创作"的落点。

### 可用带流程（来源：drama short-drama-edit）
- **逐文件看完整素材**：每个文件从头到尾看一遍，写下它实际能用的**可用区间**——先标可用带，再谈剪辑；这一步的产出是**事实，不是决定**。
- **区间外记录四种标注**：**起势静止 / 结尾漂移 / 动作回弹 / 发白**（另有身份或道具漂移、重复表演、口型错位等按实际记录）。可用区间短于计划时长时：信息已完整可缩短；其他素材能承接可换镜；必要动作/台词/反应仍缺失则列缺口补素材——不只为避开画面缺陷丢掉故事所需信息。

### 剪辑单三行声音语法（来源：drama short-drama-edit）
- **`- 音效 N：<起>-<止> <项目相对路径>（起点：<秒>；增益：<dB>）`**：从声音文件的起点（默认开头）取 `止−起` 秒，混进本段该时刻的原声；增益范围 **-40 ~ +6 dB**；括号里两项都可省、顺序不限；单条可不编号。
- **`- 配音 N：<起> <项目相对路径>（起点：<秒>；增益：<dB>）`**：从本段 `起` 秒开始，把声音文件从起点放到结尾；括号规则同音效；`起` 可为负，**声音可以跨过切点**。
- **`- 环境声：[<起>] <项目相对路径>（起点：<秒>；增益：<dB>）` 或 `- 环境声：[<起>] 无`**：从本段 `起` 秒（默认 0，可为负）起**循环铺底**，直到下一条 `环境声`；`无` 让它停下。

**音效峰值对齐（cut-on-the-one 增量，2026-12-09 吸收）**

转场音效声明峰值帧 `peak=@帧号`：whoosh 类提前起、impact 类峰值正好落在剪辑帧上——音效峰值与切点对齐，而不是"落在切点附近"。机检已由 `check_beat_grid.py` 的 SFX_LATE 项覆盖；无网格项目人工核对音效峰值与切点对齐。

**音乐乐句收尾（cut-on-the-one 增量，2026-12-09 吸收）**

片尾音乐撑到乐句末（整小节）再淡出，不在半句上掐断。机检已由 `check_beat_grid.py` 的 ENDS_MID_PHRASE 项覆盖（网格声明含 meter 时）。与下半「发布前混音执行」的"整片 LUFS 达标 ≠ 逐句对白清楚"互补：一个管乐句完整性，一个管逐句可懂度。

### 静帧段运镜参数（来源：drama short-drama-edit）
- **`- 运镜：<固定|推近 n%|推近 r%/秒|…>`**：只写在静帧段上；方向另有拉远、左移、右移、上移、下移。**n 为 1–30 的幅度，r 为 0.1–10 的速度（可带小数）**；不写按固定。

### Remotion 叠层路线要点（来源：drama short-drama-edit）
- `--subtitles remotion` 换成排版可调的路线，代价是装一次 Node 依赖，且叠层要**逐帧过无头浏览器**渲整部成片——慢且吃内存，**并发默认压在 2**（`--remotion-concurrency` 可调，调高前先量本机）。
- **画面文字只有 Remotion 一条路线**：剪辑单里有画面文字时，无论字幕走哪条路线 render 都需要它，没装就报错并给出安装命令；走 ffmpeg 的字幕压在画面文字之上。

### 补拍/替代版管理（pickup-and-alternate，2026-12-05 补）

母版 / 补拍（pickup）/ 替代版（alternate）三版本语义分清，**补拍必须逐项交代去向**：对应哪个母版、原文要求逐项由谁承担、起点与终点各保持什么、这一条是补充还是替代——不能靠改名让遗漏消失。拾取镜与替代版在剪辑单里与母版同号关联登记，删除或弃用留痕。细则见 `references/pickup-and-alternate.md`。

## 边界

需要补素材转 `13-媒体生产`，需要改故事/镜头转上游 owner。不自行改分镜字段。

---

# 下半 · N11A 成品精修（后期链，2026-12-05 并入，原独立 14A）

> 定位：上半（N11 剪辑决策）产出粗剪后，本节做**技术性精修**，产出交付级成片。
> 与探索仓库 18 节点编号的 N14（质量门禁链）**撞名不同物**：本节 N14–N17 指 fl2v 手册后期链四步。
> 脚本位置（fl2v/r2v 双方案已对齐同一版本，2026-12-05 整合）：
> `vendor/引用/实跑脚本/{fl2v,r2v}/后期与质检/`
> **必须用 ComfyUI 的 python 跑**（装有 numpy/imageio_ffmpeg/av/pillow）。

## 执行顺序（先质检、再精修、终验收）

```
N11 粗剪产出（逐段 mp4 + SRT）
   ├─ ① N16a qc_gate（RMS/F0；ASR 仅为标注）→ ①b check_asr_subtitles（ASR/字幕硬门）
   ├─ ② contact_sheet 联系表（人工逐格）
   ├─ ③ N14 audio_tighten（台词镜句间静默压缩，先 --dry）
   ├─ ④ N15a 拼接定版（沿用上半剪辑决策：硬切 concat / xfade 叠化，二选一）
   ├─ ⑤ N15b burn_subtitles 统一烧字幕【强制，拼接后必做】
   └─ ⑥ N17 delivery_qc 成片终验 10 项 + 验收报告 → 交 15-审片验收（人工看片）
```

纪律：音轨精修先于叠化拼接（经验库 9.2）；**上半已定版的剪辑决策（硬切/剪镜/声学处理）在精修阶段不推翻，只补技术缺项**。

## 与上半的契约分层（两条路线，2026-12-05 审计补）

| | render 路线（drama edit 渲染） | H3 导演台路线（手工拼接，EP001 实跑） |
|---|---|---|
| CUT 字段集 | **全字段族**（上半全部：入点/出点/取舍/画面/转场/后期/音色/音效三行语法） | **精简集**：`来源/时长/片段/字幕/备注` + `未采用镜头` + `## 混音记录`（delivery_qc 解析所需最小集） |
| 响度 | render 统一响度（交付响度字段兑现） | 样片阶段可声明不归一（WARN 放行），**发布前 loudnorm 一遍** |
| 字幕 | render 路线烧录（逐字取剧本原文） | burn_subtitles.py 烧录，SRT 内容类型须在剪辑单声明 |

**字幕双语义纪律**：SRT 分两类——**台词字幕**（逐字取剧本原文，delivery_qc 逐字比对对其生效）与
**解说字幕**（【S0xx】章节注记等，不来自剧本，逐字比对豁免）。剪辑单“字幕”行须标注类型；
混编 SRT（EP001 型）在复核备注里说明，WARN 不算缺陷。

### 发布前混音执行（sfx-skill 增量 + A档第5条接线，2026-12-09）

发布前必用现成脚本 `vendor/引用/交付工具/mix_background.py`（sidechaincompress ducking + 两遍 loudnorm + 实测 LUFS/真峰 + 幂等写记录），不复制脚本代码：

- 把完整命令与实测结果写进剪辑单 `## 混音记录`，参数含对白轨/环境轨/BGM 轨时长与增益、duck 区间。
- 整片 LUFS 达标 ≠ 逐句对白清楚：对白/环境/BGM 分轨 ducking 后再测，记入 `## 混音记录`；`delivery_qc.py` 终验时核对混音记录存在。

(来源: sfx-skill·checks, 2026-12-09 吸收；接线 §79 A 档第 5 条)

## ① qc_gate 逐镜门禁

```bash
PY="$COMFYUI_ROOT/python/python.exe"; QC="vendor/引用/实跑脚本/fl2v/后期与质检"  # 以 AutoSkills 根为 cwd
$PY "$QC/qc_gate.py" --videos <逐镜目录> --shots 001,002,... \
    --script 台词文本.json --expect-voice '{"009":"female","010":"male"}' \
    --report qc_report.json
```

- 台词文本.json：`{"镜号后三位": "台词"}`；`qc_gate` 自身仍把 ASR 记为 TODO，**不要把它当通过**——必须再跑下面的 `check_asr_subtitles` 机械门才能交付。
- 只对台词镜做 F0/RMS 判据；纯环境声镜的发声段告警是雨声等环境音误报，按 SKIP 处理。
- **坑（EP001 实测）：F0 取镜头中段 0.3s——台词开口晚的镜会测到雨噪出假 FAIL。**
  更正：用 RMS 检出的发声区间重测（每 0.1s 窗取 F0 中位数）。010 实例：中段误测 106Hz FAIL →
  语音区重测 131Hz 男声达标，硬失败撤销。

## ①b ASR / 字幕时间对齐门（替代原来的 ASR 人工 TODO）

`SKILLS/check_asr_subtitles.py`（`registry` 已接 N11+N14，标准库即可跑；回归 `SKILLS/asr_subtitles_tests.py` 7 项 + `SKILLS/asr_real_replay_tests.py` 4 项全绿）：

```bash
PY="$COMFYUI_ROOT/python/python.exe"; ASK="SKILLS/check_asr_subtitles.py"
# 路线 A：AudioTranscribe 真实输出（推荐，实机已验证）
$PY "$ASK" --srt 台词字幕.srt --asr-txt 转写结果.txt --report asr_gate.json
# 路线 B：手工/Whisper 段 JSON + 音频片段互相关
$PY "$ASK" --srt 台词字幕.srt --script 台词文本.json \
    --asr-json asr_segments.json --wav 成片.wav --report asr_gate.json
```

- `--asr-txt` 直接吃 AudioTranscribe 输出 `[0:5.150,0:7.900,0]  台词`（已用 EP001 正式版成片实跑）；ASR 段数可不等于字幕条数，脚本按「文本相似度 + 4s 时间窗」对齐，合并/拆句记 WARN 不静默 PASS，未被消费的 ASR 段单列为「漏烧字幕?」。真实回放实测抓出 -2.63/-3.94/+1.81s 三处错位。
- `asr_segments.json`：`{"segments":[{"text":"逐字台词","start":12.3,"end":14.1}, ...]}`；音频由 `AudioTranscribe` 或 Whisper 产出。若 ASR 只给音频片段，写成 `{"text":..., "audio":"seg001.wav"}`，脚本用 RMS 包络互相关在成片 wav 中定位真实起点（这就是 EP001 修正 2.6s 错位的方法）。
- **两条硬门**：偏移 `|drift| > 0.35s` FAIL；ASR 文本与 SRT 逐字相似度 `<0.92` FAIL。解说字幕（`【S0xx】` 开头）自动豁免。
- 无 ASR 时仍跑「SRT vs 剧本台词」逐字门，但时间项记 TODO——**TODO 不算通过**，交付前必须补段级 ASR。
- 视频没有 wav 时用 `--video 成片.mp4`（需本机 ffmpeg）代替 `--wav`。
- 退出码 1 = 有 FAIL，阻断交付；报告落 `asr_gate.json`，与 `qc_report.json` 一起进交付包。

## ② contact_sheet 联系表

```bash
$PY "$QC/contact_sheet.py" --videos <逐镜目录> --shots ... --out 联系表-EP.png
```

人工逐格查：服装/发型全片一致、色调统一、坏帧变形、多余人物。文件命名不规整时先建
`_qc_staging` 暂存区规范化命名（如 `SHOT-001-hd-1.mp4`），QC 完删除。

## ③ audio_tighten 音轨精修

```bash
$PY "$QC/audio_tighten.py" --videos <逐镜目录> --out <精修目录> \
    --shots 009,010 --pattern "SHOT-{shot}-hd-1.mp4" --gap 0.55 --dry   # 先 dry
```

- **必须先 --dry 看裁剪点**：单句台词镜通常无句间静默可压（EP001 实测删 0.00s），
  无收益则不出精修片，避免重编码损伤与时长漂移。
- 压缩会改变片段时长 → **SRT 锚点必须重算**；不压缩则原片时长有效。

## ④ 拼接定版 + ⑤ 烧字幕【强制】

- 硬切：`ffmpeg -f concat -c copy`（保上半定版）；叠化：`concat_xfade.py --transition 0.35 --audio-fix`。
- **烧字幕前必须校验 SRT 锚点 == 成片各段累计时长**（EP001 实测逐点吻合才烧）。
- `$PY "$QC/burn_subtitles.py" --video 成片.mp4 --srt 台词字幕.srt --out 成片-带字幕.mp4 --size 30 --margin 48 --stroke 3`
- 字幕规范（2026-11-29 定线）：一律后期统一烧录，**禁生成式画内字**（台词 prompt 写
  `On-screen dialogue` 会被模型曲解为画到画面上，已弃用）。

## ⑥ delivery_qc 成片终验

```bash
python "vendor/引用/交付工具/delivery_qc.py" --episode <剧集/EP> \
    --film <剧集/EP>/制作成果/成片/EP001-成片-带字幕版.mp4 \
    --gate-report qc_report.json \
    --report 验收报告.md --json 验收报告.json      # 不加 --no-frames 走完整逐帧实测
```

- episode 目录需含：`剧本.md / 分镜.md / 视频提示词.md / 视觉设定.md / 剪辑单.md`（+`制作成果/成片/` 两版成片）。
- 10 项终验口径：**FAIL 阻断**（缺成片/内容不符/F0 性别漂移）；WARN/TODO/SKIP 不阻断，
  但必须在报告尾部写「人工复核备注」逐项给处置结论——**区分实测、人工判断、未测项**，不允许静默通过。
- EP001 实跑基线（供对标）：PASS 3 / WARN 3 / TODO 2 / SKIP 2，无 FAIL；WARN 全部为已知设计决策，复核备注逐条接受。

## 交付包清单

| 文件 | 说明 |
|---|---|
| `EP001-成片-带字幕版.mp4` / `-无字幕版.mp4` | 两版产物 |
| `剪辑单.md` | CUT 条目 + 混音记录（编号入分镜目录，如 010-剪辑单.md） |
| `qc_report.json` / `验收报告.md/.json` | 逐镜门禁 + 成片 10 项终验 |
| `联系表-EP.png` / `台词文本.json` | 人工检查留档 + ASR 比对依据 |

**素材授权台账（sfx-skill 增量，2026-12-09 吸收）**

交付包内登记 `## 授权台账`（或交付清单附录）：每条外部素材——音乐 / SFX 库 / 字体 / 参考视频——记四字段：**来源、授权类型、署名要求、使用范围**。AI 生成素材同样登记，写明生成工具与商用条款。只作交付清单条文，不引入 sfx-skill 的台账脚本。

## 与 fl2v 手册 N14–N17 的映射

| fl2v 手册 | 本节 | 备注 |
|---|---|---|
| N14 音轨精修（audio_tighten） | 本节 ③ | N14A 配音拟人化+口型（IndexTTS2+LatentSync）台词多的 EP 再启用 |
| N15 转场叠化/烧字幕 | 本节 ④⑤ | 硬切为用户定版时 xfade 跳过 |
| N16 出片后质检 | 本节 ①② | 顺序在前，先质检再精修 |
| N17 交付终验（delivery_qc） | 本节 ⑥ | 与探索仓库 N17（对标拆解）撞名不同物 |

## 合并来源索引

| 来源 | 并入内容 |
|---|---|
| drama edit | 入出点/镜序/字幕/响度/交付、转场行、音色登记 |
| drama edit（补遗） | 可用带流程与四种区间外标注、剪辑单三行声音语法（音效/配音/环境声）、静帧段运镜参数域、Remotion 叠层要点 |
| director-storyboard | 7 种剪接动机 |
| tudou | 落点切出、四边界、动作三段 |
| 节点契约 | 节奏呼吸（来自 04/11 产物） |
| drama short-drama（2026-12-05 补） | 母版/补拍/替代版三版本语义与补拍去向逐项交代（pickup-and-alternate） |
| fl2v 手册后期链 N14–N17（2026-12-05 并入，原独立 14A-成品精修） | 成品精修六步：qc_gate/联系表/audio_tighten/拼接/烧字幕/delivery_qc；含 F0 语音区重测坑、SRT 锚点校验、字幕烧录规范 |
| sfx-skill·checks（2026-12-09 吸收） | 发布前混音执行：mix_background.py（ducking + 两遍 loudnorm + 实测 LUFS/真峰），记入剪辑单混音记录；接线 §79 A 档第 5 条 |
| cut-on-the-one / sfx-skill（2026-12-09 吸收） | 画面文字阅读时间（G4）、音效峰值对齐（G5）、音乐乐句收尾（G7）、素材授权台账（sfx F）、循环接缝回听（sfx E，见 references/sound-and-subtitles.md 自有增补）；机检已由 check_beat_grid.py（SHORT_READ/SFX_LATE/ENDS_MID_PHRASE）覆盖，条文只补写法规范 |

## references 细节资产

> 源：`vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-edit`（refs 7 个）。
> 原则：SKILL.md 只增不改；references 精选复制＋全量指针；agents/、scripts/ 不搬。

### 已复制（本地）

| 文件 | 内容 |
|---|---|
| references/stage-contract.md | 剪辑阶段契约：CUT-... 所有权、交付规格章节与规则分级（正文"CUT 字段族"机械门依赖）。 |
| references/generated-footage.md | 生成素材的可用区间与接镜色彩一致性：先标可用带、区间外四种标注、按同场景同光态比可比区域（正文"可用带流程"直接依赖）。 |
| references/still-cuts.md | 静帧段：运镜参数怎么动怎么接、配音跨切点（voice-across-cuts）、环境声循环与每一镜的下落（正文"三行声音语法/静帧段运镜参数"直接依赖）。 |
| references/cut-craft.md | 入出点与镜序：cut 连续性判据、出点取"信息完成之后、缺陷开始之前"（正文"取舍"行依据）。 |
| references/sound-and-subtitles.md | 声音接缝、字幕逐字取剧本原文与画面文字叠层（screen-text-overlay）、音乐落点与 Remotion 路线取舍（正文"字幕/画面文字"行依赖）。 |
| references/delivery-verify.md | 交付与验收：实测/人工判断/未测项区分，响度与可测项核对（下半⑥ delivery_qc 终验的口径依据）。 |
| references/pickup-and-alternate.md | 母版/补拍/替代版三版本语义与补拍去向逐项交代（正文"补拍/替代版管理"节直接依赖，2026-12-05 补复制）。 |

### 未复制（见参考源）

| 文件 | 内容 |
|---|---|
| references/editing-guide.md | 短剧剪辑实务指南：素材检视与入出点的一般实务（与 cut-craft 重叠，留指针）。 |

补充指针：源 skill 的 `assets/剪辑单.md`（剪辑单成稿样例）与 `assets/remotion/`（Remotion 叠层工程，画面文字唯一路线）不复制，需要时见 `vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-edit/assets/`。

---

## 成片级事故防线四条（2026-12-05 自 fl2v 手册 §2bis 增补）

### B2 无台词段静音化（mute 模式有节点 bug，唯一可用方案在此）

generate 模式下无台词环境镜也会吐音频，且无台词文本锚定 → 冒韩语/乱语碎词。三种方案实测：
- ❌ `audioMode='mute'`：触发 SaveVideo `[Errno 12] Cannot allocate memory`（av 无音频流编码 bug）；
- ❌ 只写 `Audio: none`：无效；
- ✅ **后期 ffmpeg 替换音轨为静音**：`-c:v copy` 画面零改动 + `anullsrc`，实测 −160dB。

### B4 多版本抓片 `--latest`（拼接纪律）

同一镜号多次重渲产生 `SHOT-005_00003_.mp4`/`_00004_` 多文件，**字典序取第一个会抓到旧版**（EP001 曾把 seg007 旧版拼进成片）。合并脚本一律 `--latest`（按 mtime 取最新）。

### B5 字幕时间轴实测法 + 烧字幕脚本坑位

- SRT 时间轴**必须由实测语音位置生成**：段级 ASR（段内语音窗）+ 互相关（段在成片中的偏移）相加——**不能按分段顺序估算**（叠化 0.35s 使每段起点前移且台词位置逐段不等，估算错位 2.6s 事故）。
- `burn_subtitles.py` 三个 av16 坑：`rate` 必须 Fraction；`time_base` 没有 `.den`；音轨复制必须单 demux 循环（先 decode 再 demux 会耗尽流丢音轨）。
- ffmpeg 精简构建无 drawtext/libass 时走 PIL 逐帧画字。
- 脚本：`vendor/引用/实跑脚本/fl2v/后期与质检/burn_subtitles.py`。

### B6 段级音轨体检方法论

成片 13 句体检——
- F0 三算法互验（自相关/YIN/谱峰）+ 性别分层判定；
- **短句段（≤5 字）漂移高风险须单独复测**（seg_012 实测 271Hz）；
- 声学靶子纯度检查：F0 双峰/分秒轨迹平滑/有声率>70%，防配乐污染 F0σ；
- 抗噪替代指标：段内 P90−P10 摆幅 + 段间中位 F0 标准差。
把"音色到底生效没有、跨段漂没漂"从感觉变成实测。

## 剪辑节奏量化（2026-12-06 吸收自 seedance《动作戏摄影指导》§六，自有实现）

已吸收清单中无剪辑节奏类条文，本节补齐：

- **镜长-情绪表**：极慢 5s+=诗意沉思 / 慢 3–5s=优雅仪式感 / 正常 1.5–3s=标准叙事 / 快 0.5–1.5s=紧张混乱 / 极快 <0.5s=冲击迷失。粗剪前按段落情绪目标选档，不逐镜拍脑袋。
- **打击点切镜三时机**：打击前 1–2 帧切=预期/紧张；打击瞬间切=冲击/疼痛；打击后 2–3 帧切=结果/反应。与 08 层「蓄爆定余」的定拍共用同一节拍源。
- **呼吸点**：连续快速剪辑后必须给静止镜头或慢动作，让观众处理信息——常配声音抽空（与消音测试联动）。
- **快剪密度表**（super《媒介模式_短剧》）：铺垫 2.5–4s / 悬念 3–5s 渐短 / 爆发 0.5–1.5s / 揭示后余韵 4–8s / 蒙太奇 1–2s；**揭示前的镜头越来越短越来越碎，揭示本身反而给一个较长的定镜**——让观众看清那张脸。
- **隐藏剪切**：motivated wipe（身体或暗色物体填满画框）要标在分镜上让剪辑预期（professional-storyboard）。序列不许在对话说完时「就地停下」——以 settling 收尾镜结束或故意拒绝 settling。
