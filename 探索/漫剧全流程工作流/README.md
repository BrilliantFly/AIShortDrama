# 漫剧全流程工作流 · 节点化重构

## 为什么重做

现状：用 drama 工作流生产的漫剧**运镜太乱、效果不好、一直返工**。

根因不是某个提示词写得差，是**结构问题**：
- drama 把运镜逻辑散在 `storyboard`（诊断段）和 `video-prompts`（运镜描述）两处，
  没有单一权威方案，两处各写各的必然打架；
- 运镜没有独立门禁——`check_camera_craft` 是后加在项目侧的，drama 流程本身不查；
- 想换个运镜 skill，得改散落在多个文件里的规则，牵一发动全身。

另外，网络上有不少更好的单点 skill（如 `导演运镜与机位构图` 的情绪→六维映射、
`universal-film-storyboarding` 的连续性规则），但没法直接插进 drama。

## 解决思路

```
槽位（slot）固定  →  实现（implementation）可换  →  注册表一处切换  →  门禁自动验
```

- **18 个节点（N00–N17，N17 为旁支）**覆盖电影全部要素（叙事根基/表演动作/镜头语言/视听剪辑/声音/落地连续/元层）
- **运镜从分镜中拆出**，成为独立槽位 N07，唯一权威运镜方案写入 `分镜.md` 的 L1 四字段（不另建文件）
- **三套运镜实现**可热切换：director-camera（默认）/ drama-camera / universal-camera
- **产物按实现隔离**：novelist 和 drama 的 `故事设定.md` 各放各的目录，互不覆盖、可比对、可回滚
- **门禁跟槽位走**：换实现后自动跑同一套门禁

## 目录结构

```
漫剧全流程工作流/
├─ SKILL.md                    ← agent 加载入口
├─ registry.json               ← 注册表（切换就改这里）
├─ README.md                   ← 本文件
├─ 电影要素覆盖矩阵.md          ← 要素→节点→实现→门禁，含缺口清单
├─ 节点契约/
│  ├─ 00-契约规范.md            ← 硬规则
│  ├─ 04-叙事节奏.md
│  ├─ 05-表演动作.md
│  ├─ 06-提示词.md
│  └─ 07-声音设计.md
├─ implementations/
│  └─ camera/
│     ├─ director-camera/manifest.json
│     ├─ drama-camera/manifest.json
│     └─ universal-camera/manifest.json
├─ SKILLS/                     ← 16 个要素 skill（00 项目路由 → 15 审片验收）
│                                 06 分镜骨架建主干，07–11 在同一份分镜.md 逐层补字段
│                                 字段契约.md = 逐层补的宪法；check_*.py 门禁 + 回归测试
│  ├─ check_action_budget.py / action_budget_tests.py
│  ├─ check_sound_layers.py / sound_layers_tests.py
│  ├─ check_aesthetic.py / aesthetic_tests.py
│  └─ check_lighting.py / lighting_tests.py
├─ tools/orchestrator.py       ← 调度器
└─ 参考SKILLS/                 ← 10 份参考 skill 原件（22M，不动）
```

## 快速开始

```bash
# 本节命令均在仓库根目录（AIShortDrama/）执行
cd 探索/漫剧全流程工作流

python tools/orchestrator.py --validate       # 校验装配
python tools/orchestrator.py --list           # 看节点与实现
python tools/orchestrator.py --workspace "../5_漫剧/<项目>"  # 初始化产物骨架
python tools/orchestrator.py --plan --workspace "../5_漫剧/<项目>"
python tools/orchestrator.py --use N07 universal-camera --workspace "../5_漫剧/<项目>"
python tools/orchestrator.py --resolve N07 --workspace "../5_漫剧/<项目>"
python tools/orchestrator.py --gate n2
```

质量链的电影感门禁（新项目 opt-in，老项目自动 SKIP）：

```bash
# 本节命令在仓库根目录（AIShortDrama/）执行
cd 1_AI漫剧全流程解决方案/1_FL2V-全流程解决方案/AI漫剧全流程自动化方案/h3_lint
# N08 动作预警/预算 + N12 声音四层/J-L-cut（读分镜的 - 表演/- 声音 字段）
python run_quality_chain.py --stage n2 --project-root <项目> --film-fields --film-quality --expect-shots N
# N13 审美门禁（审片报告须显式回答审美四问）
python run_quality_chain.py --stage delivery --review-file <项目>/审片报告_成片.md
```

## 换实现的三种方式

1. **命令行**（推荐）：`--use N07 <实现名>`
2. **改注册表**：编辑 `registry.json` 对应节点的 `active` 字段
3. **改项目指针**：编辑 `<项目>/_工作流产物/_active.json`

三种方式等价，`--use` 会同时更新注册表和项目指针。

## 新增一个实现

1. 在对应槽位目录建 `implementations/<槽位>/<新实现>/manifest.json`
2. manifest 声明 `slot` 必须等于宿主槽位 ID，`io.reads/writes` 符合契约
3. 在 `registry.json` 该节点的 `candidates` 加一项
4. `--validate` 应为 0 错误 0 警告
5. `--use <节点> <新实现>` 即可切换

## 当前状态

- 18 个节点全部装配完成（N00–N17，N17 为旁支），`--validate` 零错误零警告
- 运镜三实现全部可用，切换/回切/产物隔离/非法拒绝均验证通过
- N07 双门禁接 `check_camera_craft.py` + `check_camera_landing.py`
- P0（运镜乱）✅ / P1（动作预警预算 `check_action_budget`、声音四层 `check_sound_layers`）✅ /
  P2（审美四问 `check_aesthetic`）✅ + P3（L3 光影 `check_lighting`，2026-12-04 新增）✅ —— 四道新门禁脚本均 opt-in；连同 N07 双门禁，`--film-quality` 共启用五道 N2 电影感门禁，实测东方不败能报出"音乐意图全 N/A"缺口
- 16 个要素 skill 全部落地（drama 12 skill 先拆后合 + 7 个参考 skill 彻底并入），
  见 `SKILLS/README.md` 的全景表与冲突裁决清单
- registry 18 节点（新增 N15 光影构图、N16 转场连续性、N17 对标拆解旁支），`--validate` 零错误零警告
- 门禁脚本位于本工作流的 `SKILLS/`：check_action_budget / check_sound_layers / check_aesthetic / check_lighting
  （各配 `*_tests.py` 回归，共 39 项全绿）；`check_aesthetic --require-evidence` 可把审美四问升级为"镜号+手法"证据门禁（opt-in）；
  registry 用 `skill_root:` 前缀解析，
  `run_quality_chain` 由仓库根动态定位，不在 h3_lint 留副本

## 产物位置

产物不写死在节点目录，而是落在**项目根**下：

```
<项目根>/_工作流产物/<N号-节点名>/<实现ID>/<产物文件>
```

测试项目示例：`../5_漫剧/_工作流测试项目/`（相对工作流根；等价仓库根 `5_漫剧/_工作流测试项目/`）
