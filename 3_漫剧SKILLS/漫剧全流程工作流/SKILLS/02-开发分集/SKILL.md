---
name: develop
description: 把小说/梗概/系列笔记发展成可追溯的改编方案——导演阐述、故事引擎、分集地图、节奏契约、题材分支配方。用户提出"开发短剧/做故事设定/分集规划/导演阐述/定画风/这个点子怎么写"时使用；已有单集剧本可直接进写作，不强制补开发文件。
source_skill: 参考SKILLS/drama-skills-main/drama-skills-main/skills/short-drama-develop
merged_from: drama develop + chinese-novelist(外部候选) + film-storyboard-generator(类型/恐怖节奏) + director-storyboard(题材词库) + professional(大师模式署名)
cinema_element: 主题立意 / 叙事节奏 / 伏笔预警
---

# S02 · 开发与分集地图

> 从 drama `short-drama-develop` 拆出。这是**可替换槽位**：`drama-develop`（默认）与 `chinese-novelist`（长线伏笔更强，原件不动画）两候选。
> 切换：`orchestrator.py --use N02 chinese-novelist`。

## 输入 / 输出

- 读：`原著分析.md`（可选）
- 写：`故事设定.md`、`分集地图.md`、节奏契约（`creator_authority.rhythm_profile`）
- 门禁：无（节奏档案由 `00-项目路由` 的 set-authority 校验）

## 每次执行（drama 原版）

1. 锁定创作者契约（制作形态/画风/集数/时长）
2. 探索真正不同的方向
3. 建立故事引擎（人物冲突与系列运动）
4. 把系列运动落到分集（分集地图、集间交接）
5. 做所有者检查并交接

## 节奏契约

按制作形态提出节奏数值，交创作者接受后写入档案（三步：提议→接受→set-authority）。下游 `04-节奏审计` 只按 `status=accepted` 核对。默认字段（drama episode-design）：
`first_hook_seconds=5`、`beat_interval_seconds_max=30`、`opposed_reversals_per_episode_min=1`、`end_on_peak=true`、`reprise_previous_last_beat=true`、`vo_share_max=0.3`、`target_avg_shot_seconds`（真人 2.5/漫剧 3.0）、`close_shot_share_min=0.45`。
提出时须对照：目标模型原生最短时长（平均镜长低于它须多镜容器或调高）；语速须声明 `format.pacing`（如 H3 约 4.1 字/秒），没声明时下游算不出秒数。
**权重裁决**：情绪曲线按题材/项目可选启用，不作全项目硬门槛（见 `11-转场连续性`）。

## 武指/打斗风格子包（★动作文法层，与视觉风格包正交）

子包管"打起来像"，五项取值：攻防密度/接触方式/镜头跟打法/剪辑率与变速点/禁用动作习惯。四个预置子包：
- `action-holdpose`（定格亮相·快切串势）
- `action-sangfu`（阳刚实打·一击一代价；**不用慢镜**，重击靠声音、身体位移与器械余态）
- `action-flywire`（威亚飘逸·大俯仰）
- `action-weapontalk`（见招拆招·器械对话）

五项取值逐字进下游：攻防密度/接触方式 → 分镜"唯一动作"与"视觉依据"；镜头跟打法 → 运镜（L1）；剪辑率与变速点 → 剪辑单 `- 后期：` 行；禁用习惯 → 审查核对项。这是"一个要素贯穿分镜/剪辑/审查三层"的典型。

## 视觉风格包

20 个预置包按五要素（色盘/光线/景别构图/质感/场景母题），翻译成可执行的可见风格要素包，供 `05-视觉资产` 与 `09-光影构图` 逐字引用。

## 并入方法

### 题材分支配方（film-storyboard-generator 三类型路由）
按题材激活后续能力模块：恐怖（3 秒钩子、每 15 秒恐怖节点、听觉恐怖五维）、动作（四段式节奏、蓄力预警）、剧情悬疑（AI 导演体系）。这是"分镜阶段按类型激活不同模块"的机制，写到 `故事设定.md` 的题材分支里，供 `06-分镜骨架` 消费。

### 题材关键词库（director-storyboard）
用题材关键词库锁定视觉基调方向，参数化描述（不写死 Hex）。

### 大师模式借用署名（professional-storyboard）
借用的大师模式要署名并说明取其核心技法，且**不得在同一场叠两种大师模式**（除非该场本身转换类型或权力关系）。写进导演阐述。

## 伏笔账本（可选强化）

drama 原版开发弱于长线伏笔。需要时切 `--use N02 chinese-novelist`，其伏笔账本更完整；两套产物按实现隔离（`_工作流产物/N02-开发分集/drama-develop/` 与 `/chinese-novelist/`），互不覆盖。

## 边界

已有单集剧本时可直接进 `03-剧本创作`/`05-视觉资产`，不强制补开发文件。不为补齐流水线伪造上游。

## 合并来源索引

| 来源 | 并入内容 |
|---|---|
| drama develop | 五步执行、故事引擎、分集地图、节奏契约 |
| film-storyboard-generator | 三类型路由与题材分支配方 |
| director-storyboard | 题材关键词库、参数化视觉基调 |
| professional-storyboard | 大师模式署名、不得叠两种 |
| chinese-novelist | 伏笔账本（外部候选，原件不动） |
