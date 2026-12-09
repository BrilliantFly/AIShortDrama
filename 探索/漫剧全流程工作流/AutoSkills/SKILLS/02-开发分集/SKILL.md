---
name: develop
description: 把小说/梗概/系列笔记发展成可追溯的改编方案——导演阐述、故事引擎、分集地图、节奏契约、题材分支配方。用户提出"开发短剧/做故事设定/分集规划/导演阐述/定画风/这个点子怎么写"时使用；已有单集剧本可直接进写作，不强制补开发文件。
source_skill: vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-develop
merged_from: drama develop + chinese-novelist(外部候选) + film-storyboard-generator(类型/恐怖节奏) + director-storyboard(题材词库) + professional(大师模式署名)
cinema_element: 主题立意 / 叙事节奏 / 伏笔预警
---

# S02 · 开发与分集地图

> 从 drama `short-drama-develop` 拆出。这是**可替换槽位**：`drama-develop`（默认）与 `chinese-novelist`（长线伏笔更强，原件不动画）两候选。
> 切换：`orchestrator.py --use N02 chinese-novelist`。

## 输入 / 输出

- 读：`原著分析.md`（可选）
- 写：`故事设定.md`、`分集地图.md`、节奏契约（`creator_authority.rhythm_profile`）
- 写：001-大纲.md（人工确认后才能进 N03，见「大纲产出与确认停靠」节）
- 门禁：无（节奏档案由 `00-项目路由` 的 set-authority 校验）

## 方向确认问卷（创作级，首次开发时问）

> 来源：novelist `chinese-novelist-skill-master` 的"8 问确认"改造为漫剧版（项目级 4 问在 `00-项目路由` 阶段 0）。
> 执行方式：逐题给选项询问用户；**四问收集完提炼一句"故事核"（谁+想要什么+什么阻止了他+结局基调）请用户确认，确认后进入连续开发，中途不再打断**。

| # | 问题 | 影响的产物 |
|---|---|---|
| 1 | **主题材/辅题材**：从 15 张题材卡中选（跨题材时主题材读整卡、辅题材摘 1–2 条） | genre-cards 召回方向、压力/场面/情绪落点偏好 |
| 2 | **主角设定与核心冲突**：主角是谁、想要什么、什么阻止了他 | 导演阐述、故事引擎、adaptation-map |
| 3 | **爽点偏好与结局气质**：每集回报节奏（快打脸/慢铺垫）、结局走向（novelist 问题 5/8 的合并） | 分集地图钩子、reveal-reversal-payoff 权重 |
| 4 | **节奏档案偏好**：收紧 / 松开 / 破水平，及是否启用留白点 | `creator_authority.rhythm_profile` |

写入规则：第 1–3 问的答案写进 `故事设定.md` 头部**「方向档案」块**（故事核一句话 + 主题材/辅题材 + 主角与核心冲突 + 爽点偏好 + 结局气质，标 `status: accepted`），同时按"提议→接受→写入"三步进 `输入/profile.jsonl`——`故事设定.md` 方向档案是 03/15 核对剧本方向的唯一依据源（SCR-20 / REV-16 读它）；第 4 问写 `creator_authority.rhythm_profile`，不再由下游自定。用户明确说"你定"时，按题材卡 `craft_default` 取值并记录为 `auto`（仍走三步写入，可追溯）。

## 大纲产出与确认停靠（2026-12-09 固化，用户确认方案）

> 方向问卷确认的是**方向级**（`故事设定.md` 头部「方向档案」），本节确认的是**大纲级**（`001-大纲.md`）。两级不可合并，也不改上节四问条文。

**产物**：`001-大纲.md`，三块结构：

1. **故事核**：谁 + 想要什么 + 什么阻止了他 + 结局基调（与 `故事设定.md` 方向档案一致，不得推翻 accepted 方向）。
2. **人物弧线**：每个主要人物一行「起点状态 → 关键转折 → 终点状态」，与 `故事设定.md` 人物档案对齐，不另造人物。
3. **分集梗概**：每集一个小节，含「钩子 / 关键选择 / 集尾」三段 + 必填 intent 三字段：
   - `- 目标情绪:`（前状态→后状态）
   - `- 主角目标:`（本集要什么）
   - `- 关键选择:`（具体动作句，非抽象词）

字段格式必须能被 `check_outline_contract.py` 解析：`- 字段: 值` 或 markdown 表格两种写法均可。

**前提与主控思想（screenwriting 增量，2026-12-09 吸收）**

`001-大纲.md` 故事核节除「谁 + 想要什么 + 什么阻止了他 + 结局基调」外，另加一行可人工核对的全剧证明命题——写成「价值判断 + 为什么（剧中因果证明）」：前者是全剧要证明的价值立场，后者是剧中可举证、由人物行动与因果链支撑的理由，不写进台词；主题从台词宣告变成全剧证明对象。一部戏只立一个主控思想，副命题只补充、不另立方向；命题含糊或多头时先收敛再进分集。本项只作人工核对，不进 `check_outline_contract.py` 门禁、不新增必填字段。(来源: screenwriting-skills·sw-premise-theme, 2026-12-09 吸收)

**人物弧线内心机制（screenwriting 增量，2026-12-09 吸收）**

人物弧线行除「起点状态 → 关键转折 → 终点状态」外，扩列两栏：「意识渴望」（主角想要的具体、可见之物）与「无意识错误信念」（主角以为正确、在特定经历中曾"对"过、实则阻碍他的判断）；另登记「原初场景」（该错误信念成型的那场）与「三个转折场景」（每次离愿望一步却因信念退缩的场景）。弧线只写内心机制与触发场景，禁止「成长了 / 变强了 / 悟了」这类无机制的结论词——没有渴望与错误信念的对冲，就不算弧线角色。仅为写法扩列，不新增门禁字段。(来源: screenwriting-skills·sw-premise-theme, 2026-12-09 吸收)

**中点/低谷登记（screenwriting 增量，2026-12-09 吸收）**

`001-大纲.md` 故事梗概块（或分集地图）须各登记一行：中点假象性质（中点看似赢/实则输，或反之）与低谷「失去一切」的形态；中点与低谷互为反面，不得各写各的。

只登记性质与结论集号（中点集号、低谷集号），供 `04-节奏审计` 核对；不写死具体页数/秒数比例（§79 禁固定比例阻断）。(来源: screenwriting-skills·sw-story-structure, 2026-12-09 吸收)

- **支点动作法**：先定一个违反主角原有价值观的中点动作作支点，再向前推前史、向后推结局；支点动作必须能写成具体动作句供人工核对（做这件事之前他必须是什么人、做完之后世界必须怎样处置他），不是「心态转变 / 想通了」。登记在中点集号旁。(来源: screenwriting-skills·sw-story-structure, 2026-12-09 吸收)
- **中点前后四件事串因果**：中点前的准备 / 中点事件 / 中点后加速 / 低谷各登记一行性质，并与已登记的中点假象性质串成因果链（前一件的性质导致后一件）；不写死页数、比例或固定集数间隔。(来源: screenwriting-skills·sw-story-structure, 2026-12-09 吸收)

**与分集地图的分工**：`001-大纲.md` 是给人审的确认视图（概览 + 意图），`分集地图.md` 是给下游消费的细粒度交接（集间交接 / beat / 节奏落点）。两者同源生成、不互相复制整段；大纲头部写一行「细部见 分集地图.md」，分集地图头部写一行「确认视图见 001-大纲.md」。

**确认停靠**（preview → explicit confirm → write，沿用 `00-项目路由` 生产硬闸门口径）：

1. 生成大纲后先 preview 给用户，明确问"这个大纲是否确认，确认后开始写剧本"。
2. 用户只说"继续 / 都做完 / 没问题"不算本次确认；必须针对这份大纲明确确认。
3. 确认后写 `status: accepted` + 确认日期到 `001-大纲.md` 头部，才进入 N03；未确认停在大纲，不写剧本。
4. 确认后修改大纲须重走确认（改一行也要重新 preview + confirm），并把旧版本归档到 `_work/`。
5. 已有剧本的项目不强制补大纲（不伪造上游），但新项目必须走此闸门。

**与门禁的关系**：`check_outline_contract.py` 读同一份 `001-大纲.md` 做机械校验（blocking: intent 三字段必填 / 拒 `[待补充]` / 关键选择须具体动作句；advisory: 五幕 / plotpoint / setting；词数目标默认 WARN、`--strict` 升 ERROR）。人工确认在前、机械门在后；人工确认过但门禁不过仍须改本层产物，不搞两份大纲。

(来源: 用户确认方案，2026-12-09 固化；闸门口径沿用 00-项目路由 生产硬闸门)

## 每次执行（drama 原版）

1. 锁定创作者契约（制作形态/画风/集数/时长）
2. 探索真正不同的方向
3. 建立故事引擎（人物冲突与系列运动）
4. 把系列运动落到分集（分集地图、集间交接）
5. 做所有者检查并交接

## 节奏契约

按制作形态提出节奏数值，交创作者接受后写入档案（三步：提议→接受→set-authority）。下游 `04-节奏审计` 只按 `status=accepted` 核对。默认字段（drama episode-design）：
`first_hook_seconds=5`、`beat_interval_seconds_max=30`、`opposed_reversals_per_episode_min=1`、`end_on_peak=true`、`reprise_previous_last_beat=true`、`vo_share_max=0.3`、`target_avg_shot_seconds`（真人 2.5/漫剧 3.0）、`close_shot_share_min=0.45`。
提出时须对照：目标模型原生最短时长（平均镜长低于它须多镜容器或调高）；语速须声明 `format.pacing`（如 H3 约 4.1 字/秒），没声明时下游算不出秒数。
**权重裁决**：情绪曲线按题材/项目可选启用，不作全项目硬门槛（见 `11-转场连续性`）。

## 武指/打斗风格子包（★动作文法层，与视觉风格包正交）

子包管"打起来像"，五项取值：攻防密度/接触方式/镜头跟打法/剪辑率与变速点/禁用动作习惯。四个预置子包：
- `action-holdpose`（定格亮相·快切串势）
- `action-sangfu`（阳刚实打·一击一代价；**不用慢镜**，重击靠声音、身体位移与器械余态）
- `action-flywire`（威亚飘逸·大俯仰）
- `action-weapontalk`（见招拆招·器械对话）

五项取值逐字进下游：攻防密度/接触方式 → 分镜"唯一动作"与"视觉依据"；镜头跟打法 → 运镜（L1）；剪辑率与变速点 → 剪辑单 `- 后期：` 行；禁用习惯 → 审查核对项。这是"一个要素贯穿分镜/剪辑/审查三层"的典型。

- **子包之上再挂"攻守结构"一层（2026-12-08 吸收，自有实现）**：子包管"打起来像"（风格），攻守结构管"这场架怎么成立"（叙事）——15 秒以上按三轮换位（对手压制且必有一次重击命中 → 近身双向受力 → 绝境逆转），硬禁单向挨揍与"被轻松闪过"式无回执攻击。该层与风格子包正交：先定子包，再定轮次；细则见 `08-表演动作/references/fight-drama-craft.md §1–2`。来源 martial-arts-director / xuanhuan-combat-director / fight-prompt-director，只取方法不搬招式骨架库。

## 视觉风格包

20 个预置包按五要素（色盘/光线/景别构图/质感/场景母题），翻译成可执行的可见风格要素包，供 `05-视觉资产` 与 `09-光影构图` 逐字引用。

## 叙事武器库（drama 原版补遗，来源 short-drama-develop/SKILL.md 及 references/）

### genre-cards 题材卡（drama references/genre-cards.md，按索引召回，一次只读一张）

实际卡片 15 张（目录 genre-cards/ 下）：**复仇打脸、逆袭、系统流、重生穿越、古装权谋、悬疑规则、家庭关系、亲子隐秘、职场喜剧、身份错位、生活流、仙侠修真、豪门婚恋、破镜重圆、动作任务**。题材卡回答"这个题材更常用哪些压力、场面和情绪落点"，不回答"这一集应该怎么写"；它是 `craft_default`，创作者一句"这部不这么走"即可推翻，绝不出现在交付物里（不写卡名/题材标签/置信度）。跨题材时主题材读 1 张完整卡、辅题材只摘 1-2 条；表中没有的题材按压力来源、人物策略、观众回报、信息权限、可见证据、制作难点六轴线自建。

### premise-devices 前提装置（drama references/premise-devices.md）

主角带着一段已发生过的经历，或获得一套外部授权的能力（重来一世、先知、外部规则），那是叠加在题材之上的**前提装置**——装置取消阻力，必须先给它边界与代价。装置不是题材：它不替代题材卡，也不为它单独建题材；装置装在婚恋/宅斗/修真上时照常取主题材卡。创作者契约（装置给到哪一层）与剧中披露（观众何时知道边界）两层必须分开。

### serial-character-and-memory 连续剧人物与跨集记忆（drama references/serial-character-and-memory.md）

连续剧、长篇改编或人物纵向变化较重时读取：先建立**只供作者决策的前史储备**（不直接倒进首集对白），选择**旧策略开始付出代价的叙事切入窗口**，再记录人物被捍卫的信念、压力测试、**信息权限**和**跨集记忆**（谁在何时知道什么、谁记得什么）。

### 跨集事实账本与单一真相源的增量纪律（2026-12-09 吸收）
> 挂在 `serial-character-and-memory` 的信息权限段；只取思想，不搬脚本、目录或字段实现。

- **B 作者真相 / 读者已知双时间线账本（增量/边界）**：每集维护两条时间线，事件条目至少带 `objective_fact`（客观事实）、`reader_knowledge`（读者截至本集已知）、`reveal_status`（未揭示/部分揭示/已揭示）、`reveal_chapter`；未揭示时 `reveal_chapter` 必须为 `null`。读者视图（对白/画面/梗概/集间交接摘要）禁混入未揭示的 `objective_fact`；查询默认走读者视角，需真相时显式双表对照。与 `reveal-reversal-payoff` 的公平揭示联动。(来源: oh-story tracking-protocol.md·timeline_events + story-explorer.md·timeline 流程, 2026-12-09 吸收)
- **C 单一真相源 + 派生视图 + 漂移检测（增量/边界）**：跨集记忆与 continuity-lock 只维护一份主数据；读者视图、角色状态、伏笔清单等一律由主数据派生、禁止手改。人工改派生视图记 `drift_warnings` 并要求回主数据修正；每次改动作带修订号（乐观锁，版本不符先重读再改），正文改动以 `body_sha256` 漂移识别"改了正文没同步账本"。只取纪律，不搬任何 JS 实现。(来源: oh-story tracking-protocol.md·check 漂移/逐章事务 JSON, 2026-12-09 吸收)

**集间回顾执行路径（2026-12-09 吸收，B#24）**

每集片头回顾二选一，在分集地图集条目登记所选路径：①复用上集成片片段——14 层直接剪入，零重生成成本；②重生成——须登记新提示词并过 12 红线。回顾时长建议 3–8s 内由人工按集内节奏定，不写死比例；回顾字卡"前情提要"的叠加样式与 #23 字幕规范一致（字体/描边/位置样式统一档由 14 层登记消费）。(来源: 第二轮审计 B#24, 2026-12-09 吸收，人工清单不机检)

### mechanism-loop 机制循环与耗尽（drama references/mechanism-loop.md）

单元故事里同一套机制被反复运行、或中段开始重复越写越薄时读取。机制循环是引擎与分集之间的那一层：写清一次运行的完整因果（进入状态→运行→改变什么→出去状态），区分"一次运行"与"一次重复"——重复只换场面不换结果，循环每轮要真实改变状态。

### 麻烦升级与短篇机制的增量判据（2026-12-09 吸收）
> 与 `mechanism-loop`、`premise-devices` 叠加使用，同名处只写增量与边界。

- **W3 锁链式麻烦升级（增量/边界）**：分集地图按"解决旧麻烦→引出新麻烦→设新目标→努力→达成→引出更大麻烦"逐级编排小→中→大麻烦，防中期无新阻力写崩；与 `mechanism-loop` 区分——机制循环看同一机制一次运行的因果与每轮真实改变状态，锁链看麻烦等级与目标如何换挡，二者可叠加但互不替代。(来源: wangwenwrite·§3.4 锁链式推进法, 2026-12-09 吸收)
- **G 短篇机制六维 + 套路风险表（增量/边界）**：单元/短篇机制按六维登记：触发、玩法、产出、升级变奏、限制/反噬、终局清算，并附套路风险表（只复述前世无今生反差、说明书式系统、知情不行动、规则临时改写、80% 后才亮牌等）；与 `premise-devices` 的"边界与代价"衔接——限制/反噬维必须写清机制不能做什么和被反用的条件，防躺赢。(来源: oh-story analysis-short-mechanics.md·机制怎么起效/常见套路, 2026-12-09 吸收)

### reveal-reversal-payoff 揭示/反转/回报/钩子（drama references/reveal-reversal-payoff.md）

需要区分四种动作的条件方法：从承诺选择压力来源；区分揭示、反转、回报与钩子；公平揭示（线索先给观众）；有因果的反转（不是对手自曝或巧合）；回报先于下一股压力（先兑现一部分当集承诺）。

### 悬念信息差与证据释放的增量判据（2026-12-09 吸收）
> 与 `reveal-reversal-payoff` 的公平揭示联动；只取拆解判据，不搬脚本。

- **H 悬念信息差四型 + 证据释放链 + 空转判据（增量/边界）**：信息差分读者领先/角色领先/角色之间/共同误判四型登记；每笔关键证据记录位置→新信息→当时解释→谁验证→引发行动→后续如何重读，有效释放须至少改变信息、嫌疑判断、关系立场、风险或下一步行动之一；阶段答案须是角色能据以行动的暂时结论。连续延迟只增加"还有更大秘密"而无证据/行动/局部答案交付，判为空转并要求改写。(来源: oh-story analysis-short-suspense.md·信息差类型/证据释放链/阶段答案, 2026-12-09 吸收)

### adaptation-map.jsonl 产物契约（drama 原版产物与边界）

长材料改编时本层拥有 `项目开发/adaptation-map.jsonl`：只保留输入 locator/span、去引用的功能摘要、候选去向与未决项，**不复制原文**。原著没有的新增内容登记为 `add` 并列在创作简报里；本层不写它——需要质量结论时交给独立 review（范围 `source_analysis`）。

### 多集整稿断点接入（drama references/multi-episode-intake.md）

已有多集完整剧本/散稿要生成或补分集地图时，保留原文件、只加载该 reference：Agent 按文件实际结构决定边界与本轮批次；工具只做精确索引、单集切片、校验和续跑，不代写创作判断。产物 `episode-intake-index.json` 是可重建的机械索引，不是创作事实。

### 规则分级四层（drama 原版）

- **`structural_invariant`**：本地可证明的引用、ID、显式状态矛盾；可由校验器阻断。
- **`reviewed_invariant`**：升级是否真实、承诺是否兑现等语义义务；由 reviewer 引用证据判断。
- **`craft_default`**：通常有帮助的做法；创作者说明理由后可覆盖（题材卡即属此层）。
- **`taste_option`**：钩子、弧线、视角、结局气质等选择；不得单独阻断。**例外**：凡"方向确认问卷"第 3 问问过的项，答案已 `accepted`，按答案执行、不得被中途推翻（要改回问卷）。

不要用固定的情节点、转折时刻、篇幅比例或数量配方替代因果判断。

## 并入方法

**配角群像表（screenwriting 增量，2026-12-09 吸收）**

每个具名配角登记五栏：具体类别（"坏"要写明是哪一种，不用笼统标签）、对同一主题的态度、绑定物（把他与主角绑在一起、无法轻易脱身的物件或关系）、成长阶梯起点与终点、以及对手用他伤害主角的"刀"（对手借该配角施加的伤害手段）。具名配角若写不出起点与终点，视为背景角色，按背景角色登记，不得冒充弧线角色。只作人工清单，不新增必填字段、不进门禁。(来源: screenwriting-skills·sw-character-conflict, 2026-12-09 吸收)

### 题材分支配方（film-storyboard-generator 三类型路由）
按题材激活后续能力模块：恐怖（3 秒钩子、每 15 秒恐怖节点、听觉恐怖五维）、动作（四段式节奏、蓄力预警）、剧情悬疑（AI 导演体系）。这是"分镜阶段按类型激活不同模块"的机制，写到 `故事设定.md` 的题材分支里，供 `06-分镜骨架` 消费。

### 题材关键词库（director-storyboard）
用题材关键词库锁定视觉基调方向，参数化描述（不写死 Hex）。

### 大师模式借用署名（professional-storyboard）
借用的大师模式要署名并说明取其核心技法，且**不得在同一场叠两种大师模式**（除非该场本身转换类型或权力关系）。写进导演阐述。

**主题不变、态度变与从高潮反推（screenwriting 增量，2026-12-09 吸收）**

同一主题命题下，主角与对手各写一行「起点态度 → 终点态度」：两者对同一命题的态度相反、命题本身始终不变（变的是态度，不是主题词）。再按「思想 vs 反思想」交替登记：正反双方各持一条与该主题相关的目标，反方不得写成傻瓜，否则主角的胜利没有价值。主控思想是否成立从高潮反推——先定高潮给观众的价值结论与其主要原因，回头核对全剧是否证明它、有没有与之冲突的第二命题；不从开场顺写。本项只作人工核对，不进门禁。(来源: screenwriting-skills·sw-premise-theme, 2026-12-09 吸收)

## 伏笔账本（可选强化）

drama 原版开发弱于长线伏笔。需要时切 `--use N02 chinese-novelist`，其伏笔账本更完整；两套产物按实现隔离（`_工作流产物/N02-开发分集/drama-develop/` 与 `/chinese-novelist/`），互不覆盖。

**揭示账本三元组（screenwriting 增量，2026-12-09 吸收）**

伏笔账本每条除「埋设 / 揭示」外，加三列人工核对：「预感何时给」（兑现前给观众的可感知提示，不能只扣信息）、「延迟多久与靠什么挡住」（延宕期间由什么阻力或误解挡住兑现）、「兑现落在哪集哪场」（可核对的具体落点）。只拖不给预感、也不交付局部答案的，按空转登记并要求改写。此处为 02 侧登记，04 侧反转对账由下游处理，不在本节点机检。(来源: screenwriting-skills·sw-scene-craft, 2026-12-09 吸收)

**巧合三禁（screenwriting 增量，2026-12-09 吸收）**

巧合救场须改写成因果链（由人物行动或既定条件导致，不能凭空降临）；确需巧合时尽早引入并登记为既定条件，让观众有时间构建意义；中点之后不用巧合，结局转折禁用巧合。三项只作人工判据，不进门禁、不新增字段。(来源: screenwriting-skills·sw-story-structure, 2026-12-09 吸收)

## 边界

已有单集剧本时可直接进 `03-剧本创作`/`05-视觉资产`，不强制补开发文件。不为补齐流水线伪造上游。

## 合并来源索引

| 来源 | 并入内容 |
|---|---|
| drama develop | 五步执行、故事引擎、分集地图、节奏契约 |
| drama develop（补遗） | 叙事武器库：genre-cards 题材卡、premise-devices、serial-character-and-memory、mechanism-loop、reveal-reversal-payoff、adaptation-map 契约、多集整稿接入、规则分级四层 |
| film-storyboard-generator | 三类型路由与题材分支配方 |
| director-storyboard | 题材关键词库、参数化视觉基调 |
| professional-storyboard | 大师模式署名、不得叠两种 |
| chinese-novelist | 伏笔账本（外部候选，原件不动）；"8 问确认"改造为方向确认问卷 4 问（问完即连续创作） |
| screenwriting-skills·sw-story-structure（2026-12-09 吸收） | 中点假象性质/低谷「失去一切」登记，中点与低谷互为反面、只记性质与集号 |
| screenwriting-skills·sw-premise-theme / sw-story-structure / sw-character-conflict / sw-scene-craft（2026-12-09 吸收） | 主控思想证明命题、第三条轨道、配角群像表、中点支点动作与四件事、伏笔三元组及巧合三禁（人工清单，不机检） |
| seedance-2.5-scene-director / 第二轮审计 | 影片参考引用规范（references/film-style-visual-reference.md 末尾自有增补）、集间回顾执行路径；B#24、B#29（2026-12-09 吸收，人工清单不机检） |

## references 细节资产

### 已复制（本地）

| 文件 | 内容 |
|---|---|
| adaptation-craft.md | 改编压缩、合并与信息视觉化；含 adaptation-map.jsonl 产物契约 |
| director-brief-craft.md | 导演阐述工艺：拆分/分镜前的项目级指令写法 |
| episode-design.md | 分集与单集设计、节奏契约默认字段（first_hook_seconds 等） |
| film-style-visual-reference.md | 电影/导演视觉风格参考包 → 可执行的可见风格要素包 |
| genre-cards.md | 题材卡索引与召回规则（一次只读一张） |
| genre-cards/（15 张卡） | 复仇打脸、逆袭、系统流、重生穿越、古装权谋、悬疑规则、家庭关系、亲子隐秘、职场喜剧、身份错位、生活流、仙侠修真、豪门婚恋、破镜重圆、动作任务 |
| mechanism-loop.md | 机制循环与耗尽：一次运行的完整因果 |
| multi-episode-intake.md | 多集整稿接入与断点续跑 |
| premise-devices.md | 前提装置：给外来优势立边界与代价 |
| reveal-reversal-payoff.md | 揭示/反转/回报/钩子的条件方法 |
| serial-character-and-memory.md | 连续剧人物、切入窗口与跨集记忆 |
| stage-contract.md | 开发阶段契约：所有权与产物边界 |
| story-craft.md | 短剧故事开发方法（故事引擎与系列运动） |
| style-packs.md | 20 个视觉风格包库（五要素，锁入生产档案） |
| module-ai-director.md | film-storyboard-generator AI 导演体系模块（剧情悬疑分支） |
| module-action.md | film-storyboard-generator 动作类型模块（四段式节奏、蓄力预警） |
| module-horror.md | film-storyboard-generator 恐怖类型模块（3 秒钩子、听觉恐怖五维） |

### 未复制（见参考源）

- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-develop/references/creative-reference-intake.md
- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-develop/references/genre-and-hook-playbook.md
- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-develop/references/music-style-packs.md
- vendor/参考SKILLS/film-storyboard-generator/references/output-format.md
