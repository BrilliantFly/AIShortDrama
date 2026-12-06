---
name: write
description: 编写或修订可拍摄的中文短剧/漫剧单集 Markdown 剧本，去模板感、去 AI 味、对白有信息量；保留作者原文并规范化现成剧本。用户提出"写/改一集/大纲转剧本/去模板感/续写"时使用；不负责资产、分镜、提示词。
source_skill: vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-write
merged_from: drama write + ai-drama-director(台词逐字保真) + professional(每场三句话/删镜测试) + film-storyboard-generator(铁则)
cinema_element: 剧本结构 / 人物弧光 / 对白
---

# S03 · 剧本创作

> 从 drama `short-drama-write` 拆出。产出 `剧本.md`，是 `04-节奏审计`、`05-视觉资产`、`06-分镜骨架` 的共同上游。

## 输入 / 输出

- 读：`故事设定.md`、`分集地图.md`
- 写：`剧本.md`
- 门禁：`check_prompt_content.py`（对白/台词体检）

## 剧本格式契约（drama screenplay-format，机械门依赖）

- 场景标题：`## <场景ID> <内|外|内外> · <地点> · <时间/天气>`——下游分镜"来源"字段以场景 ID 开头解析，**ID 必须真实存在**。
- 对白：`角色名（可选表演提示）：台词`；生产标签 `[VO]` `[OS]` `[SFX]` `[画面文字]` `[连续性]` `[转场]`。
- 反歧义 SCR-18：动作段落**不要以「短语＋全角冒号」开头**（与对白语法撞车）。
- 剧本中不出现：完整资产说明、镜头表/景别/运镜、图片视频提示词、审查结论。

### The preceding plot 输出结构与 Shot-N 段式（ai-drama-director）

**适用条件**：下游分镜采用 ai-drama-director 的 15 秒小段方言时使用；本层不改变上面的剧本格式契约，只是交接给分镜层的段式约定——剧本本身仍按 `## 场景标题 + 对白/动作段落` 写，Shot-N 结构在分镜层落地。

每段（15 秒容量单位）统一结构：
- **段首状态行**：`The preceding plot: [上一段结束后的剧情状态 + 当前演员站位 + 前后景关系 + 情绪状态 + 道具连续性]`——只写上一段结束后的状态，不概括整场戏、不加新剧情动作；**第一段也必须写**（故事刚开始，本段为当前场景开端，角色位置与情绪从剧本设定开始）。
- **每镜行**：`Shot-N：[景别] / [运镜] / [画面内容]`；有台词时必须逐字带「」台词（见台词逐字保真）。不写焦段/光圈 T 值（主流文生视频模型不识别且占 token），需要电影质感用"浅景深 / 大光比 / 长焦压缩 / 广角畸变"等描述性语言替代。
- **每段结尾统一加一句**：`▶️ 制作音效，不制作音乐（No Music），不制作字幕（No subtitle）`。

## 声音分层清单（★跨层契约）

成稿时在剧本末尾追加 `## 声音分层`，逐条列出全部发声与文字层：
层级（dialogue/VO/OS/SFX/ambience/music/画内文字）、归属场次、内容简短指称、口型处理（动嘴/闭嘴/无人）。
内容列写指称不抄整句，不用「角色：」格式（避免被时长脚本计为对白）。
下游 `06-分镜骨架` 转场口型、`10-声音设计`、`14-剪辑成片` 都照此表执行；改剧本时必须同步更新。

## 时长/语速估算（计数口径）

`dialogue_characters`（含标点）用于 VO 占比；`voiced_characters`（去标点）换算秒数——**两个计数不混用**。
`[画面文字]`/`[SFX]`/`[转场]` 占画面时间但不在秒数里。估算是参考不是门禁，但有目标时长时须通读判断能否容纳。
**脚本本体已搬运（2026-12-05 补）**：`scripts/screenplay_index.py`（剧本→结构化索引，行/段分类的唯一口径）+ `scripts/duration_estimate.py`（读 `screenplay-index.jsonl` 估时长，只报数不判优劣，无声明语速时明说"秒数不可导出"）。`references/script-craft.md` L278/L502 两处引用的"时长估算脚本"即此二者，此前正文引用但脚本缺失。

## 并入方法

### 台词逐字保真（ai-drama-director）
写出的台词一经确定，下游 `06-分镜骨架` 与 `12-视频提示词` 必须逐字复制，不翻译/改写/删减/合并/润色；角色名不本地化。本层是台词的唯一真相源。

### 每场三句话 + 删镜测试（professional-storyboard）
每场写一句功能、一句情绪、一句高潮时刻；写完后对每场做删镜测试——删掉这场若不影响故事，就删掉它。需要观众视觉得知的信息用物件/动作证明，不用台词陈述。

### 铁则（film-storyboard-generator）
对白信息量足够但不灌水；有钩子/悬念/爆发/收尾的完整节奏，禁止全程匀速；剧本绝对还原时不删改不意译。

### 声音分层（drama 主 skill 第 9 步）
剧本末尾可写 `## 声音分层`，与后续 `10-声音设计`、`14-剪辑成片` 的口型处理一致。改写剧本时要核声音分层是否随台词更新。

N03 门禁（H8 防线）：`python SKILLS/check_dialogue_voice_plan.py --script 剧本.md --plan voice_map.json --report voice_plan_gate.json`。识别 `<d>[Lang]...</d>` 对白，含对白但说话人没有 PLAN-VOICE 映射直接 FAIL；无对白 SKIP。N09 装配前复跑同一门。

### 支点场单线自检（drama write 第 10 步，判据 references/script-craft.md「冲突场景的发动机」）

交稿前对本集支点场（冲突、摊牌、告别、转折等承担本集主要戏剧功能的场）做单线自检：整场只有一个回合、「入题—一个交互—场尾收束」中间无阻力或策略变化的，按**冲突场景的发动机四要素（目标 / 反对 / 转向 / 退出）**增补对抗回合或方向性转向；只增补节拍与动作，不改既有台词走向、场尾语义与结尾功能。事务性、过渡与纯情绪场保持简洁不算缺陷。支点场未过自检即未完成，报告逐场点名。

### 开场第一拍（drama write 写作要求，references/script-craft.md「开场接住进入状态」）

全集第一拍应能独立形成钩子，接住分集地图交来的进入状态——观众从第一个可感知动作就知道"现在谁在要什么"，不靠铺垫性说明开场。

### 环境作为载体（drama write 写作要求，references/script-craft.md「环境作为载体，不是布景」）

本集支点场让一个**前文已出现过的**环境载体（光、声响、温度、同一物件的状态）随该场转折改变，改变方向与本场剧作状态一致，写成可拍的具体差异；不为这一场新造场景或天气。事务场、过场不套用。环境不计入情绪触点与反转计数，不计数不等于不能承载。

### script-craft 专项机关（drama references/script-craft.md，按需读取）

专项规则只在输入真正以它为发动机时启用，普通决定、普通物件和模糊时间压力不升级成同一套机关：

- **艰难选择**：把一拍写成选择时两个方向都要活着，检查两边价值。
- **证据**：证据先改变判断再改变关系；判断转折依赖争议证据时检查证明边界。
- **有限单位**：次数/轮次/呼吸/节拍按完成状态计数，各单位在边界内完成所需状态。
- **精确死线**：倒计时先算动作容量，不要只写数字；突出精确死线时检查动作容量。
- **能演的不说**：[VO]/内心独白与痛点交代有专门界线。

自检若增添了输入没有要求的机关，撤去新增机关。

## 边界

不负责资产、分镜、媒体提示词或终审。改写后要路由 `04-节奏审计` 重跑。

## 合并来源索引

| 来源 | 并入内容 |
|---|---|
| drama write | 可拍摄剧本、去模板感、时长估算、声音分层 |
| drama write（补遗） | 支点场单线自检（目标/反对/转向/退出）、开场第一拍、环境作为载体、script-craft 专项（选择/证据/有限单位/精确死线） |
| ai-drama-director | 台词逐字保真（本层为唯一真相源） |
| professional-storyboard | 每场三句话、删镜测试、物件证明 |
| film-storyboard-generator | 节奏铁则 |
| ai-drama-director（补全） | The preceding plot 段首状态行 + Shot-N 段式（15 秒小段方言适用） |

## references 细节资产

### 已复制（本地）

| 文件 | 内容 |
|---|---|
| dialogue-craft.md | 短剧对白方法：对白的工作定义与规则分级 |
| production-format-dialect.md | 生产剧本格式与写作工艺（去模板感、对白信息量） |
| scene-sound-dramaturgy.md | 场次级声音戏剧设计：声音分层清单的戏剧依据 |
| screenplay-format.md | 中文短剧 Markdown 剧本格式（格式契约，机械门依赖） |
| script-craft.md | 剧本方法：冲突场景的发动机四要素、开场接住进入状态、环境作为载体、艰难选择/证据/有限单位/精确死线专项机关 |
| density-scoring-sheet.md | 细节密度评分卡（24+24，6 项×0–4 分，合计≥28 且两项≥2）；**可选校准**，非硬门禁——drama 明确不把统一字数/比例设为质量门槛（2026-12-04 补齐） |
| stage-contract.md | 剧本阶段契约：所有权与产物边界 |

### 未复制（见参考源）

- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-write/references/scene-handoff-capsule.md
- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-write/references/substitutable-realization.md
