---
name: novel-analyze
description: 把长篇小说、连载网文或多集散稿拆成可追溯的原著分析——章节索引、改编价值快评、逐章功能、剧情单元与节奏聚合、人物设定归并、改编价值判定与分集候选。用户提出"导入小说/拆这本书/分析原著/值不值得改短剧"时使用；只读分析，不写剧本、不建资产。
source_skill: vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-novel-analyze
merged_from: drama novel-analyze + professional(beat三句话/物件证明) + film-storyboard-generator(类型路由)
cinema_element: 剧本结构 / 主题立意 / 改编价值
---

# S01 · 原著分析

> 从 drama `short-drama-novel-analyze` 拆出的独立阶段。只读结构化分析，产出交 `02-开发分集`。

## 输入 / 输出

- 读：原著/梗概/多集散稿
- 写：`原著分析.md`
- 门禁：无（叙事根基层）

## 管道（drama 原版 S0–S5）

| 步 | 做什么 |
|---|---|
| S0 章节索引 | 建立可追溯的章节定位 |
| S1 改编价值快评 | 快速判是否值得拆 |
| S2 逐章功能提取 | 每章在结构里起什么作用 |
| S3 剧情单元与节奏聚合 | 把章聚成剧情单元，看节奏分布 |
| S4 人物与设定归并 | 人物线、设定归并去重 |
| S5 改编价值与分集候选 | 给判定 + 分集候选，交 `02-开发分集` |

## 并入方法

### beat 三句话（professional-storyboard）
每个剧情单元写三句：它在全剧的**功能**、它的**情绪**、它的**高潮时刻**。标出"观众必须视觉得知而非台词陈述"的信息——用物件证明而非台词宣告（如稳住不洒的杯子证明手稳）。这套判断延续到 `06-分镜骨架`。

### 类型路由预判（film-storyboard-generator）
分析时标注题材类型（恐怖/动作/悬疑/剧情），供 `02-开发分集` 与 `06-分镜骨架` 激活对应能力模块（恐怖的 3 秒钩子/15 秒节点、动作的蓄力预警等）。

### 伏笔账本
标注原著的伏笔与回收点。drama 原版此处弱；需要长线伏笔账本时，可 `--use N02 chinese-novelist` 切到外部候选（原件 `vendor/参考SKILLS/chinese-novelist-skill-master` 不动）。

### 链路纪律（drama，防越位）
- **覆盖率闸门**：覆盖率不足不进 S3；单章连续失败两次记入 `_progress.md` 后继续其他章。
- **人物归位是候选不是资产**：本层的人物表只是改编候选；剧本接受后才由 `05-视觉资产` 从剧本建立真正的资产身份——绕过这条链等于让原著人物表冒充剧本出现证据。
- **分集候选切法**：按爽点分布、局部戏剧结果与精确交接切，不按章号或字数平均切。

### 索引工具 novel_index.py（drama 原版补遗，来源 short-drama-novel-analyze/SKILL.md）

- **工具定位**：S0–S5 各阶段共用同一个章节索引脚本建立的章节边界，不各自重新切片。它识别阿拉伯数字与中文数字章号（含千/两），只认一种编号单位（章/回/节里出现最多的，其余记进 `ignored_heading_units`），只把短的独立行当标题，剔除开头目录块，按卷分段校验编号；不做编辑判断。
- **四类 problems 停机**：`problems` 非空就停下报告，不带错表进 S1。常见四种——①章号跳号（缺章或抓错标题）②同卷内重号 ③正文极少的章（多半抓到目录残留或卷首页）④无法解析的章号。另确认 `chapter_unit` 与 `ignored_heading_units`（分章单位判断是否正确）、`long_heading_lines_skipped` 是否明显偏大（需与创作者确认手写边界）。
- **verify / coverage / sample 三命令**：`verify` 核对编号、顺序与行号覆盖（插行删行会被报出，同行数原地改写不会）；`coverage` 检查逐章提取的覆盖（先查 `unmatched_files`——命名错误的文件不计入覆盖；覆盖率不足不进 S3）；`sample` 抽样（确定、可复现、首尾必取，供 S1 快评）。
- **无标题原文**：索引返回空表时与创作者确认切分方式，边界手写进 `_work/_index.next.json`（手写行也要带齐 `sequence`/`line_start`/`line_end`，`verify` 逐行检查），通过后再发布。改了原文必须重建索引。

### `_work/` 发布生命周期与 `_progress.md` 断点（drama 原版补遗，来源 short-drama-novel-analyze/SKILL.md）

- **`_work/` 是候选工作区**：Agent 创作产物先写到 `source-analysis/_work/`，完成本阶段机械检查后再发布到正式路径（项目工具可用时用 `project_tool.py publish` + 稳定 artifact-id；独立运行时原子替换正式文件）。不用半成品覆盖 `_index.json`、`_progress.md`、`chapters/*.md` 或聚合产物；`_work/` 不进入交付包。
- **`_progress.md` 断点**：每个阶段都会重写；它用固定 artifact-id `source-analysis:progress`（owner 为 `short-drama-novel-analyze`），S0–S5 每次停靠用同一 id 重新发布。已有部分分析时读 `_progress.md` 从断点续跑，不重跑已完成阶段。

### S1 停靠问创作者机制（drama 原版补遗，来源 short-drama-novel-analyze/SKILL.md）

- **停靠判据**：S1 快评回答"这本书值不值得花全量拆解的成本"，写 `triage.md` 覆盖六件事（故事框架、三类判定比例、开篇替换点、制作负担量级、最大的三处改编风险、分集候选量级），第一行写覆盖率（`coverage_ratio`），结论限于抽样范围。停靠时给出快评与全量拆解的预计耗时，问是否继续。
- **例外与落盘**：创作者一开始就明确说「一次跑完」时仍写 `triage.md` 但不停下等待——它是 S5 要回填对照的第一版假设。停靠时把 `_progress.md` 状态写成 `paused_after_triage`，断点写「下一步：S2 逐章提取」。

### 并发子代理模式（drama 原版补遗，来源 short-drama-novel-analyze/SKILL.md）

- **分工**：子代理只落 `_work/chapters/ch-<N>-extract.md`，主线程机械自检后发布到 `chapters/`，再检查正式目录的覆盖率。能并发就分批并发（每批 5–8 章，等一批落盘再发下一批），不支持就串行——两条路径的写法要求和自检是同一份，只是速度不同。
- **失败兜底**：单章连续失败两次，先记录到 `_progress.md`，继续提取其他章；S2 结束后补齐失败章，仍有缺章时停在 S2，报告缺失范围，不进入全量聚合。

## 边界

只做只读分析；不写剧本、不建资产、不生成媒体、不替创作者决定改编方案。

## 合并来源索引

| 来源 | 并入内容 |
|---|---|
| drama novel-analyze | S0–S5 管道、产物与边界 |
| drama novel-analyze（补遗） | novel_index.py 工具与四类 problems、`_work/` 发布生命周期与 `_progress.md` 断点、S1 停靠问创作者、并发子代理模式 |
| professional-storyboard | beat 三句话、物件证明 |
| film-storyboard-generator | 三类型路由预判 |

## references 细节资产

### 已复制（本地）

| 文件 | 内容 |
|---|---|
| adaptation-triage.md | S1 停靠问创作者：triage.md 六件事、覆盖率与继续/停止判据 |
| adaptation-value.md | S5 改编价值判定与分集候选 |
| aggregation-and-entities.md | S3 剧情单元与节奏聚合、S4 人物与设定归并 |
| chapter-extraction.md | S2 逐章功能提取 |
| stage-contract.md | 原著分析阶段契约：所有权与产物边界 |
| module-action.md | film-storyboard-generator 动作类型模块（类型路由预判：四段式节奏、蓄力预警） |
| module-horror.md | film-storyboard-generator 恐怖类型模块（类型路由预判：3 秒钩子、15 秒恐怖节点） |

### 未复制（见参考源）

- vendor/参考SKILLS/film-storyboard-generator/references/module-ai-director.md
- vendor/参考SKILLS/film-storyboard-generator/references/output-format.md
