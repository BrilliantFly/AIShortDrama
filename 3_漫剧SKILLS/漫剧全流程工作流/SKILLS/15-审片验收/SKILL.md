---
name: review
description: 对成片与各阶段产物做验收——审美四问、无声复述测试、手/腕关节单独一遍、四查诊断、逐项审片报告。用户提出"审稿/检查剧本/审查模板感/审片/根据生产观察校准"时使用；只写问题与修订要求，不代替负责人改来源文件。
source_skill: 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-review
merged_from: drama review + professional(无声复述/手腕关节) + 导演运镜(四查诊断) + director-storyboard(自我审计) + film-generator(铁则10条/validate脚本)
cinema_element: 情绪传递 / 审美验收
---

# S15 · 审片与要素验收

> 从 drama `short-drama-review` 拆出。**合规门禁查"对不对"，本层查"好不好看"**——两者正交。
> 电影分析指出：9 道门禁全查合规，没有一道查审美，导致"全绿但像会动的剧照"。

## 输入 / 输出

- 读：成片/、`分镜.md`（全层产物）、全部阶段产物
- 写：`审片报告.md`
- 门禁：`check_review_report.py`（报告落盘）+ `check_aesthetic.py`（审美四问，新项目 `--review-file`）
- 只写问题/结论/修订要求，**不代替 owner 改来源文件**

## 审美四问（check_aesthetic 强制显式回答）

审片报告必须实质回答四问，占位符（N/A/略/无）与过短回答不通过：
1. 情绪开关是否被触发（预警+声音是否让人入戏）
2. 有没有电影感镜头（不是全程平铺）
3. 对白有没有模板感
4. 构图是否单一

**门禁只查回答存在，不判真假**——审美真假只能人判。把它做成判定器会诱导刷答案骗门禁。

## ★审美验收（professional-storyboard，drama 完全没有）

- **无声复述测试**：关掉声音，观众能否仅凭画面复述这段？在哪一步复述失败——失败点就是视听语法漏洞。
- **手/腕关节单独一遍**：生成或绘制的近景，单独检查手指数、腕关节接驳、持物、服装连续性——与脸和构图分开做一遍。
- **诚实清单**：列出每个未定镜头、已知偏差、借用的模式及其来源。

## 四查诊断法（导演运镜）

拿来一条"平"的镜头/提示词，按序查主因：① 有没有回答"相机在哪" ② 机位对不对情绪 ③ 运动有没有三参数 ④ 有没有自相矛盾/否定句。只改机位与运动，主体动作外观一个字别动。

## 自我审计（director-storyboard）

每镜解释"为什么"：为什么这个焦段/景别、为什么这样构图/站位、C-to-C 过没过——引用真书章节。

## Finding 六要素（无效 finding 示例：'对白很弱'）

每条问题必须含：稳定规则 ID、文件+标题 ID/行号、有界引文或冲突事实、观众/连续性/制作影响、必需结果+不变事实、owner+严重程度+open/closed。
严重程度四级：`blocker`（不安全/不可交付/流程走错）、`major`（明显破坏剧情理解/连续性/制作结果）、`minor`（有影响不阻断）、`note`（创作选择/润色）。
四结论：`APPROVE` / `APPROVE_WITH_NOTES` / `REVISE` / `PROVISIONAL`。
优先非作者 reviewer；"不凭感觉"：'不够凌厉''节奏平'不构成 finding，除非指到具体镜号与缺失项。

## 投产前闸门（花钱前只查可证明事实）

①续接路由真开着（连拍回合却全 false 记 blocker）②每张有脸画面有身份来源 ③起始帧没被裁切（切到头顶/下颌/持械手→退回重出）④画幅档位与画面条件相容（低步数+暗场夜雨+快速横摇不整集叠加）⑤闸门结论落盘（审查/ 为空不能声称"审过了"）。

## 武打 Blocker（rubric-fight-action）

B1 接触点没有共享；B2 四问读不出（谁用什么攻击/对方如何格挡/哪里接触/双方如何弹开）——接触结果四栏（未碰到/被截住/滑开/直接命中）混写即 B2；B3 兵器未建项未上锁；B4 一镜走完整招；B5 命中没有后果（在命中后的镜里找可见反应）；B6 交接断链（接力行与下一镜起点矛盾）。
招式名可删测试：删掉所有招式名与高燃形容词后仍能还原攻防顺序，还原不出即报 B2。

## 动作速度审查（rubric-visual-motion）

高速动作的速度由**短促动词与短句**承担，被 slowly/gently/"缓缓" 包住即 finding；多人并列句（应 as/while 挂载）即 finding；双人同时接触未错开 0.3–0.5s 即 finding。

## 铁则 + 校验脚本（film-storyboard-generator）

按铁则 10 条逐项过（剧本还原、节奏张弛、每镜单一信息、防 AI 崩坏等）；用 `validate_storyboard.py` 查镜号连续性、时长上限、提示词必备片段。

## 严重程度与闸门（drama 原版）

Blocker（如 REV-001 画面文字未被镜头承载）必须修；投产前闸门逐项过；按严重程度分派回对应要素 skill owner。

## 审查范围与知识体系（drama review 补遗，来源 short-drama-review/SKILL.md 及 references/）

### 10 类审查范围清单

按范围只读对应资料，不预加载整个项目。全名单（10 类）：

`source_analysis`（原著分析）、`story_script`（故事剧本）、`assets_continuity`（资产连续性）、`image_prompts`（图片提示词）、`storyboard_keyframes`（分镜与冻结关键帧）、`video_prompts`（视频提示词）、`production_outputs`（制作产物）、`full_episode`（整集）、`delivery_privacy`（交付与隐私）、`project_calibration`（项目校准）。

### rubric 文件体系要点

- **按范围对应审查表**：原著分析审查表（rubric-source-analysis）、故事剧本审查表（rubric-story-script：含改编是否守住原著人物主线、已接受节奏档案核对、开场/结尾/中段局部检查）、资产提示词审查表（rubric-assets-prompts：身份/变体/连续性/时代/图片提示词）、视觉运动审查表（rubric-visual-motion：原文落实/镜头/关键帧/视频运动，含动作速度与同时性）、武打动作审查表（rubric-fight-action：速度与同时性仍归视觉运动表）、生产质量门（production-quality-gates）、审查方法（review-method）。
- **判错只认具体形态，不凭"感觉不够"**：母题（首次出现无承接，或承接无登记含义，cite 两处镜号）、表情投影（剧本写了反应而镜头三处均未承载；分镜自创反应记 `note` 不报）、场级推进（同场首尾人物状态/空间关系/信息占有均无可见变化才报；已点名为过场的不报）。
- **审查文件只保留修订所需的最小证据**，不复制完整私有输入；引用只用文件名、标题 ID、行号或短引文，不建第二套状态。

### 反模板修订（references/anti-template-repair.md）

"像模板"本身不足以构成 finding——先定位重复机制怎样伤害当前故事。诊断四层：**因果重复**（每轮靠陌生人/巧合/对手自曝救场）、**策略重复**（所有人物同一套质问—否认—提音量）、**表达重复或过度工整**（同构微动作、过度解释、过度收口、信息密度均匀、代价被自动清空）、**镜头重复**（每句台词 close-up + push）。只有能引用至少两个位置并说明损失才发重复 finding；单次使用类型惯例不是模板罪证；有意的仪式、喜剧节拍、人物口癖按反例处理。修订不是换同义词。

### 项目校准（references/project-calibration.md）

- **生产观察必须绑定准确版本**：`generated_result` 类观察要写明对应提示词/镜头标题、参考图顺序、制作形态/配置和结论适用范围——它可以支持项目内校准，但不能自动变成跨项目、跨配置或跨制作方式的定律；`input_reference` 类观察只支持参考准入。没有授权观察时只写"文字风险"，不声称看见缺陷。
- **试跑选代表不随机**：按项目风险选互相有差异的代表（身份近景/双人潜台词/多人同框/手部道具接触/可读文字/大动作/高难度光影/首尾帧接续，最重要的是 lookdev 风格帧）。
- **诊断五步**：直接观察 → 文本定位 → 替代解释 → 有界结论 → 修订路由。
- **先定处置再谈修订**：保留 / 后期处理 / 局部编辑 / 重新提交 / 改写，按"缺陷是否落在文字可控范围、是否已复现"两条判据分开；不要用增加形容词回应重复缺陷，诊断指向结构就改结构。

## 合并来源索引

| 来源 | 并入内容 |
|---|---|
| drama review | 严重程度、Blocker、投产前闸门、分派边界 |
| drama review（补遗） | 10 类审查范围全名、rubric 文件体系要点、反模板修订四层诊断、项目校准（生产观察绑定输入版本） |
| professional-storyboard | 无声复述测试、手腕关节单独一遍、诚实清单 |
| 导演运镜 | 四查诊断法 |
| director-storyboard | 自我审计引用章节 |
| film-storyboard-generator | 铁则 10 条、validate_storyboard.py |
| check_aesthetic | 审美四问 |

## references 细节资产

> 源：`参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-review`（refs 11 个）。
> 原则：SKILL.md 只增不改；references 精选复制＋全量指针；agents/、scripts/ 不搬。

### 已复制（本地）

| 文件 | 内容 |
|---|---|
| references/rubric-source-analysis.md | 原著分析审查表（10 类审查范围之 source_analysis）。 |
| references/rubric-story-script.md | 故事剧本审查表：改编守住原著人物主线、已接受节奏档案核对、开场/结尾/中段局部检查。 |
| references/rubric-assets-prompts.md | 资产提示词审查表：身份/变体/连续性/时代与图片提示词。 |
| references/rubric-visual-motion.md | 视觉运动审查表：原文落实/镜头/关键帧/视频运动，含动作速度与同时性（正文"动作速度审查"直接依赖）。 |
| references/rubric-fight-action.md | 武打动作审查表：交锋可读性与兵器连续性，B1–B6 blocker 判据与招式名可删测试（正文"武打 Blocker"直接依赖）。 |
| references/review-method.md | Evidence-Based 审查方法：规则分级、finding 要件与结论口径（正文"Finding 六要素/四结论"直接依赖）。 |
| references/production-quality-gates.md | 生产质量门：各环节怎么审、返工怎么防（正文"投产前闸门/严重程度与闸门"依赖）。 |
| references/project-calibration.md | 项目级试跑与生产反馈校准：生产观察绑定准确版本、试跑选代表、诊断五步（正文"项目校准"节直接依赖）。 |
| references/anti-template-repair.md | 去模板感：因果/策略/表达/镜头四层重复诊断与误报口径（正文"反模板修订"节直接依赖）。 |
| references/stage-contract.md | 审查阶段契约：只拥有审查结论与修订要求、最小证据原则与规则分级（正文"10 类审查范围/审查文件证据"依赖）。 |

### 未复制（见参考源）

| 文件 | 内容 |
|---|---|
| references/generated-media.md | 成片看片与返工分流指南：EDT-01–23 切点接缝审查、REV-08/10/15 看片反馈归因与提示词调优。 |
