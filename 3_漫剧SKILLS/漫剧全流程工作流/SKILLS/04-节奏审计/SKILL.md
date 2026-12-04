---
name: rhythm-audit
description: 对已写成的单集剧本做独立的注意力管理审计——beat 密度、情绪曲线、信息/留白配比、反转落点、台词时长。用户提出"检查节奏""情绪曲线平不平""哪里该留白""台词挤不挤""反转够不够"时使用；不写剧本、不改分镜，只出审计结论并路由回 owner。
source_skill: 节点契约/04-叙事节奏.md
cinema_element: 叙事节奏 / 情绪曲线 / 留白
---

# S04 · 叙事节奏审计

> drama 原流程把节奏契约写在 develop 里，但没有**独立审计节点**——
> 节奏问题往往到成片才发现。本 skill 把"注意力管理"变成可验收的独立产物。

## 输入 / 输出

- 读：`剧本.md`
- 写：`节奏审计.md`（下游 `07-运镜设计` 读它来配镜）
- 门禁：`gate_root:check_n2_skills.py`（每镜诊断段 + 情绪曲线检查）

## 审计五项

| 项 | 判据 | 不合格信号 |
|---|---|---|
| 1. beat 密度 | 每场 2–3 个 beat，超 4 个说明想说的太多 | 一场塞 5+ 个信息变化 |
| 2. 情绪曲线 | 全场必须有收紧/松开/破水平之一，不能同一情绪到底 | 全片一个调 |
| 3. 信息/留白 | 每场至少一处留白或反应镜，不是连续给信息 | 句句有台词、无反应 |
| 4. 反转落点 | 关键 beat 有预期建立→打破 | 反转无前置铺垫 |
| 5. 台词时长 | 单镜台词字数与镜时长匹配，不挤掉动作 | 15–27 字塞进 2 秒镜 |

## 输出格式

```markdown
## 节奏审计 · <集号>
- beat 清单：<beat1> / <beat2> / ...（每 beat 一个情绪词）
- 曲线走法：收紧 | 松开 | 破水平 —— <依据>
- 留白点：<镜号>（反应镜/无台词）
- 反转落点：<镜号>（预期建立于 <镜号>）
- 台词时长体检：<超长镜号列表 或 无>
- 结论：PASS / 待调整（列具体镜号）
```

## 合并来源

| 来源 | 合并内容 |
|---|---|
| drama `short-drama-develop` | 节奏契约的提出（本 skill 负责审计那一半） |
| `tudou-shotlist-builder` 的 `MICRO_BEATS` / `MINIMAX_H3_CINEMATIC_RHYTHM` | 微节拍与节奏工程（调研补充后细化） |
| `导演运镜` 的 8 种 beat × 镜头配比 | beat 类型与镜头密度的对应（供下游运镜参考） |

## 边界

只出审计结论，不改剧本。发现节奏问题只报告并路由回 `03-剧本创作`。

## 为何独立

develop 管改编方案，本 skill 管"已写成剧本后的可执行检查"。两者时点、判据、门禁都不同——
合并会让节奏问题继续推迟到成片暴露。

## references 细节资产

### 已复制（本地）

| 文件 | 内容 |
|---|---|
| MICRO_BEATS.md | tudou 微节拍表（合并来源 MICRO_BEATS） |
| MINIMAX_H3_CINEMATIC_RHYTHM.md | tudou H3 电影感节奏工程（合并来源 MINIMAX_H3_CINEMATIC_RHYTHM） |
| 02-剧情功能与镜头方案.md | 导演运镜与机位构图：拆 beat 方法与八种 beat × 镜头配比 |

### 未复制（见参考源）

- 参考SKILLS/tudou-shotlist-builder/reference/CAMERA_EMOTION.md
- 参考SKILLS/tudou-shotlist-builder/reference/HELL_GRIND_ADAPTATION.md
- 参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_ACTOR_DIALOGUE_CRAFT.md
- 参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_AUDIO_REFERENCE_BINDING.md
- 参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_BASE_EN.md
- 参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_CROSS_CLIP_EDIT_CONTINUITY.md
- 参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_DIRECTORIAL_NATURAL_LANGUAGE.md
- 参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_DUAL_PROMPT_CONTRACT.md
- 参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_EMOTION_PERFORMANCE.md
- 参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_FULL_REFERENCE_EN.md
- 参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_LONG_SCRIPT_UNITS.md
- 参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_MICRO_EXPRESSION.md
- 参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_PLATFORM_LIMITS.md
- 参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_ROUTING.md
- 参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_SCENE_GROUNDING_AND_RUNTIME.md
- 参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_SOURCE_COVERAGE.md
- 参考SKILLS/tudou-shotlist-builder/reference/MINIMAX_H3_TIMING_ENGINEERING.md
- 参考SKILLS/tudou-shotlist-builder/reference/PLAN_TYPES.md
- 参考SKILLS/tudou-shotlist-builder/reference/PROMPT_DENSITY.md
- 参考SKILLS/tudou-shotlist-builder/reference/PROMPT_PATTERNS.md
- 参考SKILLS/tudou-shotlist-builder/reference/SPATIAL_BLOCKING.md
- 参考SKILLS/tudou-shotlist-builder/reference/STORYBOARD_NINE_GRID.md
- 参考SKILLS/tudou-shotlist-builder/reference/STYLE_BLOCK.md
- 参考SKILLS/导演运镜与机位构图/references/01-情绪与镜头的对应.md
- 参考SKILLS/导演运镜与机位构图/references/03-景别机位与朝向.md
- 参考SKILLS/导演运镜与机位构图/references/04-运镜.md
- 参考SKILLS/导演运镜与机位构图/references/05-构图与画幅.md
- 参考SKILLS/导演运镜与机位构图/references/06-连续性与分镜.md
- 参考SKILLS/导演运镜与机位构图/references/07-提示词写法.md
- 参考SKILLS/导演运镜与机位构图/references/08-术语对照与索引.md
- 参考SKILLS/导演运镜与机位构图/references/09-附录-从成片反推机位.md
- 参考SKILLS/导演运镜与机位构图/references/10-一分钟机位口播模板.md
- 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-develop/references/episode-design.md（节奏契约字段出处，已复制到 `SKILLS/02-开发分集/references/`）
