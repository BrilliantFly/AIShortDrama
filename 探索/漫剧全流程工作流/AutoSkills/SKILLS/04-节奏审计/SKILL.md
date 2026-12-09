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

**静默/停顿作为行动与「这场能不能不用对白」（screenwriting 增量，2026-12-09 吸收）**

第 3 项「信息/留白」的判据扩写：静默与停顿本身就是行动，不写台词不等于空场；留白点核对的是动作、反应镜与呼吸是否成立，不以条数衡量。每场问一次「这场能不能不用对白仍成立」，成立则改用动作/反应镜维持呼吸，并在报告里引剧本原句或动作作证据引文。不新增门禁，不把留白数量做成硬阈值。(来源: screenwriting-skills·sw-dialogue, 2026-12-09 吸收)

### 补充诊断：三层去 AI 味与严重度分级（来源 oh-story-claudecode，2026-12-08 吸收）
> 五项节奏审计之上的**文本层**诊断，只在剧本/台词审计时启用；与五项并行，不替代 any 既有门禁。严重度映射方便与审片反馈对齐。

- **三层扫描（按顺序，先定故事成立条件再调场景用笔最后修词句）**：
  1. **表达层**：公文/翻译腔、套词复述、空洞修饰、破折号滥用；
  2. **用笔层**：无功能材质穿搭/空镜摆设、纯动作碎句抽干内心、大段文字墙、水戏；
  3. **故事层**：因果缺口、人物动机失真、反派降智送头、伏笔无依据。**剧情缺口未授权时不得用总结句或微动作遮盖**。

**逐级失败让主角多知道一件事（screenwriting 增量，2026-12-09 吸收）**

故事层诊断逐次核对：每次失败之后主角是否获得一条此前不知道的信息，并以剧本原句作证据引文写下「这一级新知道的那句话」；两次失败之间没有新信息的，并场或改写，禁止靠重复失败充 beat。只作人工核对，不进报告 PASS/FAIL 机械判定。(来源: screenwriting-skills·sw-story-structure, 2026-12-09 吸收)

- **严重度四级（移植 S1–S4，映射到本包口径）**：`S1/必须改`（设定冲突、动机失真、关系跳变）→ `S2/必须改`（卖点缺失、冲突走过场、情绪平直、无钩子）→ `S3/建议改`（可删水戏、标点刷屏、格式影响阅读）→ `S4/可不改`（密度提示类）。审计报告禁用"脚本名/字段名/PASS/FAIL"等工程词，改说"第 N 场「引文」必须改/建议改/可不改"。
- **确定性预检只是线索**：零命中不代表通过；命中项须回到三层扫描语境判断。改稿前留原稿备份供对照撤回；改后复扫，退化性硬阻断（复读/截断/占位符/工程词）必须重写受损段再核事实。
- **边界**：表达层可直接改；改变事件、动机、结果或新增成立条件须出设计提案获授权。本包只取诊断方法与分级，不复制其 JS 脚本（宿主与许可不同）。

### 去 AI 味门禁两级严重度（增量/边界，2026-12-09 吸收）
> 新增自有门禁 `check_deslop_lint.py` 的分流口径，与上文三层扫描 + S1–S4 严重度并行，不互相覆盖。

- **D 去 AI 味两级严重度（增量/边界）**：`review_required`（mechanical，表面形态本身就成问题，如固定对比句式）强制清零或逐条附保留理由；`advisory`（semantic，同一形态可能承担叙事功能）回语境判断再定，不机械清零。白名单逐句豁免（按字面片段精确匹配，不按正则或继承）；整篇显式豁免用 `<!-- 去味:跳过 -->` 标记且仅在显式启用时生效。S1–S4 仍管剧情/卖点/格式的严重度排序，两级严重度只管文本形态分流；本条不搬参考脚本。(来源: oh-story check-ai-patterns.js·severity/review 分流与白名单, 2026-12-09 吸收)

### 爽点密度、题材曲线与钩子分层的增量审计（2026-12-09 吸收）
> 与"审计五项"及既有收紧/松开/破水平并存，只作参考与核对，不把章数当硬门禁。

- **W2 爽点密度（增量/边界）**：按"3 章一小爽 / 10 章一大爽 / 爽后短暂缓冲"核对；漫剧按 beat 折算而非硬套章数——小爽看短周期内是否有可见回报，大爽前核对是否有铺垫蓄力，大爽后核对是否留反应/缓冲 beat；密度偏离只记节奏风险，不据此判 PASS/FAIL。(来源: wangwenwrite·§3.3 爽点密度标准, 2026-12-09 吸收)
- **W4 题材级节奏曲线模板（增量/边界）**：把"压迫→隐忍→掉马→碾压→后悔"作为扮猪吃虎类题材的参考曲线，核对各段是否有对应 beat；它是可选模板，**不是硬门槛**，与既有"收紧/松开/破水平"曲线判断并存、不替换——前者看题材套路是否走完，后者看单场情绪是否变化。(来源: wangwenwrite·§3.1 三大爆款节奏公式, 2026-12-09 吸收)
- **F2 三层钩子分层审计（增量/边界）**：按主钩子（核心悬念）/次钩子（衍生疑问）/情绪钩子（读者期待真相的时点）逐层登记，并核对"每次接近真相设合理障碍"是否只增谜面不推进；与 `end_on_peak` 联动——集尾应落在三层钩子中至少一层被抬高或被回答一处的位置，钩子重复堆叠而无阶段答案记空转风险。(来源: fanqie-short-story·第6步 章节设计与钩子设置, 2026-12-09 吸收)
- **N1 倒计时悬念核对（增量/边界）**：对 02 侧登记的「倒计时条目」（危险源/观众何时知道/角色何时知道/倒计时为何物/爆发点）人工核对两件事——观众与角色的知情时点是否与剧本呈现一致（观众先知、角色后知或同步，须与登记相符），以及**等待期间危险源是否反复可感知**：爆发前至少有可数的回访拍（滴答声/倒计时画面/症状加重），整段等待一次都不回访的按悬空登记报告。参照希区柯克「桌下炸弹」。只作人工核对，不进 PASS/FAIL 机械判定。(2026-12-09 吸收，N1 第三轮·参照)

**预感—延迟—兑现三方对账（04 侧反转，screenwriting 增量，2026-12-09 吸收）**

对 02「揭示账本三元组」逐条人工对账：预感是否在 06 / 08 / 10 三层兑现（视觉 / 表演 / 声音），延迟期间是否真有阻力或误解挡住兑现，兑现是否落在登记的那集那场。反转落点行须写清「预期建立于 X / 预感给于 Y / 兑现于 Z」，各附剧本证据引文；写不清即按线索不足报告，不进 PASS/FAIL 机械判定。(来源: screenwriting-skills·sw-scene-craft, 2026-12-09 吸收)

**巧合三禁诊断与主题态度起终点（screenwriting 增量，2026-12-09 吸收）**

诊断遇巧合救场时，核对是否违反「确需巧合须尽早引入并登记为既定条件 / 中点后不用巧合 / 结局转折禁用巧合」三禁，与 02 巧合登记对齐；落入即要求改写成因果链，只作证据引文提示。主题维度按主角与对手对同一主题各写一行「起点态度 → 终点态度」核对：主题不变、态度变，主控思想从高潮反推；报告只列引文与差距，不作机械判定。(来源: screenwriting-skills·sw-story-structure / sw-premise-theme, 2026-12-09 吸收)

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
| screenwriting-skills·sw-character-conflict / sw-dialogue / sw-story-structure / sw-premise-theme / sw-scene-craft（2026-12-09 吸收） | 本层 B 档增量：逐级失败新信息与巧合三禁（sw-story-structure）、静默/停顿与无对白测试（sw-dialogue）、预感—延迟—兑现反转对账（sw-scene-craft）、主题态度起终点（sw-premise-theme）；sw-character-conflict 的对应条文落 02/03。全部人工清单 + 证据引文，不机检 |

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
