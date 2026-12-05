---
name: 漫剧全流程工作流
description: 节点化、可热切换实现的漫剧/短剧全流程编排。把电影要素（叙事/表演动作/镜头语言/视听剪辑/声音/落地连续）拆成固定槽位，每个槽位可换实现（运镜、分镜、提示词等），切换只改注册表一个字段，产物按实现隔离，门禁自动验。用户说"用新工作流做漫剧""换个运镜方案""组装工作流""看节点清单""这个镜头运镜太乱要换方案"时用。核心目的：解决漫剧运镜乱、效果差、反复返工。
agent_created: true
---

# 漫剧全流程工作流

> 目标：把「电影级效果」拆成可替换的节点，让运镜等薄弱环节能单独升级，不再返工。

## 〇、一句话原理

**槽位是插座，实现是插头。**
换插头不改墙里的线；产物按插头分目录，切回来时旧的还在。

## 一、什么时候用这个工作流

- 开新漫剧/短剧项目，要按电影要素全流程走
- 现有镜头**运镜乱、效果差、反复返工** → 换 N07 运镜实现
- 想对比两个 skill 的产出（如 novelist vs drama 的故事设定）
- 要把某个能力（运镜/分镜/提示词）换成更好的实现

## 二、核心文件

| 文件 | 作用 |
|---|---|
| `registry.json` | **注册表**：18 个节点（N00–N17，N17 为旁支），每个节点的当前实现、候选实现、门禁 |
| `SKILL.md` | 本文件：主编排入口 |
| `tools/orchestrator.py` | 调度器：list / plan / use / resolve / workspace / validate / gate |
| `节点契约/00-契约规范.md` | 槽位/实现/产物隔离/门禁的硬规则 |
| `电影要素覆盖矩阵.md` | 每个电影要素归哪个节点、哪个实现、有无门禁 |
| `README.md` | 人类可读的使用说明 |
| `implementations/` | 可热切换的实现（运镜三套 + 内置契约） |
| `SKILLS/` | 本工作流自带的 3 道质量门禁 + 回归测试（P1/P2 补门禁） |
| `参考SKILLS/` | 10 份参考 skill 原件（不动） |

## 三、标准动作

```bash
# 以下命令在仓库根目录（AIShortDrama/）执行
cd 探索/漫剧全流程工作流

# 1. 看当前装配
python tools/orchestrator.py --list

# 2. 校验（实现存在、门禁存在、active 合法）
python tools/orchestrator.py --validate

# 3. 初始化项目的产物隔离骨架（一次）
python tools/orchestrator.py --workspace <项目根目录>

# 4. 生成执行计划
python tools/orchestrator.py --plan --workspace <项目根目录>

# 5. 换实现（如运镜太乱，换通用影视镜头语言）
python tools/orchestrator.py --use N07 universal-camera --workspace <项目根目录>

# 6. 下游解析当前生效产物
python tools/orchestrator.py --resolve N07 --workspace <项目根目录>

# 7. 跑门禁验收
python tools/orchestrator.py --gate n2
```

## 四、执行顺序（phase）

```
N00 路由 → N01 原著分析 → N02 开发 → N03 剧本 → N04 节奏审计
→ N05 视觉资产 → N06 分镜骨架（L0）
→ N07 运镜（L1）→ N08 表演（L2）→ N15 光影（L3）→ N12 声音（L4）→ N16 转场连续（L5）
→ N09 提示词+shotlist → N10 生产 → N11 剪辑 → N13 审片
N14 质量链横切全程；N17 对标拆解为旁支，不阻塞主干
```

**关键分工**：
- N06 只定**镜头骨架**（景别、轴线、连续性），运镜细节交 N07
- N07 把**唯一权威运镜方案**写进 `分镜.md` 的 L1 四字段（焦点/运镜意图/落点/纪律），N09 只消费不重写
- N08 管**人怎么动**，N07 管**相机怎么动**，两者在 N09 汇入提示词
- N12 管**声音四层 + J/L-cut**，产物交剪辑端兑现

这是解决"运镜乱"的结构关键——原来 drama 把运镜散在 N06 诊断段和 N09 提示词里，
两处各写各的，必然乱。

### 剧本 → 电影级分镜的决策树（统一入口）

```
剧本.md → N04：拆 beat，每 beat 输出【类型 + 情绪词 + 场景型 + 动作型】+ 一句话
  → N00 信号路由表（SKILLS/00-项目路由/SKILL.md §3）：按信号查规则，不让创作者翻 references
  → N06：beat类型 → L0 镜序骨架（揭示→插入镜、对峙→正反打、转折→唯一破格）
  → N07：情绪×六维 + 五决策 → L1 运镜（唯一权威表 07/references/01-情绪与镜头的对应.md）
  → N08：情绪词 → MICRO_BEATS 身体细节；动作型 → 双主语对招 → L2 表演
  → N15：场景型 → lighting 布光；beat类型=转折 才允许色板 shift → L3 光影
  → N12：L2 动作触点 → 拟音；对白逐字；配乐独立决策 → L4 声音
  → N16：beat 边界 → 剪接动机 + C-to-C → L5 转场
  → N09 提示词 → N10 生产 → N11 剪辑 → N13 审片
```

逐层字段读写契约见 `SKILLS/字段契约.md`（L2 读 L1 焦点、L3 读 L2 表演、L4 读 L2 动作触点）。
自动化程度：beat 类型/情绪词/景别机位/身体细节/场景布光可查表自动；
表演弧线/打斗招式/转场最终取舍/电影感终审仍需人工判断——这是有意的，不拿固定词表阻断交付。

## 五、可切换实现速查

| 槽位 | 默认 | 候选 | 换它解决什么 |
|---|---|---|---|
| N02 开发 | drama-develop | chinese-novelist | 长线伏笔 |
| N06 分镜 | drama-storyboard | director-storyboard / universal-storyboard | 连续性、14 列表 |
| **N07 运镜** | **director-camera** | drama-camera / universal-camera | **运镜乱、情绪平** |
| N09 提示词 | drama-video-prompts | film-prompt-6layer | 指令冲突、一团糊 |
| N11 剪辑 | drama-edit | director-edit | C-to-C 连续性 |

## 六、产物隔离

```
<项目根>/_工作流产物/
├─ _active.json                       ← 当前生效实现指针
├─ N02-开发与分集地图/
│  ├─ drama-develop/                  ← drama 的 故事设定.md
│  └─ chinese-novelist/               ← novelist 的 故事设定.md（互不覆盖）
├─ N07-运镜设计/
│  ├─ director-camera/
│  ├─ drama-camera/
│  └─ universal-camera/
└─ ...
```

下游用 `--resolve <节点ID>` 拿当前生效路径，**不写死实现名**。
切换可逆：旧产物原样保留，随时切回。

## 七、硬纪律

1. **槽位 ID / 输出契约建后不改** —— 改了下游全断（经验库 §37 静默失效）。
2. **实现必须声明 `slot` 等于宿主槽位** —— 防止误装。
3. **产物必须按实现隔离** —— 混放会互相覆盖、无法回滚。
4. **门禁跟槽位走，不跟实现走** —— 换实现后必须自动验收。
5. **合规门禁 ≠ 审美门禁** —— N14 查对不对，N13 查好不好看，两者都要。

## 八、质量门禁（P0/P1/P2 缺口已补）

| 优先级 | 缺口 | 门禁 | 开启方式 |
|---|---|---|---|
| P0 | 运镜乱、返工 | N07 拆独立节点 + `check_camera_craft`/`check_camera_landing` | 常开 |
| P1 | 动作预警/预算 | N08 `check_action_budget` | `--film-quality` |
| P1 | 声音四层/J-L-cut | N12 `check_sound_layers` | `--film-quality` |
| P2 | 审美门禁弱 | N13 `check_aesthetic`（审美四问；`--require-evidence` 升级为证据门禁） | `--review-file <报告.md>` |
| P3 | L3 光影无门禁 | N15 `check_lighting`（三字段+情绪/色板校验） | `--film-quality` |

**合规门禁 ≠ 审美门禁**：N14 查"对不对"，N13 查"好不好看"，两者都要跑。
action_budget / sound_layers / aesthetic / lighting 四道新门禁脚本默认 SKIP（老项目豁免），新项目显式开启；
连同 N07 双门禁，`--film-quality` 共启用五道 N2 电影感门禁；解析失败一律硬错误不可豁免。
映射表与评分卡以"可查表 + 审查判据"落地，不做成机械硬门（避免从"运镜乱"滑向"刷门禁"）。

剩余缺口见 `电影要素覆盖矩阵.md` 第二节：留白/节奏呼吸无独立门禁、叙事伏笔靠
`--use N02 chinese-novelist` 选型实现——均属可接受的开放项。
