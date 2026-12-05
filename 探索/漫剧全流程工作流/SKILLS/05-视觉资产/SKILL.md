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

### 05 层禁令（owner 层承接，2026-12-05 补）

**不用名词/人名匹配直接建资产**（00 路由表下沉，此前只在路由层声明）：剧本信号只驱动"查哪条规则"，不直接生成资产。occurrence-extraction 的名词抽取结果一律先分类登记、经创作者"提议→接受→写入"三步后才进视觉设定；禁止拿台词里的人名/物件名直接写进资产条目。

### 资产版本可追溯 + 行为基线（HELL_GRIND_ADAPTATION 增补，2026-12-05 补）

资产条目文字与图片成对且**版本可追溯**：`asset_id / exact_filename / approved_version / canonical_descriptor / state_variant / applicable_scenes` 七字段；换脸漂移先查资产版本与上传槽位，再查提示词。主要角色增记 **BEHAVIOR_BASELINE 行为基线**：惯常身体节奏 / 压力触发 / 掩饰方式（与 VOICE_BIBLE 并列），供 `08-表演动作` 的 L2 一致性取用。细则见 `references/HELL_GRIND_ADAPTATION.md`。

### AST-05 审查清单 + 年代锚点（2026-12-05 补）

AST-05 落地为三段序可勾选清单：结构核对 → 语义判断 → 创作者接受；机械检查项：每个结果指向可见场景 ID 并可回溯剧本，新变体写清基底/变化/原因/生效与结束位置（本体见 `references/asset-review-checklist.md`）。年代剧的服装/道具/环境按 `references/era-anchors.md` 锚定词表取型防年代漂移；设计总纲见 `references/asset-design-guide.md`。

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

### 出图工作流选择档位（2026-12-05 补，ComfyUI 卡映射）

`008-图片提示词.md` 的产物类型 → ComfyUI 工作流卡选择（相对路径以本文件为基准；权威目录 `../../../../2_工作流/02-漫剧/`，GUI 副本仅供打开不改）：

| 产物类型（008 章节） | 用这张卡（相对路径） | 说明 |
|---|---|---|
| IMG-CHAR 角色参考板（主链·**推荐**） | `../../../../2_工作流/02-漫剧/01-分镜图片/01-角色板-A1底板生成-ZImageTurbo.json` → `02-角色板-A2三参考换人-QwenEdit.json` | A 链串行：Turbo 只管排版（8步/cfg1.0），QwenEdit 锁脸（20步/cfg3-4/euler/shift3，负向≤10词）；身份不足时接 `../../../../2_工作流/02-漫剧/04-换脸与角色一致性/04_QwenEdit2509_三参考锁身份_静帧重生成.json` 兜底 |
| IMG-CHAR 角色参考板（备选） | `../../../../2_工作流/02-漫剧/01-分镜图片/03-三视图-B独立电影合成-QwenEdit.json` | B 链独立并行，自带电影感光影，从人物照片重新开始，**不消费 01/02 产物**；要电影感或无底板时用，两条链可分别出图人工择优 |
| 参考脸源图（喂 inswapper） | `../../../../2_工作流/02-漫剧/01-分镜图片/06-人像正面-832x1216-ZImageTurbo.json` + `07-人像侧脸-832x1216-ZImageTurbo.json` | 出 IMG-F 正/侧面像；换脸走 `../../../../2_工作流/02-漫剧/04-换脸与角色一致性/01_inswapper_参考脸换脸_图片版.json`（首帧锁脸）、`03_脸模批量复用_一角色全片锁脸.json`（全片） |
| IMG-LOC 场景板 | `../../../../2_工作流/02-漫剧/01-分镜图片/04-场景板-1344x768-ZImageTurbo.json` | 1344×768 横幅，与分镜底座同族（板帧同源） |
| IMG-PROP 道具板 | `../../../../2_工作流/02-漫剧/01-分镜图片/05-道具板-1024x1024-ZImageTurbo.json` | 道具特写 + 状态变体各出一张 |
| SHOT-*.png 起始帧（timeline startImage） | `../../../../2_工作流/02-漫剧/01-分镜图片/08-N5每镜挂板出帧-QwenEdit2511.json` | **起始帧唯一指定卡**：以角色板+场景板+道具板为参考逐镜挂板出帧（QwenEdit 2511）；出帧后再走 inswapper 图片版对首帧锁脸 |

**默认推荐链（零资产起步）**：01→02 出角色板 → 04/05 出场景道具板 → 08 挂板出起始帧 → inswapper 图片版首帧锁脸。参数三族不可互套（Turbo 排版族 / QwenEdit 编辑族 / H3 视频族），详见 `../../../../2_工作流/02-漫剧/01-分镜图片/N4出图链-使用说明.md`。项目专属工作流放 `5_漫剧/<项目名>/工作流/`，不改 02-工作流 通用卡。

**起点条件路由（自定义入口，2026-12-05 补）**：链路不是必须从 01 起步——出图前先盘点项目已有资产，**有什么就跳过对应环节**，从断点直接进入下一环：

| 项目已有资产 | 跳过 | 直接进入 |
|---|---|---|
| 参考三视图 / 角色板成品（如 `IMG-*-SHEET` 已出图、换脸参考板齐） | 01、02（整条 A 链） | `08 挂板出帧`——现成板直接作挂板参考；身份不足再走 inswapper `01_图片版` 首帧锁脸或 `04_QwenEdit2509_静帧重生成` |
| 人像正/侧照（人物照片） | 01、02、06、07 | 04_QwenEdit2509 三参考锁身份静帧重生成，或 03-B 链直接合成三视图；起始帧照走 08 |
| 场景板/道具板成品 | 04 / 05 | 只补缺的板卡，然后 08 |
| 上一集同场景资产 | 01→04/05 全部 | 只出新增变体（新状态/新视图），沿用既有板作 08 挂板参考 |
| 全新项目（零资产） | 无 | 按默认推荐链全跑 |

判断纪律：跳步的依据写进 `006-视觉设定.md` 该资产条目（`来源: 复用 <资产id> vN`），不重复出图也不悄悄换底；复用资产与新生成混排时，同一角色/场景**不许一条链走 01→02、一条链走 03-B**（两条链画风与排版族不同，混用必漂）。

### 出图前五查自检门 + 单镜试跑门（2026-12-05 补，身后撑伞返工复盘，详见 7_经验库/分镜图返工根因分析与出图前自检门_20261205.md；2026-12-05 第五查补入，详见 7_经验库/工作流优化经验库.md §57）

**每镜起始帧提示词写完，放批前逐条核对五查，任何一条不过先改提示词再出图：**

1. **剧情道具查**：角色该有什么 / 不能有什么，持有物状态逐字写进提示词（如「手里没有任何伞，她身边无伞，只有人群撑伞」）——只写"画什么"不写"不能出现什么"必返工。
2. **人物清单查**：在画是谁、画外是谁、禁止谁入画，用**正写**：「画面中只有 X 一人，Y 只在画外不入画」或明确过肩结构「前景 Y 后脑虚焦占左下」；不定义前景/画外人物 → 模型自由补人（第三人后脑入画）。
3. **服装逐字查**：纯文生图环节（Turbo 系）**禁止出现「同参考板 / 同角色板 / 参考 XX 图」引用字样**——模型读不到，服装道具必须全文逐字展开；引用式写法只允许出现在编辑类卡（Qwen-Edit 挂板）与 inswapper 锁脸环节。
4. **强先验查**：命中下表黑名单组合 → 直接换触发词写法，**不写禁令对抗**（负向词对强先验几乎无效，Qwen-Edit 局部编辑也压不住）。

**强先验黑名单（持续沉淀）：**

| 触发组合 | 后果 | 规避写法 |
|---|---|---|
| 女生背影 + 开衫 + 百褶裙/校服裙 | 必出海军领水手服 | 背影只写「针织圆领后领 + 翻出小衬衫领尖」，裙写「半身长裙」，避开「JK/制服/百褶」词 |
| 「禁止 XXX」负向堆叠对抗先验 | 无效 | 改正面强描述 + 换触发词；禁令只留构图类（看镜头、回头、咧嘴笑） |
| 前景人物未定义 | 模型自由补人 | 正写「画面中只有 X 一人」或明确过肩结构 |
| 雨/雪中人（无"躲雨"语义） | 必给人物画伞/雨具，禁令压不住 | 写「躲雨等雨停，所以没有打伞」——给模型一个不打伞的理由（2026-12-05 §57.1） |

5. **画面级动态效果查（第五查，2026-12-05 补）**：雨丝/雪/雾/烟花/闪烁/波光这类画面级动态效果，**不依赖视频模型 prompt 出动态**——先抽成功镜对照判断能力边界（fl2v 只保持首帧高对比大面积特征：深色背景雨丝能保持，浅色背景细雨丝被当噪声抹平）；能力不达标的效果，prompt 只写首帧静态特征（如「密集粗大的白色雨丝划满画面，在深色屋檐与昏暗天空背景上格外清晰醒目」），动态部分逐镜列入**剪辑端后处理清单**。同判例：generate 音轨做不了声音设计事件 → 剪辑端处理。

**单镜试跑门（批次放行纪律）**：批量出图前先出 **2 张代表镜**（1 张主体镜 + 1 张背影/多人镜——后者是先验高发区），人工过审后再放全批；返工成本从全批降到 2 张。

**路线纪律（重申）**：身份锁定走 inswapper（性别过滤），Qwen-Edit 只做编辑/光照，不做身份锁——多镜连续生产中会漂成棚拍拼版。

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
| tudou HELL_GRIND（2026-12-05 补） | 资产七字段版本可追溯、BEHAVIOR_BASELINE 行为基线 |
| drama assets（2026-12-05 补） | AST-05 三段序审查清单、asset-design-guide、era-anchors 年代锚点 |

## references 细节资产

### 已复制（本地）

| 文件 | 内容 |
|---|---|
| character-and-look.md | 人物/造型条目与画面代称契约（视觉设定侧） |
| continuity-and-locks.md | 跨场连戏与连戏锁指南（CON-01/02/03/05） |
| continuity-delta.md | 资产连续性与变化记录（跨集磨损/数量逐集记录） |
| continuity-lock.md | 跨镜一致性锁 |
| HELL_GRIND_ADAPTATION.md | 资产七字段版本可追溯 + BEHAVIOR_BASELINE 行为基线（正文"版本可追溯"节直接依赖，2026-12-05 补复制）。 |
| asset-review-checklist.md | AST-05 三段序可勾选审查清单（正文"AST-05 审查清单"节直接依赖，2026-12-05 补复制）。 |
| asset-design-guide.md | 资产设计总纲（正文"AST-05 审查清单 + 年代锚点"节直接依赖，2026-12-05 补复制）。 |
| era-anchors.md | 年代剧服装/道具/环境锚定词表（同上，2026-12-05 补复制）。 |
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
