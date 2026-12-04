---
name: performance-design
description: 为分镜每一镜设计可见的表演动作——动作预警 anticipation→动作→落点、动作预算、可见身体细节、关系转折处的条件化微表情。用户提出"表演怎么演/动作怎么拆/打斗设计/情绪表演/表情细节"时使用；只往分镜的 - 表演： 字段写，不改骨架/运镜/声音字段。
source_skill: 节点契约/05-表演动作.md
merged_from: ai-drama-director + tudou(MICRO_BEATS/MICRO_EXPRESSION/EMOTION_PERFORMANCE) + film-storyboard-generator(module-action) + 导演运镜
cinema_element: 表演 / 动作预警 / 动作预算 / 镜像神经元触发
---

# S08 · 表演与动作设计（逐层补 L2）

> 电影分析发现的最大缺口：drama 的表演散在分镜正文，全库 grep `anticipation/动作预警` **零命中**。
> 本层把"人怎么动"收敛成 `- 表演：` 一个字段、一道门禁。**只写 L2 字段，不碰其他层。**

## 输入 / 输出

- 读：`剧本.md`、`分镜.md`（L0/L1 已完成）
- 写：`分镜.md` 每镜的 `- 表演：` 行（写成 预警→动作→落点 + 可见细节 + 预算）
- 门禁：`check_action_budget.py`（预警链/预算算式/可见细节，新项目 `--film-quality`）+ `check_n2_film_fields.py`（字段存在）
- 若发现 L1 焦点/L0 景别不合理：只报告，路由回 owner

## 三个硬要素（来自节点契约 05）

### 1. 动作预警 anticipation → 动作 → 落点
迪士尼 12 法则第 2 条：动作前的反向预备，**telegraph 观众下一步**。业内比例 1:2（一拍预备对两拍动作）。
没有预警，跳跃看起来像 glitch。
```
[预警] 右腕悬停压住酒壶倾角（0.8s）
→ [动作] 指节微松，酒线将落（1.2s）
→ [落点] 竹叶擦肩，眼睫低垂（0.6s）
```

### 2. 动作预算
`节点数 × 单节点最低耗时 ≤ 镜时长`。走路 3 米≈3 秒，39 帧装不下 4 个节点。项目 §43 的 0.1 秒瞬移就是预算失效。

### 3. 可见身体细节（镜像神经元触发）
观众看动作时镜像神经元让自己"也在做"，这是入戏的生理机制。写**可看见的身体细节**（指节、眼睫、呼吸），不写抽象情绪词。组织方式：**先压住 → 再泄露 → 再变化**。

## 并入方法（★ = drama 完全没有的高权重项）

### ★动作预警的两个来源（不覆盖 drama 的双主语对招规则，作为其"起手"前置拍）
- **动作戏八节拍**（ai-drama-director）：蓄势（呼吸、肩膀下沉、握拳、脚步启动、武器特写）→ 接近 → 出招 → 闪避 → 命中 → 反应 → 压制 → 亮相（低机位定住，衣摆未停，眼神锁定）。同一动作段只选一种摄影体系，不混用。
- **动作四段式 + 蓄力**（film-storyboard-generator module-action）：试探舒缓 → 交锋紧凑 → 重击爆发 → 收尾留白；"肌肉紧绷：发力前的蓄力表现"；每镜标注在四段式中的位置。物理写实：转腰送肩、重心转移、受力反馈、疲劳累积。

### 摄影体系 A–F（ai-drama-director，"同一动作段只选一种摄影体系"的六体系清单）
同一动作段只选一种摄影体系，不混用。按题材与动作性质选：
- **A 刚性几何长镜**：核心特征——稳定跟拍、水平横移、清晰出招。适用——写实武打、需要观众看清完整招式结构的动作段。
- **B 贴身粗粝手持**：核心特征——短切、拳肘膝脚局部特写、失焦瞬间。适用——近身混战、失控情绪的暴力冲突。
- **C 冷静黑色电影**：核心特征——三角站位、雨夜霓虹、倒影玻璃、一击必中。适用——杀手/悬疑对峙、一招定胜负的克制暴力。
- **D 港片武侠**：核心特征——低机位、衣摆兵器擦前景、起手式、身段变化。适用——古装武侠、兵器对招与身段展示。
- **E 超级英雄**：核心特征——低机位、强轮廓光、蓄能、落地震动、尘土反馈。适用——超能力对决、大冲击力场面。
- **F 都市暗黑**：核心特征——单一光源、长焦纵深、负空间、命中即续。适用——都市犯罪/暗黑题材的压制性打斗。

### 可见表演细节（ai-drama-director）
近景/中近景/过肩至少加入 2 项：眼神落点变化、视线短暂躲开、眨眼变慢、呼吸停半拍、喉结轻动、下颌收紧、指节发白。
**禁止只写"愤怒/难过/紧张"**。除非剧本明确崩溃/怒吼，否则不主动夸张化表演。

### 群体对话调度（professional-storyboard）
3 人站三角形，跟踪其中变化的一对；4 人以上每 beat 选一个中心人物，其余作视觉合唱，用走位或运镜移动中心，不给每个人平均特写。

### ★微节拍与微表情（tudou，带 trigger/skip 条件并入）
tudou 要求"通用情绪必须分解为肌肉/呼吸/眼睛"，每个形容词有 3–5 种物理实现；`MICRO_PERFORMANCE_SCORE` 有 outward_mask / hidden_emotion / trigger / baseline / first_leak / suppression / after_state / polarity_lock 评分卡。
**冲突裁决**：drama 明确"不为普通往返逐句补微表情"、"微表情作为承重信息须改写"。故微表情评分卡**只在三条件同时满足时启用**：
1. 关系发生转折（不是普通对话往返）；
2. 景别近到可读（近景/特写/过肩）；
3. 剧本或前层产物提供了隐藏情绪的依据（不是凭空编）。
否则跳过，只写常规可见细节。这既吸收了 tudou 的高权重方法，又不与 drama 的克制原则冲突。

### 投影读数 vs 镜内弧线（★两侧边界，调研确认）

本层（L2）只写**投影读数**——把剧本已写的人物反应投影到本镜"起点/动作/终点"三个面：
- 表情投影：剧本写了的反应必须投影到起点、动作或终点，不得只留情绪形容词；剧本没写的不硬造。
- 承受者反应（SHT-27）：打击/否定/翻盘需要观众理解后果时，安排可读的承受者反应或后果载体。
  三步判据：找承受者 → 读得到吗 → 载体配没配景别（近景读眉眼嘴角，中景读身体姿态与手部，远景读站位与朝向）。
  **过度警示**：不为每个普通往返镜补吞咽/握拳——反应要承担后果，不是逐句刷存在感。
- 一组接触：一镜只让一组接触落在注意中心；判据是本镜结束时观众能否一句话说出"谁打中了谁"或"谁失去了什么"。

**镜内可演弧线**（agenda/receive/mask/visible_leak/choice/landing、H3 反应镜配方、动作速度短促动词）
归 `12-视频提示词` 的表演弧——"怎么演出来"是提示词层的方言问题，不在分镜层重复。
模型特定的反应配方不在本阶段（drama `shot-craft.md` L106-107 边界）。

### 情绪表演六模式（tudou，用于有台词的情绪关键拍）
写台词表演前先答五问：字面动作 / 隐藏需求 / 障碍 / 能量方向 / 转折。六种可演模式各带 Voice / Body / Forbid：
调侃式假怒 / 克制愤怒 / 爆发暴怒 / 强忍伤痛 / 受伤渴望 / 安静悲伤。
**禁止**只写 "sad voice / angrily / emotional" 这类空指令——必须定义可听见的机制。

### 悬疑/亮相（ai-drama-director）
悬疑戏：局部先于整体，人物反应先于真相（门缝/反射/前景遮挡/背后慢跟）。重要人物首次出场必须电影级亮相（靴子先入画、衣摆掠过前景、从阴影走入光线），禁止普通"走进房间"。

## 输出格式（写回分镜 L2 字段）

```markdown
- 表演：[预警] <身体预备>（Xs）→ [动作] <主动作>（Xs）→ [落点] <终点细节>（Xs）；
  预算 3×0.6=1.8s ≤ 镜长；可见细节：<指节/眼睫/呼吸>；情绪：先压住→再泄露→再变化
```

## 与 L1 运镜的分工

L1 管相机怎么动，L2 管人怎么动。两者在 `12-视频提示词` 汇入，分工不清会出现"相机推近+人物冲出"的指令冲突（§41 一镜一动作）。

## 合并来源索引

| 来源 | 并入内容 |
|---|---|
| 节点契约 05 | anticipation/预算/可见细节三硬要素 |
| ai-drama-director | 动作八节拍、表情 2 项、对话戏、悬疑亮相、演员调度 |
| tudou MICRO_BEATS / MICRO_EXPRESSION / EMOTION_PERFORMANCE | 微节拍、微表情评分卡（带 trigger/skip）、情绪五问六模式 |
| film-storyboard-generator module-action | 动作四段式、蓄力预警、物理写实 |
| professional-storyboard | 群体三角/中心人物调度 |
| 导演运镜 | "悲伤/失去用固定机位不运镜"等情绪处方（与 L1 协同） |
| ai-drama-director（补全） | 动作戏摄影体系 A–F 六体系清单（刚性几何长镜/贴身粗粝手持/黑色电影/港片武侠/超级英雄/都市暗黑） |

## references 细节资产

源 skill：`ai-drama-director`（**无 references 目录**，八节拍/摄影体系 A–F/悬疑亮相等细则在其 SKILL.md 正文，已摘编进本文件；原文见 `参考SKILLS/ai-drama-director/SKILL.md`）+ `tudou-shotlist-builder`（reference/ 下 25 个文件）。已复制 3 / 指针 22。

### 已复制（本地）

| 文件 | 一句话说明 |
|---|---|
| `references/MICRO_BEATS.md` | 微节拍表演目录：通用情绪必须分解为肌肉/呼吸/眼睛的具体物理实现 |
| `references/MINIMAX_H3_EMOTION_PERFORMANCE.md` | 情绪与声音表演：五问、可演模式、Voice/Body/Forbid 与压力态改写（不替换 VOICE_BIBLE 基线） |
| `references/MINIMAX_H3_MICRO_EXPRESSION.md` | 微表情与克制表演：MICRO_PERFORMANCE_SCORE 评分卡（outward_mask/hidden_emotion/trigger/baseline/first_leak/suppression/after_state/polarity_lock） |

### 未复制（见参考SKILLS/tudou-shotlist-builder/reference/）

| 文件 | 一句话说明 | 本流水线归属 |
|---|---|---|
| `CAMERA_EMOTION.md` | 镜头作为主角情绪替身的候选映射表 | 07-运镜设计 |
| `HELL_GRIND_ADAPTATION.md` | 角色/资产建档与跨场景表演的生产适配 | 05-视觉资产 |
| `MINIMAX_H3_ACTOR_DIALOGUE_CRAFT.md` | H3 演员与对白指导：把台词分析转成可演指令 | 12-视频提示词 |
| `MINIMAX_H3_AUDIO_REFERENCE_BINDING.md` | 音频参考绑定八字段与上传映射 | 已复制到 `10-声音设计/references/` |
| `MINIMAX_H3_BASE_EN.md` | H3 英文提示词基线：时长/关键帧/镜头/对白/声音 | 12-视频提示词 |
| `MINIMAX_H3_CINEMATIC_RHYTHM.md` | H3 电影感节奏、情绪与画面存在感 | 12-视频提示词 |
| `MINIMAX_H3_CROSS_CLIP_EDIT_CONTINUITY.md` | 跨片段剪辑连续性（四边界策略等） | 已复制到 `11-转场连续性/references/` |
| `MINIMAX_H3_DIRECTORIAL_NATURAL_LANGUAGE.md` | H3 导演化自然语言提示词质量规则 | 12-视频提示词 |
| `MINIMAX_H3_DUAL_PROMPT_CONTRACT.md` | H3 中英双提示词契约 | 12-视频提示词 |
| `MINIMAX_H3_FULL_REFERENCE_EN.md` | 全参考模式英文重写输出格式 | 12-视频提示词 |
| `MINIMAX_H3_LONG_SCRIPT_UNITS.md` | H3 长剧本单元与项目级 VOICE_BIBLE | 已复制到 `10-声音设计/references/` |
| `MINIMAX_H3_PLATFORM_LIMITS.md` | H3 平台输入限制（实测核对） | 13-媒体生产 |
| `MINIMAX_H3_ROUTING.md` | H3 路由与交付结构（平台门后启用） | 12-视频提示词 |
| `MINIMAX_H3_SCENE_GROUNDING_AND_RUNTIME.md` | 场景真值、文档权威与运行时契约 | 12-视频提示词 |
| `MINIMAX_H3_SOURCE_COVERAGE.md` | 源覆盖与有状态道具保真 | 06-分镜骨架 |
| `MINIMAX_H3_TIMING_ENGINEERING.md` | H3 时序工程：拆分与时长预算校核 | 04-节奏审计 / 06-分镜骨架 |
| `PLAN_TYPES.md` | 镜头表 Plan 列分类法（英文标签+过滤码） | 06-分镜骨架 |
| `PROMPT_DENSITY.md` | 提示词密度：一套导演方案打包成平台切段 | 12-视频提示词 |
| `PROMPT_PATTERNS.md` | 中文提示词固定结构顺序 | 12-视频提示词 |
| `SPATIAL_BLOCKING.md` | 空间调度俯视图（2 人以上先出 SVG 获批） | 06-分镜骨架（正文 §2 已摘编） |
| `STORYBOARD_NINE_GRID.md` | 九宫格可视化分镜：事件推进素描 | 06-分镜骨架（正文 §8 已摘编） |
| `STYLE_BLOCK.md` | 默认风格段落（逐字追加到每条提示词） | 12-视频提示词 |
