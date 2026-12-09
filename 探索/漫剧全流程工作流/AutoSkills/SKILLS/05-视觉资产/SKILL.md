---
name: assets
description: 从剧本拆出人物/造型、地点/视图、道具/状态与跨场连续性，写成视觉设定——身份锚、场景锚、光效锚点、声效锚点。用户提出"拆角色/场景/道具/做资产设定/更新造型道具状态"时使用；不写图片提示词、不生成媒体。
source_skill: vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-assets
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

**造型弧线映射行（2026-12-09 吸收，B#15 人物维度真缺口）**

造型变体不按集数平铺：按 `02-开发分集` 登记的人物弧线三节点映射——起点造型 / 转折位造型 / 终点造型各一行，并回指 02 弧线登记。非转折集禁造型漂移；与既有形象一致性机检正交，本条是语义映射的人工核对，不新增门禁。(来源: 电影级要素审计第二轮 B#15, 2026-12-09 吸收；人工清单不机检)

### 连续性锁契约
给"跨镜出现且观众看得出不一致"的可见事实写一条连续性锁：锁面用**提示词语言的最小名词短语**，会变的部分留给状态。锁写在所属条目下（服装锁写在造型条目），分镜写完后按"视觉依据"自动生效；被点名的条目，锁面原样进图片提示词正文。

### 资产锁的连续性纪律（增量/边界，2026-12-09 吸收）
> 与 `02-开发分集` 同源，此处只写资产锁的落点，不重复完整机制。

- **C 的 05 侧：continuity-lock 主数据唯一 + 派生不手改 + 漂移检测**：资产侧把 `视觉设定.md` 的条目/版本/状态当唯一主数据，逐镜帧、提示词正文、审核总览等按主数据派生，禁止直接手改派生件当权威；手改派生件视为漂移，回主数据修正后再重出。`02-开发分集` 已吸收完整机制（单一真相源、修订号、body_sha256），本层只落地"资产锁"这一处。(来源: oh-story tracking-protocol.md·check 漂移/单一主数据, 2026-12-09 吸收)

### 母题物件（★唯一登记处）
剧本或分镜点名、反复出现但本身无功能的物件（旧戒指、翻毛页角）。**识别特征（可数、可编号、有磨损）只在本层登记**；`06-分镜骨架` 的母题行、`15-审片验收` 的母题成对检查都只引用本层登记，不新增道具、不自造特征。

**道具贯穿链的语义行（screenwriting 增量，2026-12-09 吸收）**

每次母题物件露面，除既有「识别特征逐字一致、跨集磨损/数量记录」外，加一行人工语义核对：「这次露面是否改变道具含义 / 由谁的什么动作促成」。含义与身份的每次变换必须由**另一个人物的具体动作**促成，不由道具自己变化；没有他人对它做事的那次露面，删掉也不影响剧情，按冗余登记。与 02 揭示账本 / 04 反转对账配套，此处为 05 道具语义登记端，只做人工语义行，不修改既有道具机检门（`check_storyboard_frames.py --props`、`check_blocking_plan.py`），不新增产物字段、不写死次数阈值。(来源: screenwriting-skills·sw-scene-craft, 2026-12-09 吸收)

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

**人格指纹跨段盖章（super-director 增量，2026-12-09 吸收）**

每个主角在人物锚点/小传登记时配「1 金句 + 1 标志动作」两项人格指纹；跨段/跨集复用该角色时逐次盖章核对，确认标志动作与金句口吻仍是"这一个人"。与既有形象锚点（脸/发型/服装）正交——形象锚点管"长得一样"，人格指纹管"演得是一个人"。(来源: super-director《超级导演系统_全量合集》:1309-1310, 2026-12-09 吸收；人工清单不机检)

### AST-05 审查清单 + 年代锚点（2026-12-05 补）

AST-05 落地为三段序可勾选清单：结构核对 → 语义判断 → 创作者接受；机械检查项：每个结果指向可见场景 ID 并可回溯剧本，新变体写清基底/变化/原因/生效与结束位置（本体见 `references/asset-review-checklist.md`）。年代剧的服装/道具/环境按 `references/era-anchors.md` 锚定词表取型防年代漂移；设计总纲见 `references/asset-design-guide.md`。

### 三类锚点表（film-storyboard-generator output-format）
在 `视觉设定.md` 顶部建全片锚点表：
- **主体锚点**：核心角色外貌/服装/道具的固定描述（AI 一致性用）。
- **光效锚点**：全片主色调/布光风格/色温范围 → 供 `09-光影构图` 的 Step 0 全场色板引用。
- **声效锚点**：全片环境底噪基调/音乐风格/特效音规范 → 供 `10-声音设计` 引用。

**人物识别色（super-director 增量，2026-12-09 吸收）**

主角配色=移动的 Logo：全剧色指定锁死，按主色+辅色+禁用色三栏登记（不写死 Hex 值，§79 禁写死纪律）。三类锚点表扩「识别色」列作登记格式（不改机检）；识别色与场景色板冲突时以人物识别色优先；换装集须声明换装后的识别色。(来源: super-director《超级导演系统_全量合集》:2271, 2026-12-09 吸收；人工清单不机检)

### 四视图角色页（tudou，比 drama 更细）
每个具名角色一张四视图角色页：**非 2×2 方框**——左四分之一为颈部裁剪的正面面部特写；右四分之三为三个全身视图（无头正面身体、完整头部侧面、完整头部背面）。纯白背景、无框线、同一地平线。drama 有 `character-turnaround-sheet-prompts`，本条补精确构图。

### 音色绑定（tudou AUDIO_REFERENCE_MAP）
声线圣经 VOICE_BIBLE：每角色音色特征、语速、情绪基调登记成表。音频参考绑定八字段一一锁定（audio_label / filename / target_character / vocal_role / audio_mode / retention_marker / copied_or_referenced_scope / excluded_content），默认一对一锁；文件名不进提示词正文。drama 已有 `voice-reference-binding`，本条补"彻底拒绝才跳过"的意向三态。

### 风格后缀一致性（universal）
所有资产图/风格帧用同一个风格后缀（lens、color grade、lighting），多出图再择优，保持画风一致。

**系列视觉签名三件套（2026-12-09 吸收，B#27）**

同 IP 系列剧在项目层登记独占色 / 暖锚频次 / 惯用构图三件套，跨集复用；15 层终审抽 3 帧对账——"遮住字幕像同一部剧"。(来源: 电影级要素审计第二轮 B#27, 2026-12-09 吸收；人工清单不机检)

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

`008-图片提示词.md` 的产物类型 → ComfyUI 工作流卡选择（相对路径以本文件为基准；权威目录 `$WORKFLOW_CARDS/`，GUI 副本仅供打开不改）：

| 产物类型（008 章节） | 用这张卡（相对路径） | 说明 |
|---|---|---|
| IMG-CHAR 角色参考板（主链·**推荐**） | `$WORKFLOW_CARDS/01-分镜图片/01-角色板-A1底板生成-ZImageTurbo.json` → `02-角色板-A2三参考换人-QwenEdit.json` | A 链串行：Turbo 只管排版（8步/cfg1.0），QwenEdit 锁脸（20步/cfg3-4/euler/shift3，负向≤10词）；身份不足时接 `$WORKFLOW_CARDS/04-换脸与角色一致性/04_QwenEdit2509_三参考锁身份_静帧重生成.json` 兜底 |
| IMG-CHAR 角色参考板（备选） | `$WORKFLOW_CARDS/01-分镜图片/03-三视图-B独立电影合成-QwenEdit.json` | B 链独立并行，自带电影感光影，从人物照片重新开始，**不消费 01/02 产物**；要电影感或无底板时用，两条链可分别出图人工择优 |
| 参考脸源图（喂 inswapper） | `$WORKFLOW_CARDS/01-分镜图片/06-人像正面-832x1216-ZImageTurbo.json` + `07-人像侧脸-832x1216-ZImageTurbo.json` | 出 IMG-F 正/侧面像；换脸走 `$WORKFLOW_CARDS/04-换脸与角色一致性/01_inswapper_参考脸换脸_图片版.json`（首帧锁脸）、`03_脸模批量复用_一角色全片锁脸.json`（全片） |
| IMG-LOC 场景板 | `$WORKFLOW_CARDS/01-分镜图片/04-场景板-1344x768-ZImageTurbo.json` | 1344×768 横幅，与分镜底座同族（板帧同源） |
| IMG-PROP 道具板 | `$WORKFLOW_CARDS/01-分镜图片/05-道具板-1024x1024-ZImageTurbo.json` | 道具特写 + 状态变体各出一张 |
| SHOT-*.png 起始帧（timeline startImage） | `$WORKFLOW_CARDS/01-分镜图片/08-N5每镜挂板出帧-QwenEdit2511.json` | **起始帧唯一指定卡**：以角色板+场景板+道具板为参考逐镜挂板出帧（QwenEdit 2511）；出帧后再走 inswapper 图片版对首帧锁脸 |

**默认推荐链（零资产起步）**：01→02 出角色板 → 04/05 出场景道具板 → 08 挂板出起始帧 → inswapper 图片版首帧锁脸。参数三族不可互套（Turbo 排版族 / QwenEdit 编辑族 / H3 视频族），详见 `$WORKFLOW_CARDS/01-分镜图片/N4出图链-使用说明.md`。项目专属工作流放 `$PROJECT_ROOT/工作流/`，不改 02-工作流 通用卡。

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

### 特效资产契约（2026-12-07 吸收自 seedance-vfx v6.7/v3.7，自有实现；不依赖参考件）

- **特效是资产，不是气氛词**：进 `006-视觉设定.md` 的特效清单每条写七字段——**源 / 材质 / 运动路径 / 光交互 / 物交互 / 消散 / 终点**。泛词「魔法 / 爆炸 / 电影感 / 震撼」禁用，一律翻译成粒子、流体、烟、光、碎屑、形变或能量行为。
- **身份锚保护**：脸部／手部／logo／文字周边的特效只环绕、不穿过；特效光必须照到主体才不像贴图（与 09 层特效光交互、12 层特效光误读防护互补）。
- **归属判断在 06 层**：天气/雨丝这类画面级动态效果仍走第五查的能力边界判定，生成内 vs 后期逐镜登记到 06 层「特效归属表」；不在这里静默决定。

**单镜试跑门（批次放行纪律）**：批量出图前先出 **2 张代表镜**（1 张主体镜 + 1 张背影/多人镜——后者是先验高发区），人工过审后再放全批；返工成本从全批降到 2 张。

**路线纪律（重申）**：身份锁定走 inswapper（性别过滤），Qwen-Edit 只做编辑/光照，不做身份锁——多镜连续生产中会漂成棚拍拼版。


### C10 分层总览审核门（2026-12-06 补，晚风经过跑道）

**规则：人物、场景、道具、分镜逐镜帧四类资产，每类必须先出「总览页」供审核，审核通过才可进下一层；顺序不可跳。**

1. **分层顺序**：人物板总览 → 场景总览 → 道具总览 →（锚定帧）→ 分镜逐镜帧总览。上层审核未过，下层不放批。
2. **总览形态**：单文件 HTML（缩略图 base64 内嵌，脱离相对路径可独立打开），每张图带资产名/用途/核对要点；放项目 `分镜/资产/资产总览-<层名>.html`。
3. **审核记录**：用户逐张确认后，结论写进《静帧审核报告》或使用说明（含通过版本号）；未通过项列返工清单（换 seed 重 roll / 改提示词 / 换路线）。
4. **为什么**：晚风经过跑道实跑中，母版漏看台 + 逐镜位姿漂移两轮全批返工，均因「资产层未过审就进了下一层」。总览审核是全批返工成本的前置闸。

### C10-b 逐镜站位粗图门（2026-12-06 补，晚风经过跑道）

**规则：锚定帧层过审后、逐镜成帧转正前，必须先出「逐镜站位粗图」拼粗审总览，人工审核站位通过后才可转正（换脸/放大/进视频）。**

1. **站位粗图定义**：每镜 1 张低成本 img2img 出图，只审四项——①人物站位（她固定第二级台阶靠栏杆 / 他跑道侧栏杆外灯柱下 / 双人中间隔栏杆）②景别与构图 ③结构性场景元素（台阶/护栏/跑道/灯柱齐全）④道具与服装状态。**不审**细节质感、脸部（后续 inswapper 兜底）。
2. **粗图实现分路线**：
   - turbo 快模型（≤10 步）：粗图 = 正式候选图本身，出批 → 粗审 → 通过者同批转正，不重跑；不合格只重 roll 问题镜。**禁止出两次图**。
   - 慢模型（>20 步）：粗图降配出（减步数 + 半分辨率），粗审通过后同 seed 正式档重出；同 seed 跨分辨率构图会漂，需复检站位。
3. **粗审总览**：同 C10 总览形态（单文件 HTML 内嵌缩略图），放 `分镜/资产/资产总览-逐镜站位粗审.html`；人工审核结论（通过/重 roll 清单）写进审核记录。
4. **为什么**：晚风经过跑道 v4/v5 两轮逐镜全批均因站位错返工（S003/S005/S011 双人站位、他站错栏杆侧）；锚定帧只有类级 4 张，逐镜 img2img 幅度下站位仍会漂。粗图门把这层漂移拦在换脸/放大之前，返工只烧 turbo 几秒/张，不烧换脸放大链。
5. **脚本化（2026-12-06 补）**：本门流程壳 = `SKILLS/check_staging_coarse.py --overview 资产总览-逐镜站位粗审.html --record 审核记录.md --shots SHOT-001,...`——总览/记录缺失、记录含未通过标记、总览缺镜号均 FAIL-closed，防流程被跳过。文本层前置拦截 = `SKILLS/check_blocking_prompts.py --prompts 图片提示词.md`（站位段/frame/facing 硬维/互换禁令/正文空间词，接 N05）。

## 边界

不写图片提示词以外的媒体提示词，不生成图片。改写造型/道具状态后路由 `06-分镜骨架`、`10-声音设计` 核引用一致。

## 合并来源索引

| 来源 | 并入内容 |
|---|---|
| seedance-vfx（2026-12-07） | 特效资产七字段契约、身份锚保护、归属判断移交 06 层 |
| drama assets + image-prompts | 人物/造型/地点/道具、母题物件、图片提示词、三视图 |
| drama image-prompts（补遗） | 分支配方库：角色参考板、人物形象原型库（五维标签）、空镜配方、地点板、道具板、Lookdev 风格帧、Production Sheet、定点修改 preserve set |
| film-storyboard-generator | 主体/光效/声效三类锚点表 |
| tudou | 四视图角色页、VOICE_BIBLE、音色绑定八字段 |
| universal | 风格后缀一致性 |
| tudou HELL_GRIND（2026-12-05 补） | 资产七字段版本可追溯、BEHAVIOR_BASELINE 行为基线 |
| drama assets（2026-12-05 补） | AST-05 三段序审查清单、asset-design-guide、era-anchors 年代锚点 |
| screenwriting-skills·sw-scene-craft（2026-12-09 吸收） | 道具贯穿链语义行：每次露面核对含义是否改变、由谁的什么动作促成；人工清单不机检（不改 `--props` / blocking 门） |
| super-director / director-staging（2026-12-09 吸收） | 人格指纹跨段盖章、人物识别色、造型弧线映射行（B#15）、系列视觉签名三件套（B#27）；人工清单不机检 |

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

- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-assets/references/asset-design-guide.md
- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-assets/references/asset-review-checklist.md
- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-assets/references/era-anchors.md
- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-assets/references/_备份/（备份目录，含 README.md 与文件备份）
- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-image-prompts/references/review-and-fixtures.md
- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-image-prompts/references/sheet-prompt-guide.md
- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-image-prompts/references/variants-and-edits.md
- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-image-prompts/references/_备份/（备份目录，含 README.md 与文件备份）
- vendor/参考SKILLS/film-storyboard-generator/references/module-action.md
- vendor/参考SKILLS/film-storyboard-generator/references/module-ai-director.md
- vendor/参考SKILLS/film-storyboard-generator/references/module-horror.md

---

## 出图端实跑态机制（图像层验收与资产构造，2026-12-05 自 fl2v/r2v 实跑态增补）

> 上文五查是**提示词层**（出图前）自检；本节是**图像层**（出图后）验收与根因层资产构造方法。
> 出处：fl2v 手册 N4/N5 实战章节 + 《未说出口 EP001 制作全档案》。只增不改，与五查构成前后闭环。

### C1 出图后逐镜五道门禁 + 审片意见三层归因

五道门禁（出图后逐镜过）：
1. **人数**：纯 T2I 必须正向写 `EXACTLY ONE/TWO people`（不写必复制人/第三人）。
2. **几何**：窗/桌/门方位与底图一致。
3. **资产污染**：`*SHEET/*PAIR` 只能作参考图，绝不能当 image1 底图。
4. **全身**：脚/鞋/地面可见（对应历史"踝部裁切"返工）。
5. **动作坐向**：`seated upright` + negative 掉 `crouching`。

审片意见先分三层再动手（口诀："提示词执行得越正确而整体越错 → 是②不是①"）：
1. 提示词缺失 → 补模板（成本最低）；
2. 拆镜设计缺口 → 每条都"正确"但整体错，改拆镜规则；
3. 管线/资产问题 → 写全也防不住，重造资产。

### C2 机器门禁 + 审核总览拼图 + 放行纪律

- 机器门禁：查文件存在/尺寸统一/无拼图文件名污染（参考实现：`vendor/引用/实跑脚本/fl2v/check_storyboard_frames.py`，改 EXPECT 人数白名单即可套任意项目）。
- 自动出 16 张缩略拼图（`_审核总览.png`；等价工具：fl2v `h3_lint/h3_boundary_contact_sheet.py`、`后期与质检/contact_sheet.py`）→ 逐张看图人工打标（通过/合格/部分/重出）。
- **放行纪律**：全部通过才进锁脸/装配/视频；任一 FAIL 只重出问题镜并复跑。口诀："先分析，后总览；不通过，不下一步。"
- 教训：旧流程直接进锁脸，导致复制人/第三人/身份漂移流到成片才发现。

### C3 占用态双母版 + 双人底图法 + denoise 档位速查

- **底图物理上不含目标座位时任何提示词/negative 都救不了**（办公室案例：桌后无椅空间→男主坐最近空椅）。
- 正解：先造**占用态母版** A（看男主）/B（反打），`denoise=0.90` 重排构图（继承色调不继承布局）。
- **双人底图法**：先拿人数正确的底图再 0.60–0.66 微调，复制人风险≈0。
- denoise 档位表：0.55–0.62 换动作 / 0.60–0.66 双人交接 / 0.65–0.75 改景别 / **≥0.85 挪落位**（0.72–0.82 被"位置引力"拉回）/ 0.78 坐→站（须写 `the chair is EMPTY`）/ 0.90 母版重排 / **ECU 脱离底图纯 T2I**。
- 顽固项三次降级：提 denoise → 换底图 → 纯 T2I；一镜一问题一改。

### C4 静帧锁脸两条铁律

- **铁律一**：EditPlus 串行两段式（逐人换脸）第二次重绘 4/4 必劣化（denoise 1.0 全图重绘二次往返累积色彩漂移）。双人镜只锁脸可见者；确实两人脸可见也不要串行，一次调用写明两人或走 ReActor 局部。
- **铁律二**：inswapper 只换皮肤纹理，换不了发型/脸型骨架/耳饰——辨识度靠"长发中分+银耳线"的角色锁脸收益极低。**验证换脸生效必须 `face_restore=none`**（GFPGAN/CodeFormer 人脸增强改像素，造成"换脸成功"假象）；侧脸效果更差。

### C5 站位契约数据层四件套（脚本指针）

根因：分镜"对位"是世界坐标、CSV 无站位列、出图约束只管相对朝向不管谁左谁右→跨镜左右跳变。
- `blocking.py`：站位唯一真源模块（v2 朝向+场景地标，v4 第五维 `angle` 区分合法机位变化与人物跳位，v5 插入镜/离场镜运镜）。
- `blocking_baseplate.py`：生成站位示意底图 PNG（三分区色块+朝向箭头+地标条），补"出图无图像级站位锚、无独立核对基准"。
- `blocking_from_storyboard.py`：从分镜自动回填。
- `focus_landing.py`：把分镜"焦点：A→B"自动回填成英文焦点句（rack focus 是最省成本的电影感；防"5 镜全设计了焦点但提示词零落地"）。
- 位置：`vendor/引用/实跑脚本/fl2v/`（r2v 同名脚本在 `vendor/引用/实跑脚本/r2v/`）。

### C6 连续出图器（CSV 驱动批量出图引擎）

- `连续出图器/连续出图器.py` + 项目配置 JSON + 竖线分隔分镜表：A 路线（场景母版 img2img/纯 T2I，Z-Image Turbo 8 步）与 B 路线（QwenEdit-2509 多参考直出：image1=场景母版 + image2/3=人物肖像）双路线自动构造；`--only` 单镜、`--submit` 全量；`锁脸阶段.py` 独立成段。
- 位置：`vendor/引用/实跑脚本/fl2v/连续出图器/`。
- 与本工作流的"项目专属工作流放 5_漫剧"纪律兼容。

### C7 五段重组模板的 v1–v5 迭代坑位

[身份锚/站位/本镜正文/画风句/约束] 五段模板的五条实测教训：
1. v2：单人镜站位也必填（缺了人物"跑到别处/转了向"）。
2. v3：**单人镜约束句必须单列**——双人约束句落到单人镜 prompt 会凭空补出第二个人；脚本按人数自动分流。
3. v4：加 `angle` 维 + 焦点转移段。
4. v5：插入镜/离场镜运镜。
5. **anchor 只写场景里真实存在的固定物**（写 `STONE_TERRACE_RIGHT` 模型会自己猜"右边"在哪）。
- 模板正文：`vendor/引用/方案文档/fl2v/N5-逐镜漫画格操作卡.md`。

### C8 出图引擎选型与成本核算（F2 归口）

- 三引擎对比：本地 ComfyUI 零费用 / 即梦 Seedream 0.20 元/张（**输入图免费**）/ Nano Banana $0.134 起；审核失败不计费。
- 网页积分制与 API 两套收费别混算（积分消耗口径第三方说法互相矛盾、失败也扣积分）。
- **换引擎代价纪律**：不要因便宜中途换模型——换引擎破坏 N4/N5 板帧同源，确需换则三板与全部每镜帧一起重出。

### C9 静帧硬门禁（N5→锁脸不可跳过，2026-12-05 接入）

fl2v 手册 §5.10b 声明「不可跳过」，但源端只有 EP001 硬编码脚本；AutoSkills 已参数化为 `SKILLS/check_storyboard_frames.py`（`registry` 接 N05/N06；回归 `SKILLS/storyboard_frames_tests.py` 5 项全绿）。

```bash
PY="$COMFYUI_ROOT/python/python.exe"; GATE="SKILLS/check_storyboard_frames.py"
$PY "$GATE" --frames <静帧目录> --expect <镜号人数.json> \
    --props <镜号道具.json> --report <静帧审核报告_vN.md> --out <out目录>
```

- **机器门**：文件存在 / 尺寸与 `--size` 一致（默认 1344×768）/ 文件名不含 SHEET、PAIR、BOARD 拼图标记。
- **人工门 FAIL-closed**：`--report` 指向的《静帧审核报告_vN.md》必须存在且不含 `FAIL / 未通过 / 不通过 / 待补`；缺报告或含未通过标记直接阻断，不许进锁脸与装配。
- `--no-report-check` 只是调试绕过口，生产禁用；脚本同时产出 `_审核总览.png` 与 `_静帧机器门禁.json` 进交付包。
- `--props` 接 EP001「两杯咖啡全片未画」防线：镜号→关键道具 JSON，人工报告必须按镜写出道具核验，缺一项 FAIL；完整五项遗留与写法见 `节点契约/首帧内容审查清单.md`。
- 人数、身份、几何、动作坐向、全身入镜仍须 ViewImage 人工逐格看总览；机器门只是「不能跳过」的机械落点。
