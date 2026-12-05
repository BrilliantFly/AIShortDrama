---
name: video-prompts
description: 把逐层补完的分镜变成可直接复制的视频提示词与装配表——六层骨架、九段公式、一镜一主导运动、提示词密度、方言适配。用户提出"把分镜转视频提示词/写配乐提示词/文生图生视频动作"时使用；不生成媒体、不改分镜边界。
source_skill: 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-video-prompts
merged_from: drama video-prompts + 节点契约06(六层) + 导演运镜(九段) + tudou(密度/双提示词/10-12-15) + ai-drama-director(切段) + film-generator
cinema_element: 提示词落地 / 站位契约 / 段长控制
---

# S12 · 视频提示词

> 消费**已补完 L0–L5 的同一份分镜**，把每一镜翻成提示词。这是可替换槽位：
> `drama-video-prompts`（默认，方言齐全）与 `film-prompt-6layer`（通用六层，一镜一运动硬纪律）两候选。
> **只读分镜，不重写运镜/表演/声音字段**——这是"运镜乱"根治的关键。

## 输入 / 输出

- 读：`分镜.md`（L0–L5 全补完）、`视觉设定.md`、`表演动作`已在分镜内
- 写：`视频提示词.md`、`shotlist.csv`
- 门禁：`check_prompt_content.py` + `check_segment_length.py` + `check_blocking.py` + `--gate csv`

## 六层骨架（节点契约 06）

主体（服装锚）→ 动作（预警→动作→落点，来自 L2）→ 环境（场景锚，来自 L0）→ 机位（五维站位+景别+运镜，来自 L0/L1）→ 光线（来自 L3）→ 风格（来自 N00）。
**一镜一个主导运动**——"推镜+环绕+甩镜"会被平均成一团糊（网络四家来源一致）。40–80 英文词甜区，超 100 词模型开始把冲突指令平均化。必须写运镜终点与负面运镜（只写"机位不动"→ fl2v 会自动推近，项目 §43.2）。

## 中文九段公式 + 镜头句在前（导演运镜）

`【画幅与介质】+【景别】+【机位·高度·朝向】+【镜头焦段与焦点】+【主体与动作】+【环境与光】+【构图锚点】+【运动：速度+终点】+【质感与颜色】`
镜头信息放前三句，主体在后——前 30 字决定模型怎么理解全句。
**运镜三参数**：做什么（种类）· 多快（速度）· 到哪停（终点）。给时间优于形容词："5 秒内推到水珠特写" 比 "缓慢推进" 稳。

## 方言适配（drama 原版）

H3 / Seedance / Wan 三套方言，按 `00-项目路由` 的 `production_profile` 选；口型、原生时长、参考方式按方言契约。**Wan 3.0 方言细则已补复制**（2026-12-05）：中文正文、素材编号、多镜时间段，见 `references/wan-3.0.md`——此前正文声称支持 Wan 档但细则缺失，属断链已修。切到 `film-prompt-6layer` 时需重映射方言字段，并确认 `--gate csv` 通过。

## 提示词密度（tudou，冲突已裁决）

无固定比例（平均约 1 提示词 / 4–5 镜行），按场决定。合并多镜进一条提示词当且仅当：同一角色组 / 同一地点 / 连续情绪单元 / 时长合适 / 操作清晰。新增一个物理动作、运镜、角度、景别不自动产生新提示词。
**裁决**：drama 多镜容器需创作者同意——本条只给"何时合并/拆分"判据，不改变该闸门。

## 时长与切段（tudou + ai-drama-director）

10/12/15 秒三档 + 40 有效字符硬顶；切段触发：台词超 3 句、镜头 5–6 个、人物位置变化、情绪新阶段、新角色进入。**时长以项目声明为准**，本条只给预算方法。
- **切段触发补全（ai-drama-director）**：前后景关系改变；关键道具被拿起、递出、放下或消失；动作戏进入新节拍；对话从试探转冲突或从冲突转沉默。每段镜头数口径：通常 3–6 个 Shot，情绪/动作爆点最多可到 6+、单段不超过 8；每段只处理一个小情绪节拍、一个剧情推进点或一个动作节拍（对话戏每段约 2–3 句台词，动作戏每段约 1–2 个连续动作节拍）。切段后重写段首状态行。

## 题材视觉词块库（L2，可选，来自 director-storyboard Step 6）

写画面内容/光影色调时，用可执行英文画面语汇替代"气氛压抑""感觉很酷"。按题材取词块拼接：

| 题材 | 环境 | 人物状态 | 氛围 |
|---|---|---|---|
| 科幻/末日 | post-apocalyptic ruins, collapsed buildings, overgrown concrete | bioluminescent glow on skin, power awakening | desaturated color, muted earth tones, harsh sunlight through ruins |
| 都市/现实 | cramped apartment, neon storefront, wet asphalt reflecting signage | exhausted posture, phone screen glow on face, forced smile | cold fluorescent overhead light, cluttered background, muted saturation |
| 古装/历史 | courtyard with stone paving, wooden lattice windows, dust in light shafts | layered silk robes, restrained gesture, lowered gaze | warm candlelight, deep shadow, ink-wash tonality |
| 悬疑/犯罪 | narrow corridor, single door at the end, flickering bulb | half-lit face, unreadable expression, hand near pocket | hard side light, high contrast, deep black shadows |

**这是可选词表，不是必填**——与全片色彩方案（09 的 Step 0）冲突时以项目色板为准，
不拿词块覆盖 `short-drama.json` 的画幅/风格声明。单镜 ≤15s、C-to-C 不过必须打回重做这两条是硬约束。

## 登记行隔离（drama 原版）

后期配音/字幕/画内文字这类"勿贴入生成框"的信息写在登记行，不与 `### 可复制提示词` 正文同格式相邻。
自检：正文中不应出现以「口播」「字幕」「旁白」「画外音」「配音」开头的登记句。

## 表演弧六字段（★从 08 分镜层划归本层的"镜内可演"部分）

真正承担本镜可见变化的角色才写一条表演弧，六字段：
`agenda（目的）/ receive（接收）/ mask（外显面具）/ visible_leak（泄露）/ choice（选择）/ landing（落点）`。
- 状态未变的旁观者不进主表演通道；**没有掩饰就删除 mask/visible_leak，不填 none**。
- 外显通道五选：目光/呼吸声音/身体/语言/决断动作。远景不依赖细微眼睑变化；近景不必用夸张全身后退替代内心处理。
- **H3 反应镜配方**：触发 → 一个情绪词点名 → 两处当前景别读得到的泄露（目光停住、拇指悬住）→ 落点定住。反应在触发后 1.5 秒内落下，剩余时间给落点。实测：只写情绪词会演过头（自然度 2.8/5），本配方 4.0/5。Seedance 2.5 不套用。

**表演弧 × 相机相位同拍对齐（H3，来自 `CAMERA_EMOTION.md §2`）**：
一个连续镜内情绪有变化时，表演弧六字段按阶段写 ①②③…，
每拍绑定 L1 的相机相位（见 `07-运镜设计` 的"镜内情绪弧×相机相位"）：
`① 固定 50mm 呼吸平稳 ↔ agenda/receive`、`② 缓慢推+手持微抖 ↔ mask/visible_leak`、`③ 定住特写 ↔ choice/landing`。
**拍号必须逐拍对齐**——相机相位 N 对应表演拍 N，不能相机在第②拍推进、表演还在第①拍的 mask。
远/全景不写微泄露拍，只写"姿态变化拍"，相机相位相应改为景别/机位变化而非焦段呼吸。

## AI 导演思维 8 模块逐镜自检（H7，来自 module-ai-director.md）+ 第 9 条转写检查（2026-12-05 补）

写每条可复制提示词前，按 `references/module-ai-director.md` 的 8 模块逐项过（勾选式，不写进分镜字段）：
1. **分镜思维**：这镜服务哪句话？单一信息 ≤15s？
2. **镜头角度**：距离/高度/朝向/焦段四组词法各一个答案？
3. **高级感运镜**：主导运动一个、有终点？高级运镜是否服务情绪而非炫技？
4. **电影构图**：注意力落点先行、一个清晰焦点、可读剪影？
5. **镜头语言与调度**：180° 守线、视线匹配、多人朝向与出画方向一致？
6. **人物质感 5 技巧**：皮肤/眼神光/头发/衣料/动作惯性至少落 2 项？
7. **电影感 8 技巧**：见下节，全片统一项已锁、本镜取了哪几项？
8. **剧情/悬疑专项**：局部先于整体、反应先于真相（悬疑题材才过）？
9. **L3 动态光影转写**（2026-12-05 补）：分镜 L3 光线字段里的**段内光变化**（09 已标 `[动态]` 的项直取）必须逐句转写进 `detailed_description`——首帧像素只携带第一格光，段内动态光变化只有 prompt 能承载；静态光比可不重复（首帧已画）。

模块 8 的"电影感"可量化清单（f/1.8 浅景深、柯达 Vision3 分级、180° 快门运动模糊、
丁达尔体积光、2.39:1 宽银幕）是**可选质感开关**，取哪几项由项目 Look 决定，
但"全片光影风格统一"是硬约束（与 09 共守）。不拿这些参数当必填门禁。

## 动作速度与同时性文法（★治"0.1 秒瞬移"的执行端）

- 速度不靠形容词，靠**动词的短促度、方向的具体度、完成的干脆度**：用 snap/whip/drive/lunge/slam/already at，避免 slowly/smoothly/gracefully/in slow motion。
- 多人同时：主行动者主动语态，其余动作挂 `as / while / at the same time` 从句——**并列句会被按顺序渲染成串行动作**。
- 双人接触错开 0.3–0.5s（完全同步画成镜像滑稽感）。
- 武打收尾停在未落定状态时，正文不补"终于站稳""刀停在半空"这类落定句。

## 对白预算（drama performance-action-timing）

可用发声窗口 = 镜长 − 开口前等待 − 顺序动作 − 末尾反应。已接受 7 秒镜，首尾各占 0.5s，实际只剩 6 秒发声；台词估 8–10 秒即使写"0–7 秒"也不成立。H3 中文自然语速约 4.1 可发声字/秒（不含标点；`dialogue_characters` 含标点不能直接换算）。
口型契约：逐字台词不得改字增删换说话人；VO 的说话人在画面里时正文明写"嘴唇全程闭合"，生成后核对口型。

## MOTION 字段契约（drama，机械门）

每镜 `MOTION-...` 标题引用对应 `SHOT-...`，字段名固定依次：
`分镜、时长、生成方式、输入参考图、静态视觉锚点、起始帧、状态链、终点`，正文标题 `### 可复制提示词`（每非空行以 `>` 开头）。
四路径准备判定：真实 `REF-...`→图生视频；"无（已明确文生视频）"→必须写非空静态视觉锚点；`PLAN-...`→图生视频但不能提交；"无（待补）"→未准备好，不写最终文档。
续接路由：第二段起绑定上一段**实际视频与实际尾帧**；未取得真实产物标"待续接、不可提交"。逐字引文（四字以上）必须来自剧本，台词不在剧本里回 `03-剧本创作` 改。
**路线分档（同一条 MOTION 真值，两种输出方向）**：生产路线由 N00 问卷写入 `production_profile.route`，N10 据此装配——
`fl2v`（首帧像素锁）：起始帧+终点字段是权威，正文不写锁帧句，参考音频行会被剥离（音色靠画面+命名+台词文本），场景锁前置进每段 prompt；
`r2v`（参考注入）：`<Audio N>`/`Audio: reference` 标签与 VID-27 参考音频行生效，场景圣经走 global.prompt。
本节点产出保持路线中立的 MOTION 真值，方向差异只落在 N10 装配层（`../13-媒体生产/export_h3_timeline.py`）。

## 站位契约（项目门禁）

逐镜写五维站位 `frame/depth/facing/anchor/angle`，双人镜继承 180° 同侧、朝向、地标。门禁 `check_blocking`、`check_camera_craft` 验收。

## 双提示词契约（tudou，仅海外平台时高优先）

中英双稿是同一已批准单元真值的两次序列化，非松散翻译。parity audit：同 unit ID / 镜数与切点 / 角色位置服装道具 / 台词载荷 / 声音事件 / 开场态与退出态。drama 当前单语，本条作为可选升级。

## 平台审核规避词表（drama platform-safety-lexicon，送平台生成时生效）

原则：描述**镜头里看得见的东西**，不写剧情定性词。只约束送平台生成的文本，《剧本.md》《分镜.md》文档层不受限。
- **高风险类别 → 安全改写**：打斗暴力（杀死/砍杀/血溅 → 挥刀劈下、格挡后退、踉跄扶墙；伤口写"衣袖破损"不写血）；血腥（鲜血/尸体/断肢 → 深红色液体留在画面外、倒地不动、镜头切反应）；武器管制（枪械型号 → 冷兵器直接写形制，现代枪械写"黑色金属器械"并降频）；人物身份（真实演员名/领导人/宗教人物 → 一律角色锚点描述）；未成年人风险（儿童单独+危险场景 → 保证成年人在画内或改远景剪影）；穿着暴露（身体部位直白描写 → 服装形制与材质描写，镜头写构图不写部位特写）；品牌/Logo（真实品牌 → "无标识的白色瓶子"，避免可读文字）；违禁品（毒品/赌博用具 → 模糊化或道具化）；地标/国界（可识别真实地标 → 类型化场景母题、架空城市名）。
- **通用红线**：单条提示词超约 300 字平台指令跟随明显变差，优先精简；`复仇/背叛/阴谋` 这类定性词模型画不出来还可能触发审核；必须保留的暴力/敏感剧情事实写在分镜/剧本的文档层（给人看），不进提示词（给模型看）。
- **拒审后排查**：二分定位（提示词砍半重试，锁定敏感段落）→ 同义替换（仍拒则改画外/留白：镜头切反应、声音暗示）→ 降频重试（拆掉修饰从句只留主体动作，先过审再逐层加回）→ 确认的改写回写进《视觉设定.md》连续性锁或道具板。

## 集间延长衔接（drama episode-extend-chaining，仅 Seedance 2.0/2.5 等支持视频参考的平台）

同一连续动作跨集（长打斗、长追逐、一镜到底段落）用"延长"语法衔接，比首尾帧拼贴更顺。判断标准：观众**能不能察觉集与集的接缝**——能切断 → 默认冻结关键帧衔接（下一集首镜冻结关键帧 = 上一集收尾画面）；切不断 → 延长衔接。
- **写法（Seedance 2.0 格式）**：`视频1: 上一集成片（动作连续性参考）`；提示词首行 `将@视频1延长15s`，后接延续的动作描述与本集新增可见变化，节拍表照写；`【参考】@图片1 身份，@图片2 地理，@视频1 动作连续`。
- **规则**：上传物必须是上一集**成片**（不是草稿/单镜导出）；`@视频1` 只声明 `动作连续`，**不取人物脸**（脸仍由角色参考板控制，防止视频参考把脸拉漂）；首行指令必须是第一行，本集时长照常受原生时长约束；《分镜.md》本集首镜「输入参考图」写 `PLAN-EP<上一集>-LAST（…）《上一集成片》（用途：动作连续；…）`；延长段落整段过审后才算就绪，被拒按审核规避词表排查或退回冻结关键帧衔接。H3、Wan 等不支持视频参考的方言一律默认冻结关键帧衔接。

## 画内文字 exact_readable（drama，文字分层）

非画内字幕、caption 和对白文字叠加是独立文字层：除非剧本或创作者明确要求，正文直接声明全镜任何时刻不生成这些内容（不能只写抽象的"文字层为空"）。这条默认与画内文字独立：旗帜、标牌、屏幕等表面确有 `exact_readable` 义务时，正文**逐字写明准确字符、语言、承载面和位置**，不能用全局 `no-text` 覆盖；没有画内可读文字义务时才用全局无文字要求。画内精确文字是独立允许集合，不因关闭字幕而消失，也不让未批准文字混入。

## 参考音频行（drama VID-27）

本镜说话人物且目标模型接受参考音频时，在「输入参考图」下一行加：
`- 参考音频：REF-<slot>（顺序：<n>）· <音频路径>《<中文名称>》（用途：音色；角色：<人物名>；控制：<范围>；不得控制：<范围>）`
- 多条用 `；` 连接；路径照抄《视觉设定.md》该人物的 `- 声音参考：` 行；角色必须在本镜正文里说出《剧本.md》记在其名下的台词；`不得控制` 至少写 `台词、语气、情绪`（顿号/逗号分隔，不用「与」连接）。
- 音频 `顺序` 与图片**分开从 1 数**，即正文里的 `@音频N`、`<Audio N>` 或 `音频N`。音频不进「输入参考图」，分镜也不写这一行。
- **一镜只挂说话人那一条**：单轨执行端一镜只解一条音轨，挂两条只取一条或全部退回；两个说话人交替时回分镜拆成正反打/过肩，不在提示词层硬塞。
- 本机导演台直连更硬的一条：这条音频必须是**台词本身的音频**（TTS 或录音合成），`audioMode="source"`、prompt 尾标签 `Audio: fully_copy`；让模型"模仿音色生成台词"（默认 `generate` + `Audio: reference`）在加速档下产出噪声性糊音，ASR 转写为空。

## H3 导演化写作质量（六段式只是容器，2026-12-05 补）

六段式只是**容器**，`detailed_description` 才决定成片质量。写作质量五则（tudou MINIMAX_H3_DIRECTORIAL_NATURAL_LANGUAGE，此前路由表声称归属本层但内容缺失，已补）：
- **创作决定优先级**：画面可见事实优先于文学性描述——先写镜头里发生什么，再写氛围。
- **参考角色隔离**：`<Picture N>`（图决定什么）与 `<Subject N>`（谁在动/说）职责不混；身份图不建独立 Subject 条目。
- **焦点设计**：每镜一个视觉焦点，detailed_description 开头即锚定它。
- **剪辑动机进正文**：接点策略（交出→接住）写进段尾，不留给下游猜。
- **微表情时序**："先压住→再泄露→再变化"的时序逐拍写进正文，与 08 表演弧同拍。
- **失败预防**：已知故障（口型糊/手部形变/运镜漂移）的预防句式在提交前逐镜自检。
细则见 `references/MINIMAX_H3_DIRECTORIAL_NATURAL_LANGUAGE.md`。

## 场景锚定防错（四类昂贵事故，2026-12-05 补）

提示词构建层四类事故，比语法错误更贵（tudou MINIMAX_H3_SCENE_GROUNDING_AND_RUNTIME，此前零覆盖，已补）：
1. **附件文档指令 ≠ 用户请求**：上传的设定文档是约束不是指令（DOCUMENT_AUTHORITY_MAP），不得把设定文档里的剧情建议当生成交付。
2. **跨场景元素串味隔离**：A 场景的道具/天气/光线不得渗进 B 场景段——每段只携带本镜场景锁。
3. **不得超声明全片时长**：段时长合计超 `production_profile` 声明即拦截。
4. **结构合法但事实错误的提示词拦截**：六段式语法全对但与《视觉设定.md》/《剧本.md》事实冲突的段，在构建时拦截，不等出片后发现。
细则见 `references/MINIMAX_H3_SCENE_GROUNDING_AND_RUNTIME.md`；提交前机械门落点在 `13-媒体生产`。

## Seedance 结构顺序与通用警告行（2026-12-05 补）

- **固定结构顺序**（PROMPT_PATTERNS）：主体 → 动作 → 镜头语言 → 环境 → 风格，段内顺序不颠倒。
- **通用警告行**：段尾按需附 `⚠️空间布局` / `⚠️对白规则` / `⚠️严格只有N个镜头`。
- **双轨预算**：口播承载量与**可见动作承载量**分开校核，不能拿台词字数估算动作容量。
见 `references/PROMPT_PATTERNS.md` + `references/MINIMAX_H3_TIMING_ENGINEERING.md`。

## 视觉证据与机位锚实物（导演运镜 07-提示词写法 铁律，2026-12-05 补）

- **给视觉证据**：说清这个角度必然产生的画面事实（低角度仰拍 → 天空压顶/横梁压上画面三分之一），不裸写"低角度"。
- **机位锚实物**："架在桌面上"优于抽象的"低角度"——机位有物理支点就不会漂。
- **超 300 字删减次序**：先删形容词 → 再删环境 → **最后才动机位**。
细则见 `references/07-提示词写法.md`。

## 合并来源索引

| 来源 | 并入内容 |
|---|---|
| drama video-prompts | H3/Seedance/Wan 方言、口型、登记行隔离、配乐意图 |
| 节点契约 06 | 六层骨架、一镜一运动、词数甜区、负面运镜 |
| 导演运镜 | 中文九段、镜头句在前、运镜三参数、四查诊断 |
| tudou | 密度判据、10/12/15 三档、40 硬顶、双提示词契约 |
| ai-drama-director | 切段触发条件 |
| film-storyboard-generator | 画幅适配原则（不硬编码参数串） |
| drama video-prompts（references） | 平台审核规避词表、集间延长衔接、exact_readable 文字分层、VID-27 参考音频行、切段触发补全（ai-drama-director） |

## references 细节资产

> 源：`参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-video-prompts`（refs 17 个）＋ drama `short-drama` 编排侧与时长相关 refs。
> 原则：SKILL.md 只增不改；references 精选复制＋全量指针；agents/、scripts/ 不搬。

### 已复制（本地）

| 文件 | 内容 |
|---|---|
| references/platform-safety-lexicon.md | 平台审核规避词表：高风险类别安全改写、通用红线与拒审后二分排查（正文"平台审核规避词表"节直接依赖）。 |
| references/episode-extend-chaining.md | Seedance 类平台集间"延长"衔接语法：`@视频1` 动作连续参考、不取人物脸（正文"集间延长衔接"节直接依赖）。 |
| references/stage-contract.md | 视频提示词阶段契约与 VID 全规则细则表：含 VID-27 参考音频行、VID-13/15 多镜分组、MOTION 字段契约与四路径判定。 |
| references/module-ai-director.md | AI 导演思维 8 大模块（分镜思维/镜头角度/高级运镜/电影构图/镜头语言调度/人物质感 5 技巧/电影感 8 技巧/悬疑专项）；2026-12-04 从 02-开发分集 补复制到真正的消费者节点，正文"8 模块逐镜自检"依赖。 |
| references/minimax-h3.md | H3 方言细则：音轨硬约束十条（§9 对白必须 `source` 模式 `Audio: fully_copy`）、本机导演台续接、时长与对白容量、字数甜区。 |
| references/MINIMAX_H3_DIRECTORIAL_NATURAL_LANGUAGE.md | H3 导演化写作质量：创作决定优先级/参考角色隔离/焦点设计/剪辑动机/微表情时序/失败预防（正文"导演化写作质量"节直接依赖，2026-12-05 补复制）。 |
| references/MINIMAX_H3_SCENE_GROUNDING_AND_RUNTIME.md | 场景锚定防错：附件≠指令/跨场景串味/超时长/事实错误拦截（正文"场景锚定防错"节直接依赖，2026-12-05 补复制）。 |
| references/MINIMAX_H3_TIMING_ENGINEERING.md | 时长工程与口播/可见动作双轨预算（正文"Seedance 结构顺序"节直接依赖，2026-12-05 补复制）。 |
| references/PROMPT_PATTERNS.md | Seedance 固定结构顺序与通用警告行（同上，2026-12-05 补复制）。 |
| references/07-提示词写法.md | 视觉证据/机位锚实物/300 字删减次序铁律（正文同名节直接依赖，2026-12-05 从导演运镜补复制）。 |
| references/wan-3.0.md | Wan 3.0 方言：中文正文、素材编号与多镜时间段（正文"方言适配"节直接依赖，2026-12-05 补复制，此前缺失）。 |
| references/performance-action-timing.md | 表演弧、动作预算与对白预算细则（VID-04/05 显式标时合计、可发声窗口、口型契约；正文"对白预算"节直接依赖）。 |
| references/target-model-profile.md | 目标模型能力档案：九条能力轴、原生时长区间与 exact_readable 画内文字分层细则（时长相关＋文字分层直接依赖）。 |
| references/model-and-delivery-profiles.md | 模型与交付配置指南：VID-10 generic 档、单拍/多镜合生/续接的交付组织、时长容量与音画同出分流（时长相关）。 |
| references/camera-audio-continuity.md | 摄影机与环境声音连续性规则细则：VID-06/07 固定与移动过渡、声音同轨连续性（"一镜一个主导运动/负面运镜"的规则底座）。 |

### 未复制（见参考源）

| 文件 | 内容 |
|---|---|
| references/delivery-profile.md | 交付档案：容器算术与槽位语义、多镜容器与静态漫剧的交付路由。 |
| references/generability.md | 动作可生成性判据：日常影像常见度、动作负载与形变生成风险。 |
| references/motion-recipe.md | 起点—变化—终点：单镜运动正文的最小配方。 |
| references/production-prompt-grammar.md | 生产视频提示词语法：边界、连续性与写法选择（外部执行端用）。 |
| references/review-and-fixtures.md | 视频提示词审查量表与合成案例（完成前边界检查）。 |
| references/seedance-2.0.md | Seedance 2.0 方言：中文分镜、素材与声音语法。 |
| references/seedance-2.5.md | Seedance 2.5 方言：长叙事、时间戳与任务类型语法。 |
| references/video-prompt-guide.md | 视频提示词写作指南：单镜结构、参考分工与构图防崩。 |

### drama short-drama 编排侧指针（不复制，见参考源）

- `参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama/references/creator-workflow.md` — 生产档案状态机：集数、单集目标时长、画幅与 production_profile 的 accepted/unset（正文"时长以项目声明为准"的声明处）。
- `参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama/references/creator-documents.md` — 五份创作文档写法与分镜时长字段（4s/8s 档、多镜分组时长等于成员之和）。
- `参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama/references/knowhow-index.md` — 规则与路由索引：表演动作与时长、目标执行端能力档案等主题的 owner 路由。
