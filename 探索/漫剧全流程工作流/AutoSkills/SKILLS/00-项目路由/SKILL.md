---
name: drama-router
description: 漫剧全流程的入口与编排。判定制作形态、初始化项目骨架、路由到后续要素 skill、维护 Dashboard 与全局节奏/生产契约。用户提出"创建/继续项目""看进度/下一步""做 Look Development""导出制作资料"，或任务跨多个创作要素时使用；明确的写作、资产、分镜、运镜、声音等要素请求由对应要素 skill 直接处理。
source_skill: vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama
cinema_element: 制作管理
---

# S00 · 项目路由与初始化

> 职责：**只做编排，不做创作**。定制作形态、建项目骨架、把请求路由到对应要素 skill。
> 来自 drama `short-drama` 主 skill，是本工作流的 creator-first 入口。

## 输入 / 输出

- 读：用户需求、项目配置 `short-drama.json`
- 写：项目骨架、创作者决策档案、`_工作流产物/_active.json`
- 门禁：无（元层）

## 核心职责

1. **creator-first 五文档**：每集按需维护 `剧本.md`、`视觉设定.md`、`分镜.md`、`图片提示词.md`、`视频提示词.md`；不建并行的结构化创作真相。本工作流追加一条：分镜是唯一逐层加深的主干（见 `SKILLS/字段契约.md`）。
2. **路由表**：把用户请求交给唯一 owner，不代写、不并跑。

| 用户要做什么 | owner 要素 skill |
|---|---|
| 分析长篇原著 | `01-原著分析` |
| 开发点子/分集地图 | `02-开发分集` |
| **先出大纲/给大纲过目/大纲确认后再写** | `02-开发分集`（出 `001-大纲.md` 并停靠确认，未确认不进 03） |
| 写/改单集剧本 | `03-剧本创作` |
| 节奏/情绪曲线体检 | `04-节奏审计` |
| 拆人物/场景/道具 | `05-视觉资产` |
| 做分镜骨架 | `06-分镜骨架` |
| 定机位运镜 | `07-运镜设计` |
| 设计表演动作 | `08-表演动作` |
| 定光影构图 | `09-光影构图` |
| 设计声音 | `10-声音设计` |
| 定转场与连续性 | `11-转场连续性` |
| 写视频提示词 | `12-视频提示词` |
| 生成媒体 | `13-媒体生产` |
| 剪辑成片 | `14-剪辑成片` |
| 审片验收 | `15-审片验收` |

3. **剧本信号 → 规则入口表（自动决策链的桥）**：从剧本/beat 清单里识别到下列信号时，
   直接路由到 owner 层的对应查表规则，不让创作者自己翻 references。
   这是"人驱动查表"升级为"信号驱动查表"的唯一入口，各要素层的 SKILL.md 正文要有对应路由小节承接。

| 剧本信号（beat 清单里出现） | 先查 | 写入字段（owner） |
|---|---|---|
| 情绪词：愤怒/恐惧/悲伤/喜悦/… | `07/references/01-情绪与镜头的对应.md` 六维 + `08/references/MICRO_BEATS.md` 身体细节 + `09/references/lighting.md` 布光 | L1 运镜 / L2 表演 / L3 光线 |
| beat 类型：揭示/对峙/转折/… | `04/references/02-剧情功能与镜头方案.md §二` 8 类配比 | L0 beat类型 → 07 镜序骨架 |
| 场景型：内景/外景/Day/Night/天气（枚举同 04 输出，只管时空天气） | `09/references/lighting.md` 5 类场景布光 | L3 光线/色彩情绪（另 L4 环境底噪） |
| 题材信号：恐怖/悬疑/科幻（N02 题材卡 / production_profile.genre，非场景型） | `09/references/lighting.md §4.4/§4.5` + `02/references/module-horror.md` | L3 布光 + 题材视觉基调 |
| 双人同框对话 | `07/references/01-情绪与镜头的对应.md`（正反打/焦点滑动）+ `08` 权力动态 | L1 焦点/L2 表演 |
| 动作型：打斗/追逐 | `08/references/action-choreography.md` 双主语对招 + `fight-shot-budget.md` 配额 | L2 表演（预警→动作→落点） |
| 道具特写/关键物件首次出现 | `06/references/keyframe-craft.md` + `05-视觉资产` 视觉依据登记 | L0 视觉依据/L1 焦点 |
| 静默/无台词反应 | `04` beat 密度留白判据 + `10` 环境底噪层 | L0 镜长/L4 声音 |
| 镜内情绪弧线变化 | `07/references/CAMERA_EMOTION.md §2`（相机相位）+ `12` 表演弧六字段 | L1 运镜意图 + 12 表演弧（同拍绑定） |

  信号未命中任何行时，按常规流程由 owner 层人工判断，不强行套表（drama 纪律：不拿固定词表阻断交付）。
  注意 05 层禁令：不用名词/人名匹配直接建资产——信号只驱动"查哪条规则"，不直接生成资产。

4. **生产形态与 Look Development**：可选分支，不是进入分镜的固定门槛。
4. **节奏/生产契约**：`creator_authority.rhythm_profile` 与 `production_profile` 走"提议→接受→写入"三步；下游只按 `status=accepted` 的档案核对。
5. **生产硬闸门**：外部生产永远 `preview → explicit confirm → run`；归档只复制点名文档，排除凭据与绝对路径。

**全剧色彩弧线（2026-12-09 吸收，§79 遗留兑现）**

全剧在项目登记层登记一行色彩弧线：起点主色板 / 终点主色板 / 载体（人物服化或场景色）/ 允许 shift 的集号。人物黑化=主色漂移，须登记漂移轨迹（自哪集起、向哪个色漂、经哪些集号过渡）；09 层按此消费，本层只登记、不做机检。(来源: 第二轮审计 B#29 自研登记格式, 2026-12-09 吸收)

**全剧首尾对仗登记（2026-12-09 吸收，N5 第三轮·参照）**

项目登记层在色彩弧线旁加登记一行**全剧首尾对仗**：首集哪一镜 / 终集哪一镜 / 锚点（同一构图、同一动作或同一物件），终集镜像回到首集锚点完成全剧闭环；无对仗设计的项目登记「无」即可，不作硬性要求。参照《卧虎藏龙》镜 16「首尾呼应，回到开篇构图，完成闭环」。本层只登记锚点，构图落地由 06/09 层消费，集级收尾分型见 `02-开发分集`，不新增门禁。

## 阶段 0 · 开工问卷（项目级，init 时问一次）

> 来源：novelist `chinese-novelist-skill-master` 的"8 问确认"与 drama `production-form-profiles` 提问维度的合并改造。
> 目的：项目启动时让用户选定方向，答案进决策档案，下游按 `status=accepted` 核对，不各自猜。
> 执行方式：逐题询问用户并给选项（可用 AskUserQuestion 类交互工具）；**问完即连续创作，中途不再打断**。

| # | 问题 | 选项依据 | 未答时 |
|---|---|---|---|
| 1 | **制作形态**：Q版表达 / 二维动态漫 / 国漫二次元 / 实拍 / 水墨笔触 / 风格化三维（混合形态须声明各层职责） | `references/production-form-profiles.md` 提问维度 + form-cards/ 6 张卡 | 留 `null`，N05 前必须补 |
| 2 | **画幅与体量**：画幅（21:9 / 16:9 / 竖屏 9:16）、集数、单集目标时长 | `short-drama.json` 原生时长三档 | 留 `null`，各层按项目声明兜底 |
| 3 | **生产环境**：本机 ComfyUI / minimax_h3 / 云端 / 暂不生产 | registry `produce` 候选实现 | 默认"暂不生产"，只出文本产物 |
| 4 | **生产路线**（仅生产环境选 minimax_h3/本机 ComfyUI H3 导演台时问）：fl2v 首帧像素锁 / r2v 参考注入 / 两条都跑。**路线决定下游提示词方向与装载格式**（N10 路线装配分档）：fl2v 音色靠画面+命名+台词文本、场景锁前置进每段 prompt；r2v refAudios 真注入音色、场景圣经走 global.prompt | H3 导演台实战库（fl2v/r2v 双路线实测） | 默认 `fl2v`（EP001 实跑主线），写入 `creator_authority.production_profile.route` |
| 5 | **对白语言与硬边界**：语言、禁用词、敏感边界、必须保留的设定 | 用户声明 | 无特殊边界 |

写入规则：答案经"提议→接受→写入"三步进 `creator_authority`（同节奏/生产契约）；项目级答案写 `short-drama.json` 首次 init 字段。**问卷只决定方向，不替代创作**——N02 创作级问卷另有四问（见 `02-开发分集`）。

## 产出命名规范（2026-12-05 起，实跑固化）

全部环节产出按流水线顺序加**三位数字前缀**，一目了然谁在前谁在后；**导演台可装载的最终产物单独放 `最终出产/` 目录**，文本真值不进该目录：

| 序号 | 文件 | 链路来源 |
|---|---|---|
| 001 | 001-大纲.md | 共用大纲件：drama develop 产故事核/人物弧线/分集梗概，novelist 保留原件不改；须人工确认 accepted 才解锁 N03（2026-12-09） |
| 002 | 002-人物档案.md | novelist 规划件 |
| 003 | 003-场景设定.md | novelist 规划件 |
| 004 | 004-剧本.md | drama 文档 |
| 005 | 005-节奏审计.md | 集成层（beat 四字段） |
| 006 | 006-视觉设定.md | drama 文档 |
| 007 | 007-分镜.md | drama 文档 |
| 008 | 008-图片提示词.md | drama 文档 |
| 009 | 009-视频提示词.md | drama 文档 |
| 出产 | `最终出产/timeline_*.json` + `000-使用说明.md` | N10 装配器输出，供导演台装载 |

规则：①三类件默认全出（novelist 规划件 + drama 五文档 + 集成层件），不压缩合并（合并的正确形态是**引用而非吞并**，`001-大纲.md` 为例外：由 drama develop 在新项目先出并确认，已有剧本项目不强制补），被合并文件的头部必须写上游映射；②文件改名时用脚本同步全部跨文件引用，禁止留下断链；③`最终出产/` 只放可直接喂 H3 的产物（timeline JSON/成片），附 `000-使用说明.md` 写装载步骤与重新导出命令。

## 节点流转机制（谁审、审什么、怎么走，2026-12-05 固化 / 2026-12-22 强制化）

**人工关口必须执行，不得跳过、不得事后补审**（2026-12-22 用户裁定，F196）——下游门禁审的是"机械合规"（字段齐全/引号对数/帧网格），**不重复上游的人工判断**，但人工判断这道工序本身**不可省略**：

| 关口 | 节点 | 审什么 | 执行脚本（已有优先，不得另造平行脚本） | 不通过时 |
|---|---|---|---|---|
| ①方向 | N02 方向问卷 | 题材卡/主角冲突/爽点结局/节奏档案，accepted 后不得中途推翻 | 人工 preview→confirm（无脚本，写进 `故事设定.md` 方向档案） | 重开问卷 |
| ②大纲 | **N02 `001-大纲.md`** | 故事核/人物弧线/分集梗概；preview → 明确确认 → 写 `status: accepted` 才解锁 N03；"继续/没问题"不算本次确认 | `skill_root:check_outline_contract.py`（默认读 `001-大纲.md`，头部须 `status: accepted`） | 改大纲重审（改一行也重 preview+confirm，旧版归档 `_work/`） |
| ③真值 | **N03 剧本** | 用户确认剧本通过 → 锁定为唯一真值 | 人工确认，写入剧本头部「确认结论：通过 + 日期」；`check_dialogue_voice_plan.py` 消费对白 | 改剧本重审（唯一人工审剧本处） |
| ④资产 | N05 资产条目 | 提议→接受→写入三步，只审一次，后续复用 | `check_asset_plates.py`（C0）+ `check_asset_review.py`（C12 总闸，显式放行结论行） | 重新提议 |
| ⑤成片 | N13 审片 | **对象是成片视频**（REV 规则），不是回头再审剧本 | `gate_root:check_review_report.py`（preview/final 两档）+ `check_aesthetic.py`（审美四问）+ `check_asr_subtitles.py`（语言抽验）+ `detect_burned_subtitles.py`（烧字复扫） | 暴露真值类错误（REV-16/23）→ 改 00X 件+重导出，不重走全链人工审 |
| ⑥首帧放行 | N05→N10 | 出图后先机器自检→审核总览→人工逐格放行→写凭据，才许渲染 | `check_frames_release_gate.py`（`--audit` 写凭据 / `--verify` 渲染前校验；时序锁+帧签名锁） | 重出问题镜并重审，禁止直接渲染 |

### 人工复核强制执行纪律（F196，2026-12-22 用户裁定）

1. **必须执行**：上表 6 个关口是生产硬闸，缺任一关口的放行凭据即视为未完成，不得进入下一节点、不得交付。人工复核**不得事后补审**——报告落盘时间必须晚于被审产物（`check_frames_release_gate` 时序锁），产物变更后凭据失效须重审（帧签名锁）。
2. **已有脚本优先，不得另造平行脚本**：每个关口都指定了执行脚本。执行时先查该脚本是否已存在；**存在就直接跑，不许另写功能重叠的新脚本**。脚本参数不满足需求时，走第 3 条。
3. **脚本有问题先提示、再更新脚本内容**：若已有脚本存在缺陷（如漏判语言、判据与 F126 冲突），必须先向用户提示"脚本 X 的问题 Y、拟如何改"，经确认后**更新该脚本本身**（保留 `.bak` 备份），而不是绕过它另造轮子。脚本更新后须跑回归与 `--validate`。
4. **质量链强制**：给了 `--project-root`（或显式给了人工产物目录）即强制跑人工关口，缺凭据 FAIL 而非 SKIP；`--no-report-check` / `--skip-swap` 等绕过口仅调试可用，生产禁用。
5. **默认 SKIP 的边界**：`--film-fields` / `--film-quality` 等"创作决策项"仍按新项目显式开启；但本表 6 个关口不属于创作决策项，**一律强制**。

自动推进的节点（N04/N06/N07/N08/N12/N15/N16 查表落字段 + N09 逐镜自检 + N10 装配门禁）：产出过 `check_*` 门禁即进入下一节点，人工不参与；门禁不过按报错改本层产物。出图（N10 前段）分四批推进，**批间人工看板**（角色板→场景道具板→起始帧→锁脸入库，详见总览文档「出图总览」节）；样片出片后人工看样片决定续接/重生成。

## 硬边界（来自 drama 原 skill）

- 不为补齐名义流水线伪造上游；现成剧本可直接拆资产，已有分镜可直接写提示词。
- 修改故事/镜头职责/上游时长声明，回到负责该内容的要素文档。
- 不自动开始用户没点名的审查、归档或生产。
- 视频提示词遇到"输入参考图：无"，先路由分镜 owner 检查并刷新绑定，不把"没手工指定"当成默认文生视频。

## 项目工具与交付机制（drama 原版补遗，来源 short-drama/SKILL.md；原则性描述，工具本体在参考源 `short-drama/scripts/`）

- **project_tool.py 生命周期命令**（工具本体在参考源）：
  - `init`：建项目骨架；已确认的语言/提示词语言/画幅/集数/单集目标时长在首次 init 就带上，未确认项才留 `null`；`unset` 只表示尚未决定，不另造中间状态。
  - `publish`：按 `--owner` + `--artifact-id` 发布产物（一个路径只有一个 owner）；`accept`：创作者接受后改决策状态；`set-authority`：把已接受决策写入 `creator_authority` 等权威字段（对节奏档案校验字段、类型与范围，缺字段/越界/未知字段拒绝写入）；`status`：复核档案生效状态，`profile_notes` 列出各自有效、合在一起却做不到的设定；`export`：交付快照（见下）。
  - **决策三步写入**：先在 `输入/profile.jsonl` 写一行决策记录（`accepted_value` 即要落进 `choices` 的对象本身），再 publish → accept → set-authority；档案只能从已发布、已接受的创作者决策写入。
- **dashboard_server.py Dashboard**：`--detach` 独立运行，地址/端口/pid 记录在 `<workspace>/.short-drama/dashboard.json`（仅本人可读），`--status` 打印链接、`--stop` 停止；同 workspace 已有在跑实例时重复启动只打印同一链接。按阶段展示：全剧页给下一步与分集进度，每集分剧本/设定/分镜/提示词/成片/审查六视图，⌘K 搜索全剧；画面只认文档里的绑定（分镜 `用途：起始帧` 的 `REF-...`、剪辑单「来源」、成片输出），没有绑定显示空位，不按文件名配图；它不负责工作流编排或媒体生产。
- **manifest + sha256 交付包校验**（原则性描述，工具本体在参考源）：`export` 把点名文档与制作成果复制到项目外 `--out`，附 `manifest.json` 与 `checksums.sha256` 供收件方校验完整性；排除 `输入/`、`交付/`、`.short-drama/`（私有输入、凭据、绝对路径不外带）。`export` 是当前状态快照，manifest 里 `asserts_approval` 恒为 `false`；需要带审批证据的正式交付走 `package`/`verify` 路径。

## 合并来源

| 来源 | 合并内容 |
|---|---|
| drama `short-drama` | 五文档路由、Dashboard、创作者决策三步写入、生产硬闸门、跨文档检查（第 6/9/10 步） |
| drama `short-drama`（补遗） | project_tool.py 生命周期命令（publish/accept/set-authority/status/export）、dashboard_server.py 运行方式、manifest+sha256 交付包校验（原则性描述，工具本体在参考源） |
| novelist（改造吸收） | "8 问确认"的项目级 5 问（制作形态/画幅体量/生产环境/生产路线/语言边界），答案走既有决策三步写入（阶段 0 节） |
| seedance-2.5-scene-director / 第二轮审计 | 全剧色彩弧线登记格式（B#29，2026-12-09 吸收，人工清单不机检） |

## 关联

- 字段宪法：`SKILLS/字段契约.md`
- 调度器：`tools/orchestrator.py --list / --plan / --use`

## references 细节资产

### 已复制（本地）

| 文件 | 内容 |
|---|---|
| contract-and-ownership.md | 契约与所有权：工作流不是瀑布、跨文档交接与决策三步写入的依据 |
| creator-documents.md | 五份创作文档（剧本/视觉设定/分镜/图片提示词/视频提示词）的字段与跨文档核对语法 |
| creator-workflow.md | creator-first 工作流：唯一落盘、按需维护、不建并行结构化真相 |
| knowhow-index.md | 规则与路由索引：决策路由到负责技能、规则分级与冲突优先级 |
| look-development.md | Look Development：把视觉方向变成可比较代表帧的规格与提示词 |
| production-form-profiles.md | 把视觉方向翻译成制作形态的提问维度与责任边界（逐形态细节见 form-cards/） |
| runtime-preflight.md | 项目定位与安全写入、生产硬闸门的运行前检查 |
| form-cards/（6 张卡） | 六种制作形态的执行细节：Q版表达、二维动态漫、国漫二次元、实拍、水墨笔触、风格化三维 |

### 未复制（见参考源）

- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama/references/audience-reveal.md
- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama/references/pickup-and-alternate.md
- vendor/参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama/references/reference-roles.md

---

## 跨机路径与工作流修改纪律（2026-12-05 自 fl2v/r2v 实跑态增补）

### D4 跨机路径解析 + 《路径约定.md》

- `paths.py`（`vendor/引用/实跑脚本/r2v/paths.py`）：`COMFYUI_ROOT`/`COMFYUI_INPUT` 环境变量 → 常见位置多盘符探测 → 回退历史默认值并 stderr 告警。换机/换盘零成本。
- N00 门禁：`python SKILLS/check_env_paths.py --strict --report env_report.json`（H7 防线）。变量已设但无效写 stderr 告警、关键变量缺失 FAIL；可选 `$WORKFLOW_CARDS`/`$PROJECT_ROOT` 只报 SKIP/WARN。不改 vendor 原件。
- 仓库级路径规范见仓库根 `路径约定.md`：仓库内一律相对路径、`<资料库根>/` 占位、脚本内 `Path(__file__)` 推导、历史路径只回溯不照抄。
- 本工作流 registry 的 `gate_root`/`skill_root`/`r2v_gate_root` 已锚仓库根；ComfyUI 外部环境路径层按上述约定补。

### G3 工作流修改顺序与项目卡归属纪律（强制）

改 ComfyUI 工作流的三步同步顺序，**禁止反向、禁止只改一处**：
1. 先改 `$WORKFLOW_CARDS` 现役库；
2. 再同步工作流底座；
3. 再同步 GUI 副本。

- 项目卡（EP 专属装配产物如 `H3-EP001-出片-*`）放 `$PROJECT_ROOT/工作流/`；`$WORKFLOW_CARDS` 只留通用卡。
- **实战样例 ≠ 模板**（S004 便签写明"由通用02 填充生成，勿当模板复用"）。
