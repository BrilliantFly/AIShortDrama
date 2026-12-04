---
name: film-storyboard-generator
version: 1.0.0
display_name: 顶级影视分镜生成器
display_name_en: Pro Film Storyboard Generator
description: "顶级影视分镜脚本生成器。当用户提供了剧本/故事、需要生成专业影视分镜脚本时使用——覆盖恐怖短片、动作打斗、剧情悬疑三大类型的分镜设计，输出全局锚点设定表、节奏总览表、12 列完整分镜表格（含可直接使用的 AI 生成提示词），支持横屏 16:9 与竖屏 9:16 画幅自动适配。触发词：分镜脚本、分镜表、影视分镜、storyboard、剧本转分镜、镜头设计、AI 视频提示词、导演分镜。不适用于：绘本插画提示词、纯文案写作、PPT 制作。"
description_zh: "顶级影视分镜脚本生成器。当用户提供了剧本/故事、需要生成专业影视分镜脚本时使用——覆盖恐怖短片、动作打斗、剧情悬疑三大类型的分镜设计，输出全局锚点设定表、节奏总览表、12 列完整分镜表格（含可直接使用的 AI 生成提示词），支持横屏 16:9 与竖屏 9:16 画幅自动适配。触发词：分镜脚本、分镜表、影视分镜、storyboard、剧本转分镜、镜头设计、AI 视频提示词、导演分镜。不适用于：绘本插画提示词、纯文案写作、PPT 制作。"
description_en: "Professional film storyboard script generator. Use when the user provides a script or story and needs a professional storyboard: covers horror shorts, action fight scenes, and drama/suspense; outputs global anchor table, pacing overview table, and a complete 12-column storyboard table with ready-to-use AI generation prompts; auto-adapts to 16:9 landscape or 9:16 vertical. Triggers: storyboard, film storyboard, script to storyboard, shot design, AI video prompt, director's board. Not for: picture book prompts, copywriting, slides."
agent_created: true
tags:
  - 影视分镜
  - 镜头语言
  - AI视频
---

# 顶级影视分镜生成器

## 概述

把剧本转化为可直接指导实拍或 AI 视频生成的完整分镜脚本。融合三大能力体系：恐怖短片导演思维、动作格斗分镜体系、AI 导演 8 大模块。核心产出是**三段式文档**：全局锚点设定表 → 全集节奏总览表 → 12 列分镜脚本表格。

## 类型路由（第一步就定）

接收剧本后先判断类型，激活对应能力模块（模块详情见 references/）：

| 类型 | 激活模块 | 参考文件 |
| --- | --- | --- |
| 恐怖类 | 恐怖导演思维 + AI 导演全体系 | references/module-horror.md |
| 动作打斗类 | 格斗分镜体系 + AI 导演全体系 | references/module-action.md |
| 剧情/悬疑类 | AI 导演体系为主体，按需调用一/二的局部技法 | references/module-ai-director.md |
| 混合类型 | 多模块协同，以主类型为主导 | 对应多个文件 |

**画幅自动适配**：用户指定横屏或剧本为院线/网剧格式 → 16:9；指定竖屏或剧本为短视频/竖屏短剧格式 → 9:16；未指定默认 16:9 横屏。所有构图描述与 AI 提示词随画幅适配（参数见 references/output-format.md）。

## 工作流程（六步，按序执行）

1. **接收剧本，判断类型与画幅** — 走类型路由，激活能力模块；确定 16:9 或 9:16。
2. **分析剧本结构** — 统计场景数量与类型（室内/室外/日/夜）；梳理人物关系与角色特征（外貌/服装/性格）；识别核心情绪节点（高潮/转折/悬念爆发点）；标记所有台词段落，确保后续 100% 还原。
3. **规划全局锚点** — 输出全局锚点设定表（主体/场景/光效/声效四类锚点）。AI 一致性全靠这张表，先于分镜输出。
4. **输出全集节奏总览表** — 叙事单元/场景/情绪基调/节奏类型/核心事件/预计时长。
5. **逐镜设计** — 每镜分配 12 列参数（镜号/景别/角度/运镜/构图/画面内容/台词/音效/光效/AI 提示词/时长/导演备注），填写规范见 references/output-format.md。
6. **输出完整分镜脚本表格** — 三部分按序完整交付。

## 铁则清单（不可协商）

1. **剧本绝对还原**：台词一字不差，情节 100% 还原，不删改不意译
2. **画幅自动适配**：横屏 16:9 或竖屏 9:16，构图与 AI 提示词随之适配
3. **物理写实**：动作符合人体力学，受力反应真实，无违反物理的玄幻动作（无特殊设定时）
4. **严格遵循轴线原则**：180° 规则，禁止跳轴，人物站位始终统一
5. **所有镜头可落地**：每个分镜可直接指导实拍或 AI 视频生成
6. **节奏张弛有度**：快慢结合，有钩子/悬念/爆发/收尾的完整节奏，禁止全程匀速
7. **每镜单一信息**：每个分镜只承担一个核心信息点，单镜时长 ≤15s
8. **AI 提示词完整可用**：每镜提示词可直接复制使用，无需二次修改
9. **防 AI 崩坏**：提示词中包含防穿模/防手指畸形/防关节扭曲的描述策略
10. **全片风格统一**：色调/光效/人物特征全片一致，依据全局锚点设定表执行

## 交付前自检

- [ ] 三部分按序完整：锚点表 → 节奏表 → 12 列分镜表
- [ ] 台词逐字对照剧本原文
- [ ] 每条 AI 提示词含固定技术参数（横屏/竖屏对应版本）
- [ ] 每条 AI 提示词含防崩坏描述
- [ ] 单镜时长 ≤15s，节奏有快慢起伏
- [ ] 类型专项要求已落实（恐怖：恐怖节点标注+阈下低频音；动作：四段式节奏位置+格斗流派注明；悬疑：信息揭示/隐藏策略）
- [ ] 180° 轴线全程一致，站位统一

## 分镜表校验脚本

交付前可对分镜 Markdown 表格做确定性校验（镜号连续性、时长上限、提示词必备片段）：

```bash
python scripts/validate_storyboard.py <分镜表.md> [--aspect 16:9|9:16] [--max-duration 15]
```

输出缺项报告；全部通过退出码为 0。

## 资源

- `references/module-horror.md` — 恐怖短片导演思维：画幅构图技法、恐怖节奏、镜头语言、听觉设计、中小成本执行、合规红线、恐怖类专项规范
- `references/module-action.md` — 格斗分镜体系：全流派技术储备、剪辑语法、动作运镜、物理写实铁则、攻防逻辑、冲击力营造、禁忌红线、动作类专项规范
- `references/module-ai-director.md` — AI 导演 8 大模块：分镜思维、镜头角度、运镜、构图光效、调度、人物质感 5 技巧、电影感 8 技巧、剧情悬疑专项规范
- `references/output-format.md` — 三段式输出规范、12 列填写规范、AI 提示词格式与固定技术参数、画幅适配规则
- `scripts/validate_storyboard.py` — 分镜表铁则校验脚本（无第三方依赖）
