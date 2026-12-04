---
name: assets
description: 从剧本拆出人物/造型、地点/视图、道具/状态与跨场连续性，写成视觉设定——身份锚、场景锚、光效锚点、声效锚点。用户提出"拆角色/场景/道具/做资产设定/更新造型道具状态"时使用；不写图片提示词、不生成媒体。
source_skill: 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-assets
merged_from: drama assets + film-storyboard-generator(三类锚点) + tudou(四视图角色页/音色绑定) + universal(风格后缀)
cinema_element: 美术服化道 / 身份资产 / 场景锚
---

# S05 · 视觉资产与场景锚

> 从 drama `short-drama-assets` 拆出。建身份/场景母版，为"一致性锁死"打底。
> 图片提示词由 drama `short-drama-image-prompts` 产（同一阶段的两支，可并行），本目录合并二者。

## 输入 / 输出

- 读：`剧本.md`
- 写：`视觉设定.md`、`图片提示词.md`
- 门禁：`check_castset_slot.py`（身份资产）

## 核心（drama 原版）

### 四分类边界（谁拥有什么，合并时的关键纪律）

| 分类 | 内容 | owner |
|---|---|---|
| 身份 | 换了就不是同一个（脸、发型、标志服装） | 本层 |
| 变体 | 身份不变但服装/伤势/时段/天气/开合/持有状态改变 | 本层 |
| 镜头瞬态 | 姿势、视线、左右手、站位、相机角度 | **`06-分镜骨架` 拥有**，本层不写 |
| 故事语义 | 由写作开发拥有 | 只引用可见后果 |

### 连续性锁契约
给"跨镜出现且观众看得出不一致"的可见事实写一条连续性锁：锁面用**提示词语言的最小名词短语**，会变的部分留给状态。锁写在所属条目下（服装锁写在造型条目），分镜写完后按"视觉依据"自动生效；被点名的条目，锁面原样进图片提示词正文。

### 母题物件（★唯一登记处）
剧本或分镜点名、反复出现但本身无功能的物件（旧戒指、翻毛页角）。**识别特征（可数、可编号、有磨损）只在本层登记**；`06-分镜骨架` 的母题行、`15-审片验收` 的母题成对检查都只引用本层登记，不新增道具、不自造特征。

### 声音身份 voice_direction（★跨集权威）
每人物条目的 `voice_direction` 是**跨集声音身份的唯一权威**；`14-剪辑成片` 的 `- 音色：` 行只登记当集素材路径。集内一致性看剪辑单，跨集一致性看这里。

### 画面代称契约
提示词语言非中文时每人物写 `画面代称：<正文拼写>`；正文从不点名写 `画面代称：无`；名字与常用词同形（道具「手机」撞「手机店」）也写 `无`；同一名字全集只用一个拼写。

- 跨场连续性：母题物件识别特征逐字一致、跨集磨损与数量逐集记录。
- 图片提示词：角色设定图、三视图、场景板、道具图、风格帧、状态变体、局部编辑提示词；正文六段配方：主体身份锚 → 当前变体 → 构图/视角 → 光色/材质 → 背景边界 → 禁止项。

## 并入方法

### 三类锚点表（film-storyboard-generator output-format）
在 `视觉设定.md` 顶部建全片锚点表：
- **主体锚点**：核心角色外貌/服装/道具的固定描述（AI 一致性用）。
- **光效锚点**：全片主色调/布光风格/色温范围 → 供 `09-光影构图` 的 Step 0 全场色板引用。
- **声效锚点**：全片环境底噪基调/音乐风格/特效音规范 → 供 `10-声音设计` 引用。

### 四视图角色页（tudou，比 drama 更细）
每个具名角色一张四视图角色页：**非 2×2 方框**——左四分之一为颈部裁剪的正面面部特写；右四分之三为三个全身视图（无头正面身体、完整头部侧面、完整头部背面）。纯白背景、无框线、同一地平线。drama 有 `character-turnaround-sheet-prompts`，本条补精确构图。

### 音色绑定（tudou AUDIO_REFERENCE_MAP）
声线圣经 VOICE_BIBLE：每角色音色特征、语速、情绪基调登记成表。音频参考绑定八字段一一锁定（audio_label / filename / target_character / vocal_role / audio_mode / retention_marker / copied_or_referenced_scope / excluded_content），默认一对一锁；文件名不进提示词正文。drama 已有 `voice-reference-binding`，本条补"彻底拒绝才跳过"的意向三态。

### 风格后缀一致性（universal）
所有资产图/风格帧用同一个风格后缀（lens、color grade、lighting），多出图再择优，保持画风一致。

### 图片提示词分支配方库（drama image-prompts 补遗，来源 short-drama-image-prompts/SKILL.md 按需知识）

按用途选分支，一次只读一份对应配方；先确认用途（身份板 / 造型与状态变体 / 地点板 / 道具板 / 组合 production sheet / 比较风格帧）再写：

- **角色参考板**（character-reference-board）：人物主资产默认板式——主视图特写 + 三视图 + 表情板，影棚模特卡。
- **人物形象原型库**（character-archetype-gallery）：人物原型按**五维标签**（年龄 / 职业阶层 / 性格 / 正反派阵营 / 性别）选型；正反派与年龄变体有专门改编规则。
- **空镜配方**（empty-shot-recipe）：无说话人物的空镜 / 氛围过场镜——建立镜、情绪垫镜、转场。
- **地点板**（location-plate）：地点的地理、视角和光线。
- **道具板**（prop-plate）：功能道具、尺度、材质与文字。
- **Lookdev 风格帧**（lookdev-frame）：比较视觉方向的代表帧，是生产观察里最优先的试跑对象。
- **Production Sheet**（production-sheet-recipes）：多对象组合板。
- **定点修改 preserve set**（edit-and-revision）：局部修改时明确"改什么 / 保持什么"的保持集，不重写整条提示词。
- 分镜需要生产尾帧时，可把已接受的「收尾关键帧提示词」落实为独立 `IMG-...` 状态图条目：说明来源 SHOT 与终点，沿用视觉事实和参考范围，不重新设计动作。

## 边界

不写图片提示词以外的媒体提示词，不生成图片。改写造型/道具状态后路由 `06-分镜骨架`、`10-声音设计` 核引用一致。

## 合并来源索引

| 来源 | 并入内容 |
|---|---|
| drama assets + image-prompts | 人物/造型/地点/道具、母题物件、图片提示词、三视图 |
| drama image-prompts（补遗） | 分支配方库：角色参考板、人物形象原型库（五维标签）、空镜配方、地点板、道具板、Lookdev 风格帧、Production Sheet、定点修改 preserve set |
| film-storyboard-generator | 主体/光效/声效三类锚点表 |
| tudou | 四视图角色页、VOICE_BIBLE、音色绑定八字段 |
| universal | 风格后缀一致性 |

## references 细节资产

### 已复制（本地）

| 文件 | 内容 |
|---|---|
| character-and-look.md | 人物/造型条目与画面代称契约（视觉设定侧） |
| continuity-and-locks.md | 跨场连戏与连戏锁指南（CON-01/02/03/05） |
| continuity-delta.md | 资产连续性与变化记录（跨集磨损/数量逐集记录） |
| continuity-lock.md | 跨镜一致性锁 |
| identity-vs-variant.md | 身份/变体/镜头瞬态/故事语义四分类边界 |
| location-and-view.md | 地点与视图 |
| occurrence-extraction.md | 从剧本拆出资产出现清单 |
| prop-and-state.md | 道具与状态、母题物件识别特征登记 |
| stage-contract.md | 视觉设定阶段契约：所有权与产物边界 |
| voice-direction.md | 声音身份 voice_direction（跨集声音身份唯一权威） |
| output-format.md | film-storyboard-generator 三类锚点表（主体/光效/声效） |
| image-prompts/asset-export-blocks.md | IMG 导出块：收尾关键帧提示词落实为 IMG 状态图条目 |
| image-prompts/character-and-look.md | 人物设定图与 Look Variant（IMG-03 身份测试） |
| image-prompts/character-archetype-gallery.md | 人物形象原型库（五维标签选型） |
| image-prompts/character-reference-board.md | 角色参考板：主视图特写+三视图+表情板 |
| image-prompts/common-recipe.md | 六段通用配方（主体身份锚→当前变体→构图/视角→光色/材质→背景边界→禁止项） |
| image-prompts/edit-and-revision.md | 定点修改 preserve set（改什么/保持什么） |
| image-prompts/empty-shot-recipe.md | 空镜配方（建立镜/情绪垫镜/转场） |
| image-prompts/location-plate.md | 地点板：地理、视角和光线 |
| image-prompts/look-and-state-variant.md | 造型与状态变体分支配方 |
| image-prompts/lookdev-frame.md | Lookdev 比较风格帧 |
| image-prompts/production-sheet-recipes.md | Production Sheet 多对象组合板 |
| image-prompts/prop-plate.md | 道具板：功能道具、尺度、材质与文字 |
| image-prompts/stage-contract.md | 图片提示词阶段契约（IMG-... 项所有权） |

### 未复制（见参考源）

- 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-assets/references/asset-design-guide.md
- 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-assets/references/asset-review-checklist.md
- 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-assets/references/era-anchors.md
- 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-assets/references/_备份/（备份目录，含 README.md 与文件备份）
- 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-image-prompts/references/review-and-fixtures.md
- 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-image-prompts/references/sheet-prompt-guide.md
- 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-image-prompts/references/variants-and-edits.md
- 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-image-prompts/references/_备份/（备份目录，含 README.md 与文件备份）
- 参考SKILLS/film-storyboard-generator/references/module-action.md
- 参考SKILLS/film-storyboard-generator/references/module-ai-director.md
- 参考SKILLS/film-storyboard-generator/references/module-horror.md
