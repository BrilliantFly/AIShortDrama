# SKILLS · 要素化 skill 流水线

> 全流水线重排后的真正 skill 都在这里。**每个 skill 只负责一个电影要素**，
> 从原著分析到审片，按分镜流程串成一条链。
>
> 核心纪律见 [`字段契约.md`](字段契约.md)：**全流水线只有一份 `分镜.md`**。
> 骨架层建骨架，五个要素层在同一份文件上逐镜补自己的字段，后一层读前一层做依据。

## 一、流水线全景

```
00 项目路由 ── 编排入口，不做创作
   │
   ├─ 上游（各自产物文档）
   │   01 原著分析 → 02 开发分集 → 03 剧本创作 → 04 节奏审计 → 05 视觉资产
   │
   ├─ 主干（同一份 分镜.md，逐层补）
   │   06 分镜骨架（建 L0）
   │      └─ 07 运镜设计（补 L1）→ 08 表演动作（L2）→ 09 光影构图（L3）
   │         → 10 声音设计（L4）→ 11 转场连续性（L5）
   │
   └─ 下游（消费补完的分镜）
       12 视频提示词 → 13 媒体生产 → 14 剪辑成片 → 15 审片验收

   ＋ 16 对标拆解（旁支 · 随时可跑，不阻塞主干）
```

## 二、17 个 skill 一览

> 16 是旁支节点（registry N17，phase=optional）：拆解对标成片或反推自家成片，
> 产出实测数据与手法清单交 02/03/06 参考，不产出主干五文档。

| 目录 | skill | 负责要素 | 写什么 | 门禁 |
|---|---|---|---|---|
| `00-项目路由` | drama-router | 制作管理 | 项目骨架/决策档案 | — |
| `01-原著分析` | novel-analyze | 剧本结构/改编价值 | 原著分析.md | — |
| `02-开发分集` | develop | 主题/节奏/伏笔 | 故事设定/分集地图 | — |
| `03-剧本创作` | write | 剧本结构/人物弧光/对白 | 剧本.md | check_prompt_content |
| `04-节奏审计` | rhythm-audit | 叙事节奏/情绪曲线/留白 | 节奏审计.md | check_n2_skills |
| `05-视觉资产` | assets | 美术服化道/身份锚/场景锚 | 视觉设定/图片提示词 | 出图后门 C0/C9/C10-b/C11（文本阶段无硬门；castset_slot 属 N09） |
| `06-分镜骨架` | storyboard-skeleton | 景别/连续性/轴线/镜头功能 | 分镜.md L0 | check_n2_film_fields + storyboard_lint |
| `07-运镜设计` | camera-design | 运镜语法/机位六维 | 分镜.md L1 | check_camera_craft + check_camera_landing |
| `08-表演动作` | performance-design | 表演/动作预警/动作预算 | 分镜.md L2 | check_action_budget |
| `09-光影构图` | lighting-composition | 光影/构图/色彩情绪 | 分镜.md L3 | 审片层验收 |
| `10-声音设计` | sound-design | 声音四层/J·L-cut | 分镜.md L4 | check_sound_layers |
| `11-转场连续性` | transition-continuity | 转场/连续性/轴线/情绪能量 | 分镜.md L5 | check_n2_film_fields + C-to-C |
| `12-视频提示词` | video-prompts | 提示词落地/站位/段长 | 视频提示词.md + shotlist.csv | check_prompt_content 等 |
| `13-媒体生产` | produce | 技术执行 | 媒体素材/ | --gate frames/assemble |
| `14-剪辑成片` | edit | 剪辑二度创作/转场/节奏（上半·N11）+ 成品精修后期链：qc_gate/音轨精修/烧字幕/交付终验（下半·N11A，2026-12-05 并入） | 剪辑单.md + 两版成片 + qc_report + 验收报告 | check_delivery_media(媒体规格) + delivery_qc 10项内容终验(FAIL阻断+复核备注)，两门禁互补 |
| `15-审片验收` | review | 情绪传递/审美验收 | 审片报告.md | check_review_report + check_aesthetic |
| `16-对标拆解` | benchmark-breakdown | 节奏实测/对标学习(旁支) | 对标拆解.md/差距表 | BRK-02 脱敏边界(硬边界) |

## 三、先拆后合做了什么

### 拆（drama 12 skill → 17 要素 skill）
drama 原版把运镜/表演/声音/转场/连续性全塞在 `short-drama-storyboard` 一个大 skill，
又散落到 `video-prompts`/`edit` 重写一遍。本流水线把每个要素拆成独立 skill、独立字段、独立门禁，
根治"同一镜头二三处真相、改这处忘那处"的返工根因。
`short-drama-breakdown`（对标拆解）不属生产主干，单列为旁支 `16-对标拆解`（N17）。

### 合（其余 7 skill 的合理点并入）
| 来源 skill | 主要并入 |
|---|---|
| ai-drama-director | 台词逐字保真、动作八节拍+蓄势预警、表情 2 项、三种安全机位、好莱坞运镜词库 |
| director-storyboard | 14 列、C-to-C 七项+删镜测试、7 剪接动机、Step1.5 全场色彩、情绪→镜头映射、6 参考库 |
| universal-film-storyboarding | 8 级景别、7 机位角度、9 运镜、180°/动作匹配/视线匹配可测定义 |
| film-storyboard-generator | 三类型路由、三类锚点表、节奏总览、12 列、恐怖听觉五维、动作四段式、铁则 10 条 |
| professional-storyboard | beat 三句话、floor plan、透视系统、群体调度、无声复述测试、手腕关节单独一遍 |
| tudou-shotlist-builder | 微节拍/微表情评分卡（带 trigger/skip）、情绪表演六模式、四边界策略、九宫格、密度判据、双提示词 |
| 导演运镜与机位构图 | 12 情绪×六维、收紧/松开/破水平、8 beat 配比、五决策、四查诊断、竖屏 9:16、11 构图工具 |

### 冲突裁决（合并时按此为准）
| 冲突 | 裁决 |
|---|---|
| 台词包装 | 取逐字保真，不取「」（沿用 drama 格式） |
| 微表情 | 只在①关系转折②近景可读③有隐藏情绪依据三条件齐时启用，否则跳过 |
| 画幅/时长 | 一律以 `short-drama.json` 项目声明为准，外部 skill 只给方法 |
| 色彩 Hex | 取占比一致性与 shift 机制，不取固定 Hex |
| 九宫格 | 强契约的可选预览，不替代 drama 镜头表 |
| 配乐归属 | 四层取前三层进 `声音` 字段，音乐意图走独立决策 |
| 情绪曲线 | 按题材/项目可选启用，不作全项目硬门槛 |

## 四、保留不动

- `vendor/参考SKILLS/chinese-novelist-skill-master`：原件不动，作为 N02 开发的外部候选。
- `vendor/参考SKILLS/`：所有原件保留，新 skill 是合并后的产物，不删原件。
- 门禁脚本（check_*.py）：是本工作流组成部分，仍在 `SKILLS/` 根目录。
- 各 skill 的 references/ 已按"精选复制＋全量指针"兼容到下游：细则文件复制进 `SKILLS/<目录>/references/`（带"复制自"来源头行），其余源 references 以指针保留在参考源——全量清单看各 SKILL.md 末尾"references 细节资产"节；源 skills 的 `agents/`（运行时子代理定义）不搬，本工作流编排由 tools/orchestrator.py 承担；源 skills 的 `scripts/`（工具脚本）不复制，保持参考源引用（registry `drama_root:` 前缀机制），避免共享依赖断链。

## 五、怎么用

调度器按 registry 的节点ID装配，skill 目录与节点ID一一对应：
```bash
python tools/orchestrator.py --list          # 看当前装配
python tools/orchestrator.py --plan          # 执行计划（含每节点产物落点）
python tools/orchestrator.py --validate      # 校验
python tools/orchestrator.py --use N02 chinese-novelist   # 切换可替换实现
python tools/orchestrator.py --gate n2       # 跑门禁
```

逐层补字段的手工/agent 执行顺序：读 `字段契约.md` → `06` 建骨架 → `07`~`11` 逐层补 → `12` 翻提示词。
每层只写自己认领的字段，发现别层问题只报告不改。
