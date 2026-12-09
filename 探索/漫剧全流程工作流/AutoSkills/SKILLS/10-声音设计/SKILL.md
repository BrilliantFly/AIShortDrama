---
name: sound-design
description: 为分镜每一镜设计四层声音——对白、环境声、拟音、音乐意图，并写出 J-cut/L-cut 闭环。用户提出"声音设计/配乐/环境声/拟音/J-cut/L-cut/声音empty"时使用；只往分镜的 - 声音： 字段写。
source_skill: 节点契约/07-声音设计.md
merged_from: film-storyboard-generator + tudou(VOICE_BIBLE/音色绑定) + universal + drama(voice-layer-craft)
cinema_element: 声音设计 / 配乐 / J-cut/L-cut
---

# S10 · 声音设计（逐层补 L4）

> 卢卡斯："声音占电影一半体验"；IndieWire 2026 声音设计师圆桌："观众能闭眼，关不上耳朵"。
> drama 原版声音散在 video-prompts 与 edit 两处，且只有三层（画内声/环境底/配乐）。本层收敛成 `- 声音：` 一个字段 + 一道门禁。

## 输入 / 输出

- 读：`剧本.md`（声音分层清单由 `03-剧本创作` 产出）、`分镜.md`（L0–L3 已完成）
- 可选回查：`剪辑单.md`（若已存在；N12 在 N11 剪辑之前执行，不能作为必读输入——旧版写"读剪辑单"是循环依赖，2026-12-04 修正）
- 写：`分镜.md` 每镜的 `- 声音：` 行（四层 + 闭环）
- 门禁：`check_sound_layers.py`（四层齐全 + 裸 N/A 报出 + J/L-cut 闭环，新项目 `--film-quality`）
- 注意：`check_n2_film_fields` 只查"写了没"，本门禁查"写得好不好"——两层都要过

## 四层声音

| 层 | 内容 | 判据 |
|---|---|---|
| 对白 | 逐字不改，位置可查 | N2⑤ + check_prompt_content |
| 环境声 | 场景底噪（竹风/湖水/市井） | 每场至少一条 |
| 拟音 | 动作触点的声音（酒液、指节、剑锋） | 有动作就有拟音 |
| 音乐意图 | 情绪引导与主题强化 | 关键情绪点必须写，无则显式 N/A + 理由 |

**冲突裁决（配乐归属）**：film-storyboard-generator 把"音乐情绪"放进音效设计列；drama `voice-layer-craft.md` 规定配乐**不进** `声音` 字段、写 `non_diegetic_music: N/A`。
**本工作流四层取前三层进 `声音` 字段，音乐意图按节点契约 07 显式写意图（含 N/A+理由），非叙事配乐仍走 `non_diegetic_music` 独立决策**——两者都不放弃，但分属不同字段，避免门禁误判。

### 与 drama 三层格式的对应（写法兼容）

drama 原版是三层结构：`画内声（人声质地；道具音=材质+接触面+单次/连续）; 环境底（距离|方位|延续）; 无对白/台词`。
四层与三层的映射：**对白 = 画内声的人声**；**拟音 = 画内声的道具音**（材质+接触面+单次/连续）；
**环境声 = 环境底**（距离|方位|延续）。两种格式门禁均兼容，但同一项目内只用一种：
- 新项目用四层显式写法（本契约第三节 L4 格式）；
- 兼容 drama 格式的老项目，`check_sound_layers` 按三层结构解析。
两条 drama 警示沿用：只含配乐词（M2-①）、有台词但无环境/画内声（M2-②）都是 WARN。

## 四层细化（★来自 film-storyboard-generator）

- 分层描述顺序：`环境底噪 + 主要音效 + 特效音 + 音乐情绪`。
- 恐怖专项听觉五维：持续低频压迫、贴耳人声、动静反差（突然的寂静比噪音更恐怖）、阈下低频（18–20Hz 次声波）、拟音细节。心理恐惧优先于视觉冲击。
- **声线圣经 VOICE_BIBLE + 音色绑定**（tudou）：每个角色的音色特征、语速、情绪基调登记成表，跨镜一致；音频参考绑定八字段一一锁定（audio_label / filename / target_character / vocal_role / audio_mode / retention_marker / copied_or_referenced_scope / excluded_content），默认一对一锁。文件名不进提示词正文。
- 声音节奏 pulse：把声音当节奏工具，不只当"配上去的层"。

**拟音四要素听觉清单（sfx-skill 增量，2026-12-09 吸收）**

每个拟音按四要素自检（来源: sfx-skill·sound-design.md:54-76）：**起音（attack）**——接触瞬间的瞬态（脆响/碎裂的那一下）；**主体（body）**——声音的持续部分，承载材质与音高性格；**低频重量（weight）**——撞击的物理分量（闷响/轰鸣）；**尾音（tail）**——余韵与房间感，远近距离由此读出。四要素漏掉任何一层是「层缺失」而不是音量问题——调增益救不回来，缺哪层补哪层。仅作人工听觉清单，不搬合成参数，不改 `check_sound_layers.py` 槽位。

**拟音事件序列分时段（sfx-skill 增量，2026-12-09 吸收）**

一声撞击实为多事件，不是单一时刻：预震→接触→碎裂/回声→余韵。各事件带相对时刻写进拟音层（如「触点 +0.3s 碎裂」「+0.8s 余韵渐息」），供剪辑层对触点帧；次事件力度须明显弱于主事件，不能喧宾夺主。该写法与既有「材质+接触面+单次/连续」格式兼容，是它的细化不是替换。仅人工写法指引，不新增字段、不改门禁。(来源: sfx-skill·sound-design.md:78-86)

**音乐专属时刻登记（2026-12-09 吸收，R3 第三轮）**

主题曲是稀缺资源，只在登记的心动/高光时刻出现（台偶 OST 只配心动时刻，稀缺性=条件反射）。登记行格式：`- 主题曲启用：<集号列表>（场景类型：心动/高光，人工定）`；未启用集使用替代乐档，启用集外的主题曲出现按违例处理（机检由 `check_theme_song_track.py` 承载）。每季启用集数人工定，不写死比例。副歌人声切入接升格由 kr-ost 风格档承载（见 `references/music-style-packs.md`，此处不重复）。(来源: 第三轮类型片审计 R3·台偶 OST, 2026-12-09 吸收)

**兵器专属音色词签名（2026-12-09 吸收，W3 第三轮·参照）**

每件性格化兵器登记一个**音色词签名**（如「青冥剑=清越长鸣」），写进相关镜的拟音层，跨集沿用同一词；与 05 兵器性格化条目互指，05 侧为主登记处。兵器=角色的延伸：兵器之声即人物之声，拟音按音色词起笔，不每镜另造拟声词。参照：袁和平兵器设计、《卧虎藏龙》青冥剑鸣。人工登记，不新增字段与门禁。

**科幻机器音景三类（2026-12-09 吸收，S3 第三轮·参照）**

科幻/科技题材在环境层加三类机器音：**伺服**（机械关节的周期性微响）、**通风**（空间底噪的低稳气流）、**低频预兆**（次可闻的低频压力，暗示巨大物/系统在逼近）。语义行：**机器声音平稳度=威胁等级**——平稳是安全态，平稳的突变（停转/变调/加重）是威胁前兆，先于画面给出。低频预兆计入既有三元组声音兑现对账（预感须在兑现场次真实出现，与「预感—延迟—兑现的声音兑现端回指」同机制联动）；05 声效锚点示例行由 05 侧落地（互指）。参照：HAL 平静语音、《沙丘》低频预兆。人工清单，不新增字段。

## J-cut / L-cut 闭环

- **J-cut**：下一镜声音提前入本镜尾部 → 制造预期。
- **L-cut**：本镜声音延入下一镜 → 制造余韵。
写**有来有回的闭环**，不是每镜孤立写。项目 §54 闭环示例：
```
S001 琴音 J-cut 入 → S002 琴音 L-cut 入 S003 → S003 静默 L-cut 入 S004 → S005 台词 L-cut 入空径
```
universal 的 panel 标注格式（SFX / Music 分列）作为逐镜标注参考。

**预感—延迟—兑现的声音兑现端回指（screenwriting 增量，2026-12-09 吸收）**

与 02 揭示账本 / 04 反转对账配套，本层只做兑现端回指，不新增产物。声音兑现人工核对：预感若靠声音给出（某句台词 / 某个拟音 / 某段音乐意图），查 L4 四层是否登记该事件、且在兑现场次真正出现；J-cut / L-cut 声桥只延续氛围，不把预感在兑现场次之前提前用掉。仅作人工核对，不改 `check_sound_layers.py` 槽位口径、不新增字段。(来源: screenwriting-skills·sw-scene-craft, 2026-12-09 吸收)

## 剧本信号路由承接（00 路由表的下沉落地，2026-12-05 补）

| 剧本信号（beat 清单） | 本层动作 |
|---|---|
| 动作型：静默 | 环境底噪层为**唯一可听层**：对白/音乐显式 N/A + 理由；与 `04` 留白判据同镜联动（留白点镜的 L4 必须是纯环境） |
| beat 情绪词 | 声景情绪基调对齐 04 输出的同一个情绪词，不另起命名（与 09 布光同源） |
| L2 动作触点 | 拟音层派生（层间契约，已有） |
| 题材信号：恐怖/悬疑 | 听觉五维取 `references/module-horror.md`（已有副本） |

## 声线复用锁与画外音防口型（2026-12-06 吸收自 tudou LONG_SCRIPT_UNITS/DIRECTORIAL_NATURAL_LANGUAGE，补 VOICE_BIBLE 之外的两条硬规则）

- **逐字复用锁**：未绑真实音频参考时，VOICE_BIBLE 基线锁定为**一条规范字符串**；该角色每个出声单元的首次发声事件中**逐字复用**（禁同义改写）。台词邻近方向只可控制当句表演，不得改变固定音域、共鸣、音色、咬字、节奏习惯或禁忌读法——跨段生成的音色漂移就断在这把锁上。
- **画外音防口型的构图责任**（写给 09/12 的跨层规则，本层为权威声明）：长 VO 期间**不让同一可见人物以正面居中、口部清晰的中近景/近景承载整段画外音**——优先背面、过肩、伞沿遮挡侧面、手/道具、视线目标、环境镜头。「先设计安全画面，再补嘴唇闭合文字约束，不能反过来」；只写嘴唇完全闭合是一层约束，不够。生成后出现可辨认口型即判重剪（15 层审片项）。
- **声音四分类**（发声来源，与四层声音正交）：画内对白（需口型+明确听者）/ OS 内心声（VO 处理）/ **画外延续（跨镜同现场发声，不得误标为 OS）**/ 后期节点（片名、时间字幕、聊天 UI 交后期，提示词只写干净底图+揭示时机+反应）。

## 输出格式（写回分镜 L4 字段）

```markdown
- 声音：对白「逐字」+ 环境声 <场景底噪> + 拟音 <动作触点> + 音乐意图 <情绪引导 或 显式 N/A + 理由>；
  <下一镜 J-cut 提前入 / 本镜 L-cut 延出>
```

## 边界

这里只写**设计意图**。实际执行交 `13-媒体生产` 与 `14-剪辑成片`；fl2v 段式不改变段边界，所以 J/L-cut 在 AI 生成阶段只能靠剪辑端兑现，不能指望提示词直接产出。

## 合并来源索引

| 来源 | 并入内容 |
|---|---|
| 节点契约 07 | 四层、J/L-cut 闭环、裸 N/A 报出 |
| film-storyboard-generator | 四层细化、恐怖听觉五维 |
| tudou | VOICE_BIBLE 声线圣经、音色绑定八字段、声音节奏 pulse |
| universal | panel SFX/Music 分列标注 |
| drama voice-layer-craft | 配乐不进声音字段的边界（保留，见冲突裁决）；三层分流表、五槽位写法、有台词镜改写示例（本轮落成 `references/voice-layer-craft.md`） |
| screenwriting-skills·sw-scene-craft（2026-12-09 吸收） | 预感—延迟—兑现的声音兑现端回指：台词/拟音/音乐意图在兑现场次真正出现、声桥不提前用掉预感；人工清单不机检，不改槽位口径 |
| sfx-skill（2026-12-09 吸收） | 拟音四要素听觉清单（起音/主体/低频重量/尾音）、拟音事件序列分时段（触点帧对齐）、声场过渡第四词（混响/声场跨场声桥）、材质用衰减快慢描述；全部人工清单不机检，不改 `check_sound_layers.py` 口径 |

## references 细节资产

源 skill：`tudou-shotlist-builder`（reference/ 下 25 个文件）+ `film-storyboard-generator`（4 个 references）+ `drama short-drama-storyboard`（voice-layer-craft，本轮补齐）。已复制 4 / 指针 27。

### 已复制（本地）

| 文件 | 一句话说明 |
|---|---|
| `references/MINIMAX_H3_LONG_SCRIPT_UNITS.md` | H3 长剧本单元：项目级 VOICE_BIBLE 声线圣经定义、逐单元锁定与基线字符串规则（正文"声线圣经"细则源） |
| `references/MINIMAX_H3_AUDIO_REFERENCE_BINDING.md` | 音频参考绑定八字段一一锁定（audio_label/filename/target_character/vocal_role/audio_mode/retention_marker/copied_or_referenced_scope/excluded_content），文件名不进提示词正文 |
| `references/module-horror.md` | 顶级恐怖短片导演思维模块：恐怖专项听觉五维细则源（低频压迫/贴耳人声/动静反差/阈下低频/拟音细节） |
| `references/voice-layer-craft.md` | drama 三层分流表（画内声/环境底/配乐→后期）、`声音` 字段五槽位、有台词镜坏例改写、storyboard_lint 两条 WARN（本轮补齐） |

### 未复制（见vendor/参考SKILLS/tudou-shotlist-builder/reference/）

| 文件 | 一句话说明 | 本流水线归属 |
|---|---|---|
| `CAMERA_EMOTION.md` | 镜头作为主角情绪替身的候选映射表 | 07-运镜设计 |
| `HELL_GRIND_ADAPTATION.md` | 角色/资产建档与跨场景表演的生产适配 | 05-视觉资产 |
| `MICRO_BEATS.md` | 微节拍表演目录：情绪分解为肌肉/呼吸/眼睛 | 已复制到 `08-表演动作/references/` |
| `MINIMAX_H3_ACTOR_DIALOGUE_CRAFT.md` | H3 演员与对白指导：把台词分析转成可演指令 | 08-表演动作 / 12-视频提示词 |
| `MINIMAX_H3_BASE_EN.md` | H3 英文提示词基线：时长/关键帧/镜头/对白/声音 | 12-视频提示词 |
| `MINIMAX_H3_CINEMATIC_RHYTHM.md` | H3 电影感节奏、情绪与画面存在感 | 12-视频提示词 |
| `MINIMAX_H3_CROSS_CLIP_EDIT_CONTINUITY.md` | 跨片段剪辑连续性（四边界策略等） | 已复制到 `11-转场连续性/references/` |
| `MINIMAX_H3_DIRECTORIAL_NATURAL_LANGUAGE.md` | H3 导演化自然语言提示词质量规则 | 12-视频提示词 |
| `MINIMAX_H3_DUAL_PROMPT_CONTRACT.md` | H3 中英双提示词契约 | 12-视频提示词 |
| `MINIMAX_H3_EMOTION_PERFORMANCE.md` | 情绪与声音表演：五问、可演模式、Voice/Body/Forbid | 已复制到 `08-表演动作/references/` |
| `MINIMAX_H3_FULL_REFERENCE_EN.md` | 全参考模式英文重写输出格式 | 12-视频提示词 |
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

### 未复制（见vendor/参考SKILLS/film-storyboard-generator/references/）

| 文件 | 一句话说明 | 本流水线归属 |
|---|---|---|
| `module-action.md` | 殿堂级动作电影格斗分镜体系 | 08-表演动作 |
| `module-ai-director.md` | AI 导演思维 8 大模块（逐镜参数与 AI 落地规范） | 12-视频提示词 |
| `output-format.md` | 输出格式模板（含声音字段落位） | 15-审片验收 |
| `output-format.md` | 输出格式规范（全局锚点/节奏总览/分镜表） | 06-分镜骨架（节奏总览已摘编） |
