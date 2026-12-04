---
name: drama-router
description: 漫剧全流程的入口与编排。判定制作形态、初始化项目骨架、路由到后续要素 skill、维护 Dashboard 与全局节奏/生产契约。用户提出"创建/继续项目""看进度/下一步""做 Look Development""导出制作资料"，或任务跨多个创作要素时使用；明确的写作、资产、分镜、运镜、声音等要素请求由对应要素 skill 直接处理。
source_skill: 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama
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

3. **生产形态与 Look Development**：可选分支，不是进入分镜的固定门槛。
4. **节奏/生产契约**：`creator_authority.rhythm_profile` 与 `production_profile` 走"提议→接受→写入"三步；下游只按 `status=accepted` 的档案核对。
5. **生产硬闸门**：外部生产永远 `preview → explicit confirm → run`；归档只复制点名文档，排除凭据与绝对路径。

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

- 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama/references/audience-reveal.md
- 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama/references/pickup-and-alternate.md
- 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama/references/reference-roles.md
