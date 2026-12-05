---
name: transition-continuity
description: 为分镜每一镜设计转场手法并做全片连续性验收——C-to-C/S-to-S 自检、7 种合法剪接动机、四边界策略、删镜测试、180°/30°/视线/动作匹配。用户提出"转场怎么接/会不会跳/轴线/视线匹配/连续性检查"时使用；写 - 转场： 字段与全场诊断段。
source_skill: director-storyboard/references + tudou(CROSS_CLIP) + 导演运镜/06
merged_from: director-storyboard + tudou-shotlist-builder + 导演运镜与机位构图 + universal + ai-drama-director
cinema_element: 转场 / 剪辑连续性 / 轴线 / 情绪能量
---

# S11 · 转场与连续性（逐层补 L5）

> 这是"逐层补"的最后一层：写 `- 转场：` 字段与文末全场诊断段。
> 动作/声音/光都已补齐后，才判断"镜与镜怎么接、会不会跳、轴线对不对"。

## 输入 / 输出

- 读：`分镜.md`（L0–L4 全部完成）
- 写：每镜 `- 转场：` 行 + 文末 `## 全场情绪曲线诊断`
- 门禁：`check_n2_film_fields.py`（转场字段存在）；C-to-C 自检靠本 skill 的硬规则执行
- 发现其他层字段问题：只报告不修改，路由回 owner

## 转场手法（写进 - 转场： 的取值）

硬切 / 叠化 / J-cut / L-cut / 动作匹配 / 视线匹配 / 声音桥接。**7 种合法剪接动机**（director-storyboard）：
动作匹配剪接 / 视线揭示 / 反应镜头 / 信息或物体揭示 / 节奏冲击 / 空间重建 / 声音桥接（J-cut 或 L-cut）。
写**交出→接住**成对说明，与 `14-剪辑成片` 的转场行一一对应。

**beat 类型 → 剪接动机承接（字段宪法下沉，2026-12-05 补）**：`beat类型` 是本层判剪接动机的共同信号（字段契约 §四），此前未在本层声明——现在补上：对峙/揭示优先 动作匹配/视线揭示；转折优先 节奏冲击；崩塌/和解优先 叠化/声音桥接；beat 边界即 L4 的 J/L-cut 切点。消命中的 beat 按七种动机逐一对号，不强行套表。

### 遮挡切细则（导演运镜 04/06 补，2026-12-05）

遮挡切是合法手法，但有归属与用量纪律：**写物理过程不写"无缝"**（谁/什么从镜头前经过、经过几帧）；**完全覆盖的那一下放剪辑端做**，不在提示词里写"画面被完全遮住"（模型会画黑屏而非精确遮挡）；**30–40 秒当重音用，一场戏最多 1–3 次**。转场五类"谁来做"归属：硬切/叠化=剪辑端；动作/视线/声音桥接=提示词端声明；遮挡切=首尾帧+剪辑端各半。细则见 `references/06-连续性与分镜.md`。

## 四边界策略（tudou CROSS_CLIP）

先建 SCENE_SHOT_LADDER，把每一对相邻片段当成一个需共同设计、共同验收的剪辑边界。四种合法策略：
- `exact_match_continuation`（精确匹配续接）
- `contrast_cut`（对比切）
- `neutral_bridge`（中性桥接）
- `scene_transition`（场景转换）

**跳切硬判定**：同轴同主体的画面占比变化约 10%–35%，却没有明确的动作匹配、时间跳跃或用户批准的跳切意图 → 判为跳切风险，必须处理。

## C-to-C 自检（director-storyboard，硬打回）

| 项 | 判据 | 不合格 |
|---|---|---|
| 30° 规则 | 同主体连续两镜，角度差 <30° 且景别差 <2 级 | 打回重做 |
| 删镜测试 | 一个镜头删掉不丢动作/情绪/信息/连续性 | 打回重做 |
| 视线匹配 | A 看向的目标在下一镜从其视角近似呈现 | 打回 |
| 动作匹配 | 动作在中段切，连续无缝 | 打回 |
| 构图相似度（director-storyboard 七项之 4） | 角色位置/比例/背景高度相似 | 改变构图（位置/比例/背景至少一个明显不同）；已声明「有意跳切」除外 |
| 状态连续性（director-storyboard 七项之 6） | 伤口/衣服/道具/光线不一致 | 标注状态约束，统一前后镜描述 |

**S-to-S 场景间六项（M3，逐条过）**：
| 检查项 | 判据 |
|---|---|
| 轴线延续 | 跨场景不能突然反转方向 |
| 视线方向 | 不能无故反向 |
| 运动状态 | 不能突然静止或突然运动（除非有动机） |
| 道具/伤口/衣服 | 跨场景必须一致 |
| 光线/时间 | 时间变化需明确标注 |
| 情绪能量 | 不能毫无过渡就反转（除非是"情绪冲击"设计） |

任一项不过即 finding，cite 相邻两场的具体位置。光线/时间项与 L3 全场色板、L4 环境声时段共查；
道具/伤口/衣服项与 05 视觉资产登记共查。

## 连续性硬规则（导演运镜 / ai-drama-director）

- **写朝向不写"180 度"**：提示词里写 `A 面向画面右侧` / `B 面向画面左侧`，比写轴线词更可控。
- 30° 法则、视线匹配、动作匹配在中段切、屏幕方向（反向＝观众以为他折返）。
- **人物位置图**：输出前内部建立谁左谁右、谁前后景，每镜继承。禁止无理由左右跳、前后景跳。
- **面对面对话三种安全机位**：① 从 A 肩后拍 B ② 从 B 肩后拍 A ③ 侧向双人构图 A 左 B 右、中间有桌角/门框等空间锚。不得把对话对象写成说话者后景（会生成背对背讲话）。
- **跨段四把锁**：人物描述逐字重复（换说法＝换人）、空间锚点重复、光位一致、色板固定。续接取帧用**上段早期帧**做首帧，不用最后一帧（最后几帧已开始漂）。
- 母题行首次出现与承接成对、转场交出/接住成对（来自 drama 主 skill 第 9/10 步）。

## 全场情绪曲线诊断（写进文末）

情绪转换三走法（导演运镜），必须发生在**同一场戏内**观众才感觉得到：
- **收紧**：景别逐镜变近 + 机位逐镜降低 + 运动逐镜变慢。
- **松开**：景别逐镜变远 + 机位升高 + 加负空间。
- **破水平**：前段全平视，转折那一镜突然斜角/手持（全片越稳，破的那下越狠——所以别全片斜角）。

**权重裁决**：drama `contract-and-ownership.md` 说"情绪曲线不是通用结构门槛"。故本诊断段**按题材/项目可选启用**（在 `00-项目路由` 的节奏档案里声明），不作全项目硬门槛；一旦声明启用，`04-节奏审计` 与本层都要写。

## 输出格式

```markdown
- 转场：<手法>（<交出→接住 说明>）

## 全场情绪曲线诊断
- 曲线走法：收紧 | 松开 | 破水平 —— <依据镜号>
```

## 合并来源索引

| 来源 | 并入内容 |
|---|---|
| director-storyboard | 7 种剪接动机、C-to-C 七项、S-to-S 六项、删镜测试、30° 打回 |
| tudou CROSS_CLIP | 四边界策略、SCENE_SHOT_LADDER、跳切硬判定、四把锁、早期帧取首帧 |
| 导演运镜 06 | 写朝向不写 180°、30°/视线/动作匹配、情绪转换三走法 |
| ai-drama-director | 人物位置图、面对面对话三种安全机位 |
| universal | 轴线/动作匹配/视线匹配/银幕方向可测定义 |
| director-storyboard Step 3（补全） | C-to-C 七项中缺漏的「构图相似度」「状态连续性」两项 |

## references 细节资产

源 skill：`director-storyboard`（6 个 references；**C-to-C/S-to-S 七项细则本体在其 SKILL.md 正文，无独立 references 文件**，已全文摘编进本文件）+ `tudou-shotlist-builder`（reference/ 下 25 个文件）。已复制 2 / 指针 29。

### 已复制（本地）

| 文件 | 一句话说明 |
|---|---|
| `references/ai_cinematography.md` | Seedance/Runway 多镜头一致性控制专章：跨镜一致的平台级解法（30°/构图相似度的 AI 落地补充） |
| `references/MINIMAX_H3_CROSS_CLIP_EDIT_CONTINUITY.md` | H3 跨片段剪辑连续性：SCENE_SHOT_LADDER、四边界策略、跳切硬判定、四把锁、早期帧取首帧（正文"四边界策略"细则源） |
| `references/06-连续性与分镜.md` | 导演运镜连续性细则：遮挡切操作细则（写物理过程/完全覆盖放剪辑端/30–40 秒重音用量）、转场五类谁来做归属（正文"遮挡切细则"节直接依赖，2026-12-05 补复制） |

### 未复制（见参考SKILLS/director-storyboard/references/）

| 文件 | 一句话说明 | 本流水线归属 |
|---|---|---|
| `cinematography.md` | 摄影与镜头设计知识库（五个C/镜头设计/场面调度） | 09-光影构图可回查 |
| `composition.md` | 画面构图知识 | 已复制到 `09-光影构图/references/` |
| `color_emotion.md` | 色彩心理学与电影调色 | 已复制到 `09-光影构图/references/` |
| `emotion_shot_mapping.md` | 10 情绪×完整镜头方案速查表 | 已复制到 `09-光影构图/references/` |
| `lighting.md` | 电影布光技法 | 已复制到 `09-光影构图/references/` |

### 未复制（见参考SKILLS/tudou-shotlist-builder/reference/）

| 文件 | 一句话说明 | 本流水线归属 |
|---|---|---|
| `CAMERA_EMOTION.md` | 镜头作为主角情绪替身的候选映射表 | 07-运镜设计 |
| `HELL_GRIND_ADAPTATION.md` | 角色/资产建档与跨场景表演的生产适配 | 05-视觉资产 |
| `MICRO_BEATS.md` | 微节拍表演目录：情绪分解为肌肉/呼吸/眼睛 | 已复制到 `08-表演动作/references/` |
| `MINIMAX_H3_ACTOR_DIALOGUE_CRAFT.md` | H3 演员与对白指导：把台词分析转成可演指令 | 12-视频提示词 |
| `MINIMAX_H3_AUDIO_REFERENCE_BINDING.md` | 音频参考绑定八字段与上传映射 | 已复制到 `10-声音设计/references/` |
| `MINIMAX_H3_BASE_EN.md` | H3 英文提示词基线：时长/关键帧/镜头/对白/声音 | 12-视频提示词 |
| `MINIMAX_H3_CINEMATIC_RHYTHM.md` | H3 电影感节奏、情绪与画面存在感 | 12-视频提示词 |
| `MINIMAX_H3_DIRECTORIAL_NATURAL_LANGUAGE.md` | H3 导演化自然语言提示词质量规则 | 12-视频提示词 |
| `MINIMAX_H3_DUAL_PROMPT_CONTRACT.md` | H3 中英双提示词契约 | 12-视频提示词 |
| `MINIMAX_H3_EMOTION_PERFORMANCE.md` | 情绪与声音表演：五问、可演模式、Voice/Body/Forbid | 已复制到 `08-表演动作/references/` |
| `MINIMAX_H3_FULL_REFERENCE_EN.md` | 全参考模式英文重写输出格式 | 12-视频提示词 |
| `MINIMAX_H3_LONG_SCRIPT_UNITS.md` | H3 长剧本单元与项目级 VOICE_BIBLE | 已复制到 `10-声音设计/references/` |
| `MINIMAX_H3_MICRO_EXPRESSION.md` | 微表情与克制表演评分卡 | 已复制到 `08-表演动作/references/` |
| `MINIMAX_H3_PLATFORM_LIMITS.md` | H3 平台输入限制（实测核对） | 13-媒体生产 |
| `MINIMAX_H3_ROUTING.md` | H3 路由与交付结构（平台门后启用） | 12-视频提示词 |
| `MINIMAX_H3_SCENE_GROUNDING_AND_RUNTIME.md` | 场景真值、文档权威与运行时契约 | 12-视频提示词 |
| `MINIMAX_H3_SOURCE_COVERAGE.md` | 源覆盖与有状态道具保真 | 06-分镜骨架 |
| `MINIMAX_H3_TIMING_ENGINEERING.md` | H3 时序工程：拆分与时长预算校核 | 04-节奏审计 / 06-分镜骨架 |
| `PLAN_TYPES.md` | 镜头表 Plan 列分类法 | 06-分镜骨架 |
| `PROMPT_DENSITY.md` | 提示词密度：一套导演方案打包成平台切段 | 12-视频提示词 |
| `PROMPT_PATTERNS.md` | 中文提示词固定结构顺序 | 12-视频提示词 |
| `SPATIAL_BLOCKING.md` | 空间调度俯视图（2 人以上先出 SVG 获批） | 06-分镜骨架（正文已摘编） |
| `STORYBOARD_NINE_GRID.md` | 九宫格可视化分镜：事件推进素描 | 06-分镜骨架（正文已摘编） |
| `STYLE_BLOCK.md` | 默认风格段落（逐字追加到每条提示词） | 12-视频提示词 |
