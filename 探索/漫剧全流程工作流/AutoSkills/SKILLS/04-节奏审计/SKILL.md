---
name: rhythm-audit
description: 对已写成的单集剧本做独立的注意力管理审计——beat 密度、情绪曲线、信息/留白配比、反转落点、台词时长。用户提出"检查节奏""情绪曲线平不平""哪里该留白""台词挤不挤""反转够不够"时使用；不写剧本、不改分镜，只出审计结论并路由回 owner。
source_skill: 节点契约/04-叙事节奏.md
cinema_element: 叙事节奏 / 情绪曲线 / 留白
---

# S04 · 叙事节奏审计

> drama 原流程把节奏契约写在 develop 里，但没有**独立审计节点**——
> 节奏问题往往到成片才发现。本 skill 把"注意力管理"变成可验收的独立产物。

## 输入 / 输出

- 读：`剧本.md`
- 写：`节奏审计.md`（下游 `07-运镜设计` 读它来配镜）
- 门禁：`gate_root:check_n2_skills.py`（每镜诊断段 + 情绪曲线检查）

## 审计五项

| 项 | 判据 | 不合格信号 |
|---|---|---|
| 1. beat 密度 | 每场 2–3 个 beat，超 4 个说明想说的太多 | 一场塞 5+ 个信息变化 |
| 2. 情绪曲线 | 全场必须有收紧/松开/破水平之一，不能同一情绪到底 | 全片一个调 |
| 3. 信息/留白 | 每场至少一处留白或反应镜，不是连续给信息 | 句句有台词、无反应 |
| 4. 反转落点 | 关键 beat 有预期建立→打破 | 反转无前置铺垫 |
| 5. 台词时长 | 单镜台词字数与镜时长匹配，不挤掉动作 | 15–27 字塞进 2 秒镜 |

### 补充诊断：三层去 AI 味与严重度分级（来源 oh-story-claudecode，2026-12-08 吸收）
> 五项节奏审计之上的**文本层**诊断，只在剧本/台词审计时启用；与五项并行，不替代 any 既有门禁。严重度映射方便与审片反馈对齐。

- **三层扫描（按顺序，先定故事成立条件再调场景用笔最后修词句）**：
  1. **表达层**：公文/翻译腔、套词复述、空洞修饰、破折号滥用；
  2. **用笔层**：无功能材质穿搭/空镜摆设、纯动作碎句抽干内心、大段文字墙、水戏；
  3. **故事层**：因果缺口、人物动机失真、反派降智送头、伏笔无依据。**剧情缺口未授权时不得用总结句或微动作遮盖**。
- **严重度四级（移植 S1–S4，映射到本包口径）**：`S1/必须改`（设定冲突、动机失真、关系跳变）→ `S2/必须改`（卖点缺失、冲突走过场、情绪平直、无钩子）→ `S3/建议改`（可删水戏、标点刷屏、格式影响阅读）→ `S4/可不改`（密度提示类）。审计报告禁用"脚本名/字段名/PASS/FAIL"等工程词，改说"第 N 场「引文」必须改/建议改/可不改"。
- **确定性预检只是线索**：零命中不代表通过；命中项须回到三层扫描语境判断。改稿前留原稿备份供对照撤回；改后复扫，退化性硬阻断（复读/截断/占位符/工程词）必须重写受损段再核事实。
- **边界**：表达层可直接改；改变事件、动机、结果或新增成立条件须出设计提案获授权。本包只取诊断方法与分级，不复制其 JS 脚本（宿主与许可不同）。

## 输出格式

```markdown
## 节奏审计 · <集号>
- beat 清单（机器可读，每行一条）：
  - B1：<beat 内容一句>｜类型：<交代|进入|揭示|对峙|转折|崩塌|和解|离开>｜情绪：<一个情绪词>｜场景型：<内景|外景|Day|Night|天气>｜动作型：<无|打斗|追逐|道具特写|静默>
  - B2：……
  > 场景型枚举只描述**时空与天气**（值域三方同源约定见 `../字段契约.md`）；恐怖/悬疑/科幻等题材向布光由题材信号（N02 题材卡）触发，不写进场景型。
- 曲线走法：收紧 | 松开 | 破水平 —— <依据>
- 留白点：<镜号>（反应镜/无台词）
- 反转落点：<镜号>（预期建立于 <镜号>）
- 台词时长体检：<超长镜号列表 或 无>
- 结论：PASS / 待调整（列具体镜号）
```

**beat 类型是全链的骨牌**：8 类定义见 `references/02-剧情功能与镜头方案.md §二`。
下游 06 把它写进 L0 `- beat类型:`，07 据此取景别序列（揭示→插入镜、对峙→正反打、转折→唯一一次破格），
09 据此决定是否允许色板 shift（只在"转折"beat）。**类型判断只用关系/信息是否发生变化，不靠情绪词猜。**

| 类型 | 判据（关系/信息变化） | 镜头配比（写入 L0 骨架参考） |
|---|---|---|
| 交代 | 观众新知道"这是哪、有谁、何时" | 大远景/定场 → 中景 → （可选）近景 |
| 进入 | 角色新进入空间，戏开始 | 远景（从外）→ 过肩/跟随 → 中景落位 |
| 揭示 | 观众新看到关键信息 | 中景/近景反应 → **插入镜** → 近景变化 |
| 对峙 | 两人立场新发生对撞 | 双人中景 → A 单打 → B 单打 → （反应）→ 双人/破水平 |
| 转折 | 事情变了、情绪翻面 | 旧情绪稳住 → **唯一一次破格** → 新情绪 |
| 崩塌 | 角色撑不住了 | 近景 → 大特写 → 空镜/负空间 |
| 和解 | 张力松开 | 中景 → 拉开远景（一镜完成） |
| 离开 | 人物被还给环境 | 中景 → 背影远景 → 大远景 |

## 合并来源

| 来源 | 合并内容 |
|---|---|
| drama `short-drama-develop` | 节奏契约的提出（本 skill 负责审计那一半） |
| `tudou-shotlist-builder` 的 `MICRO_BEATS` / `MINIMAX_H3_CINEMATIC_RHYTHM` | 微节拍与节奏工程（调研补充后细化） |
| `导演运镜` 的 8 种 beat × 镜头配比 | beat 类型与镜头密度的对应（供下游运镜参考） |
| oh-story-claudecode（2026-12-08 吸收） | 表达/用笔/故事三层扫描与 S1–S4 严重度映射；只取诊断方法，不复制 JS 检测脚本 |

## 边界

只出审计结论，不改剧本。发现节奏问题只报告并路由回 `03-剧本创作`。

## 为何独立

develop 管改编方案，本 skill 管"已写成剧本后的可执行检查"。两者时点、判据、门禁都不同——
合并会让节奏问题继续推迟到成片暴露。

## references 细节资产

### 已复制（本地）

| 文件 | 内容 |
|---|---|
| MICRO_BEATS.md | tudou 微节拍表（合并来源 MICRO_BEATS） |
| MINIMAX_H3_CINEMATIC_RHYTHM.md | tudou H3 电影感节奏工程（合并来源 MINIMAX_H3_CINEMATIC_RHYTHM） |
| 02-剧情功能与镜头方案.md | 导演运镜与机位构图：拆 beat 方法与八种 beat × 镜头配比 |

### 未复制（见参考源）

- vendor/参考SKILLS/tudou-shotlist-builder/reference/CAMERA_EMOTION.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/HELL_GRIND_ADAPTATION.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_ACTOR_DIALOGUE_CRAFT.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_AUDIO_REFERENCE_BINDING.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_BASE_EN.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_CROSS_CLIP_EDIT_CONTINUITY.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_DIRECTORIAL_NATURAL_LANGUAGE.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_DUAL_PROMPT_CONTRACT.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_EMOTION_PERFORMANCE.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_FULL_REFERENCE_EN.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_LONG_SCRIPT_UNITS.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_MICRO_EXPRESSION.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_PLATFORM_LIMITS.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_ROUTING.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_SCENE_GROUNDING_AND_RUNTIME.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_SOURCE_COVERAGE.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_TIMING_ENGINEERING.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/PLAN_TYPES.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/PROMPT_DENSITY.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/PROMPT_PATTERNS.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/SPATIAL_BLOCKING.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/STORYBOARD_NINE_GRID.md
- vendor/参考SKILLS/tudou-shotlist-builder/reference/STYLE_BLOCK.md
- vendor/参考SKILLS/导演运镜与机位构图/references/01-情绪与镜头的对应.md
- vendor/参考SKILLS/导演运镜与机位构图/references/03-景别机位与朝向.md
- vendor/参考SKILLS/导演运镜与机位构图/references/04-运镜.md
- vendor/参考SKILLS/导演运镜与机位构图/references/05-构图与画幅.md
- vendor/参考SKILLS/导演运镜与机位构图/references/06-连续性与分镜.md
- vendor/参考SKILLS/导演运镜与机位构图/references/07-提示词写法.md
- vendor/参考SKILLS/导演运镜与机位构图/references/08-术语对照与索引.md
- vendor/参考SKILLS/导演运镜与机位构图/references/09-附录-从成片反推机位.md
- vendor/参考SKILLS/导演运镜与机位构图/references/10-一分钟机位口播模板.md
- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-develop/references/episode-design.md（节奏契约字段出处，已复制到 `SKILLS/02-开发分集/references/`）（节奏契约字段出处，已复制到 `SKILLS/02-开发分集/references/`）
