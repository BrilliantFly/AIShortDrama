# 插入镜出片调整方案 · fl2v vs r2v 双路线对照

> 生成日期：2026-11-30
> 依据：`01-fl2v/`（2 张现役卡 + 5 个脚本）、`02-r2v/`（4 张现役卡 + 1 个脚本）、
> 两套装配器（`csv_to_timeline.py`）与两套门禁链（`h3_lint/run_quality_chain.py`）**实测核对**
> 触发问题：上一轮给东方不败出了「S003B 手部特写插入镜」方案，
> 但当时只覆盖了 **fl2v 路线**。r2v 路线走一遍后发现**装配器会静默吞掉插入镜**，
> 且 r2v 侧原本**完全没有站位契约门禁**——插入镜换机位正是最需要它的场景。

---

## 一、结论先行

| 问题 | 结论 |
|---|---|
| **fl2v 是不是缺少二采精修？** | **是，之前确实缺。** 现已补 `H3-通用02-二采精修-refine-fl2v-12step-960x544.json`（本次新增）。<br>但补的这张**不是"高清档"**——它同分辨率 960×544 重绘细节，不放大。 |
| **插入镜能不能在 r2v 走？** | **原本不能**（插入镜内容被母镜静默覆盖）。本次已修，现两条路线都能走插入镜。 |
| **r2v 侧站位门禁？** | **原本完全没有**（无 `blocking.py`、无 `check_blocking.py`、CSV 模板无 `blocking` 列）。本次已移植。 |

一句话：**fl2v 缺的是"二采精修这一档"，r2v 缺的是"插入镜能活下来的那一档"**——
两边缺的不是同一个东西，但都是"看着能跑、实际会静默出错"的那类缺口。

---

## 二、fl2v 缺二采精修：缺的是什么，补上后边界在哪

### 2.1 缺的事实（核对 `01-fl2v/` 目录）

| 项 | r2v 侧 | fl2v 侧（补之前） |
|---|---|---|
| 二采精修卡 | `H3-通用03-二采精修-refine-25step-1344x768.json` | **无** |
| `MiniMaxH3DirectorRefine` 节点 | 有（mode/upscale_method/sampler/passes/seed_mode…） | **无** |
| `BasicScheduler` 节点 | 有（beta / 3 步 / denoise 0.2） | **无** |
| Director 的 `refine` 输入口 | 有（`MMX_DIR_REFINE` 类型） | **无** |

补之前 fl2v 只有 `通用00` 一张卡，出片链路是**单采到底**——
细节不满意时**没有任何加档手段**，只能改 prompt 重跑一采。

### 2.2 补的这张卡长什么样

`H3-通用02-二采精修-refine-fl2v-12step-960x544.json`（14 节点 / 15 连线）：

```
UNETLoader ──┬─────────────────────────→ Director.model
              ├→ BasicScheduler(beta,3,0.2) → Refine.sigmas
              └→ Refine.refine_model
Refine(mode=refine, mp=0.5, 960×544) ──→ Director.refine
```

**API 层已实测核对**（转 `/prompt` 格式后 refine 链完整保留）：

| 字段 | 取值 |
|---|---|
| `Director.refine` | `['12', 0]` ✅ |
| `Refine.refine_model` | `['1', 0]` ✅ |
| `Refine.sigmas` | `['13', 0]` ✅ |
| `Refine.mode` | `refine`（**不放大**） |
| `Refine.width/height` | `960 / 544` |
| `Refine.megapixels` | `0.5` |
| `BasicScheduler` | `beta / 3 步 / denoise 0.2` |

GUI 结构也做了**双向一致性校验**（每条 link 的 `target_slot` ↔ 目标节点 `inputs` 槽位 ↔ 源节点 `outputs.links` 登记），
避免"看起来接上了、实际连错槽"这类静默错误。

### 2.3 ⚠️ 补的这张卡与 r2v 通用03 **不是一回事**

| 项 | **fl2v 通用01**（新） | r2v 通用03 |
|---|---|---|
| refine mode | `refine`（**锁定，不放大**） | `refine`（可切 `upscale`） |
| 输出尺寸 | **锁死 960×544** | 1344×768（可 upscale 到 2 MP） |
| megapixels | 0.5 | 2 |
| 一采档位 | 通用00（12 步 / 960×544） | 通用02（25 步 / 1344×768） |
| 解决什么 | **"细节差一口气"** | **"分辨率不够 + 细节差"** |

**为什么 fl2v 这张卡禁止改成 upscale**：
fl2v 的身份**完全靠首帧像素级锁定**，而实测结论是
「首帧像素锁仅在 960×544 有效，25 步/1344 与 12 步/1344 均锁不住身份」。
一旦 upscale → 首帧 conditioning 失效 → **为了多几个像素丢掉整个立身之本**。
所以 fl2v 的二采只能同分辨率重绘。

**未实测风险（必须写明）**：
二采本质是**重绘**（denoise 0.2），**可能削弱首帧像素锁带来的身份一致性**。
这一条**没有实测数据**——目录里没有跑过 fl2v refine 的实跑记录。

> **建议**：只对**关键镜头**用（耗时 +70%），且**逐镜比对身份**后再决定是否进正式成片。
> 首帧脸/服装若在二采后漂移 → 说明 fl2v 与 refine 天然冲突 → 回通用00。
> **不要**为了"全套都有"而无脑全片跑 refine。

另：**二采不改善音频**——音频 latent 原样保留一采结果。对白镜仍以通用00 的 `Audio: reference` 为准。

---

## 三、插入镜在两条路线上的差异（核心）

插入镜 = 在母镜之间插一镜落点特写（如东方不败的 S003B 手部特写）。
它对装配器的额外要求只有一条：**镜号带字母后缀**（S003B），
且**不能与母镜撞名**。但正是这一条，r2v 侧踩了坑。

### 3.1 致命差异：r2v 侧插入镜会被母镜静默吞掉

r2v 装配器 `assemble_per_shot()` 原来用：

```python
sid_num = re.sub(r"\D", "", r["shot_id"]) or r["shot_id"]   # ← 字母后缀被抹掉
target = out_dir / f"SHOT-{sid_num.zfill(3)}.json"
```

实测：

| shot_id | r2v 补之前 | fl2v（已修） |
|---|---|---|
| `S003` | `SHOT-003.json` | `SHOT-003.json` |
| `S003B` | **`SHOT-003.json`** ❌ 与母镜同名 | `SHOT-003B.json` ✅ |
| `S006B` | **`SHOT-006.json`** ❌ | `SHOT-006B.json` ✅ |

**后果**：插入镜的 per-shot 工作流**直接覆盖母镜的文件**——
母镜内容丢失、插入镜内容变成母镜，且**全程无任何报错**。
再叠加 r2v 装配器 preflight **原本也没有安全化镜号去重**（只有 `shot_id` 字符串去重），
`S003` 与 `S003B` 两个不同字符串 → 查不出重复。

> 这类"文件覆盖型静默失败"比报错危险得多：
> 报错会停下来，覆盖不会——它会一路跑到成片才发现少了一镜。

### 3.2 已修（本次）

**r2v 侧**（`1_AI漫剧全流程解决方案/2_R2V-全流程解决方案/AI漫剧全流程自动化方案/`）：

1. `pipeline_common.py` 新增 `safe_shot_key()`——与 fl2v 侧**同规则**：
   数字补 3 位 + **保留字母后缀**（`S006B` / `S006-B` → `006B`）。
2. `csv_to_timeline.assemble_per_shot()` 改用 `safe_shot_key()`，
   插入镜产出 `SHOT-003B.json`，不再覆盖母镜。
3. `csv_to_timeline.preflight()` 新增**安全化镜号去重**：
   `S006B` 与 `S006-B` 会生成同一文件 → 体检直接报 ERROR。

**反向验证（真数据，不是推演）**：

| 验证 | 期望 | 实测 |
|---|---|---|
| `S006B` + `S006-B` 共存 | 报镜号撞名 | ✅ 报「安全化镜号 006B 与前面镜重复」 |
| `S006` + `S006B` 共存 | **不**误报 | ✅ 未误报 |
| 修后命名 `S003B` | 产出 `SHOT-003B.json` | ✅ |

### 3.3 站位契约门禁：r2v 侧原本**整套没有**

插入镜换机位 → 左右**合法互换** → 这正是站位契约要管的场景。
而 r2v 侧核对结果：

| 项 | fl2v 侧 | r2v 侧（补之前） |
|---|---|---|
| `blocking.py`（契约解析模块，1016 行） | 有 | **无** |
| `h3_lint/check_blocking.py`（门禁，272 行） | 有（CSV④ 阶段） | **无** |
| CSV 模板 `blocking` 列 | 有 | **无**（19 列） |
| 装配器 preflight 站位体检 | 有 | **无**（`anchor` 出现 0 次） |
| `run_quality_chain` 站位阶段 | 有（CSV④） | **无** |

即：r2v 路线下，"站位经常不对"这个老问题**在出片链路上没有任何拦截**——
分镜里写错左右、插入镜换机位没同步 anchor，全部照跑。

**已移植（本次）**：

- `blocking.py` + `h3_lint/check_blocking.py` → r2v 侧（两文件与 fl2v 侧 **MD5 一致**）
- CSV 模板补 `blocking` 列（19 → 20 列，位置对齐 fl2v：`detailed_description` 之后）
- 装配器 `build_prompt()`：把 `blocking:` 坐标写进段 prompt
  （r2v 语义与像素双约束 → 让两侧同源，避免"文字说左、画面在右"）
- 装配器 `preflight()`：接入站位体检
  （格式错 / 缺契约 / 跨镜跳变 / 多→单切镜继承 / 单人物镜缺 anchor）
- `run_quality_chain` 新增 **CSV④ 站位契约** 阶段

**反向验证（真数据，东方不败 5 镜 shotlist.csv）**：

| 验证 | 期望 | 实测 |
|---|---|---|
| 原数据 | PASS | ✅ PASS（5 镜契约齐、无跨镜跳变） |
| 造错① S003 左右对调 | FAIL | ✅ FAIL 1 项 |
| 造错② S003 删 anchor | FAIL | ✅ FAIL 1 项 |
| 造错③ blocking 格式错 | FAIL | ✅ FAIL 1 项 |
| 正解 S003B（左右互换 + anchor 不变 + angle PROFILE） | **PASS** | ✅ PASS |

> 正解的 blocking 写法（**必须带 `frame` 关键字**，否则解析不出来）：
> ```
> <Subject 1> frame RIGHT foreground facing LEFT anchor BROKEN_ROCK_A angle PROFILE;
> <Subject 2> frame LEFT midground facing RIGHT anchor BROKEN_ROCK_B angle PROFILE
> ```

### 3.4 两条路线对照总表

| 维度 | fl2v | r2v |
|---|---|---|
| refs 契约 | **只有 index0 首帧**（4 槽语义在 fl2v 无效，带身份板会复制人） | **四槽**：首帧 + 角色板 + 场景板 + 服装对 |
| 首帧字段 | `genImage.imageFile` 写**相对 input 的全路径** | `refs[0]` + `frame_key` |
| 插入镜镜号 | `safe_shot_key` 已修 ✅ | **本次已修** ✅ |
| 镜号撞名体检 | 有（`seen_keys`） | **本次已补** ✅ |
| 站位契约门禁 | 有（CSV④） | **本次已移植** ✅ |
| SOLO/OTS 镜型豁免 | 有（`check_castset_slot.py`） | 有（两版 **MD5 一致**） |
| 景别/特写落点门禁 | `check_camera_craft.py`（含缺特写落点） | `check_shot_size_ladder.py`（含缺特写落点 + `--allow-single-size` 降级） |
| 运镜多样性门禁 | `check_camera_craft` 检查 | **不检查**（r2v 节奏靠景别不靠运镜——按 r2v 规则不移植） |
| 二采精修 | **本次已补**（同分辨率，不放大） | 有（可 upscale） |
| 对白音频 | `refAudios` 恒空，台词靠 prompt 逐字驱动 | `refAudios` 挂音色样本 + `Audio: reference` |

---

## 四、插入镜落地清单（两条路线通用）

### 4.1 分镜层（`分镜.md` / `视频提示词.md`）

| # | 动作 | 注意 |
|---|---|---|
| 1 | 镜号用**字母后缀**（S003B = 插在 S003 之后） | 行业惯例；门禁靠它区分插入镜与普通镜 |
| 2 | 镜型标 **`SOLO`** | 特写豁免"全身露脚"硬约束的唯一开关；标 DUO 会被拦 |
| 3 | 运镜写**固定机位** | 以浅景深与手部动作代替运镜 |
| 4 | `anchor` **不变**，`angle` 换 `PROFILE` | 人物相对场景的位置没动；换机位 → 左右合法互换 |
| 5 | 提示词含**焦点转移句** | `The focus shifts from ... to ...` |
| 6 | 时长落 **17n 网格** | 51 帧 = 2.125s |

### 4.2 CSV 层（`shotlist.csv`）

| # | 动作 | fl2v | r2v |
|---|---|---|---|
| 7 | `subject_definitions` **重写** | 改成特写构图（剑锋与两指充满画面），**不能复制母镜**——母镜说的是"全身从鞋底入镜" | 同 |
| 8 | `retention_analysis` 重写 | 改成袖口/剑刃/指尖的保留声明 | 同 |
| 9 | `ref_voice` **清空** / `audio_tag=none` | 特写镜无台词 | 同 |
| 10 | `blocking` 列 | 写全契约（含 `frame` 关键字） | 同（**本次才补上这一列**） |
| 11 | `frame_key` | 指向插入镜**自己的**首帧 | 同 |
| 12 | `ref_role_sheet` / `ref_scene_plate` / `ref_costume_pair` | **留空**（fl2v 只吃首帧，带了会复制人） | **照常填**（r2v 靠语义保身份） |

### 4.3 首帧层

插入镜首帧**必须单独出图**（构图与母镜不同：母镜是全身，插入镜是特写）。
东方不败的 `SHOT-DFBZJ-003B.png` 待出图验证。

### 4.4 出片层

| 路线 | 装配命令 |
|---|---|
| fl2v | `csv_to_timeline.py --csv ... --per-shot` → `render_submit.py --shots-dir ... --shots 003B` |
| r2v | 同左（本次修好后插入镜不再被覆盖） |

---

## 五、本次改动清单

### 5.1 代码

| 文件 | 改动 |
|---|---|
| `1_AI漫剧全流程解决方案/2_R2V-全流程解决方案/.../pipeline_common.py` | 新增 `safe_shot_key()`（保留字母后缀，与 fl2v 同规则） |
| `1_AI漫剧全流程解决方案/2_R2V-全流程解决方案/.../csv_to_timeline.py` | ① `assemble_per_shot` 用 `safe_shot_key`（插入镜不再被覆盖）② `preflight` 加安全化镜号去重 ③ 接入站位契约门禁 ④ `build_prompt` 注入 `blocking:` ⑤ `BLOCKING_COLUMN` 常量 |
| `1_AI漫剧全流程解决方案/2_R2V-全流程解决方案/.../blocking.py` | **新增**（从 fl2v 侧移植，MD5 一致，1016 行，两路线共用的纯解析模块） |
| `1_AI漫剧全流程解决方案/2_R2V-全流程解决方案/.../h3_lint/check_blocking.py` | **新增**（从 fl2v 侧移植，MD5 一致） |
| `1_AI漫剧全流程解决方案/2_R2V-全流程解决方案/.../h3_lint/run_quality_chain.py` | 新增 **CSV④ 站位契约** 阶段 |
| `1_AI漫剧全流程解决方案/2_R2V-全流程解决方案/.../shotlist_vibe_template.csv` | 补 `blocking` 列（19 → 20） |
| `2_工作流/.../01-fl2v/H3-通用02-二采精修-refine-fl2v-12step-960x544.json` | **新增卡**（14 节点 / 15 连线，refine 链 + 说明便签） |
| `1_AI漫剧全流程解决方案/1_FL2V-全流程解决方案/.../工作流底座/01-fl2v/` | 同步新卡（MD5 一致） |

### 5.2 文档

| 文件 | 改动 |
|---|---|
| `2_工作流/.../01-fl2v/README.md` | 补通用01 二采精修卡；补"fl2v 有二采但不是高清档"的推论第 5 条 |
| 本文 | 插入镜双路线对照 |

---

## 六、验证记录

| 项 | 结果 |
|---|---|
| r2v 编译（5 个改动文件） | ✅ 通过 |
| r2v `optimization_regression_tests.py` | ✅ **13/13** |
| r2v `shot_size_ladder_tests.py` | ✅ **17/17** |
| r2v `h3_regression_tests.py` | ✅ PASS |
| r2v 装配器 `--check-only`（东方不败真数据） | ✅ **0 错误 / 1 提醒**（提醒是 ComfyUI 未探测到，与本次改动无关） |
| 站位门禁 · 原数据 | ✅ PASS |
| 站位门禁 · 造错 ×3 | ✅ 全 FAIL |
| 站位门禁 · 正解（插入镜换机位） | ✅ PASS |
| 镜号 · 撞名检测 | ✅ 报 ERROR |
| 镜号 · 母镜+插入镜共存 | ✅ 未误报 |
| fl2v 新卡 · API 层 refine 链 | ✅ 完整保留 |
| fl2v 新卡 · GUI 结构双向一致性 | ✅ 全部通过 |
| fl2v 原卡（通用00） | ✅ 未受影响（refine=False，行为不变） |

**未验证 / 待人工**：
1. **fl2v 二采精修的身份一致性**——ComfyUI 本机不可达，二采后脸/服装是否漂移**无实测数据**。
2. **插入镜首帧出图**——`SHOT-DFBZJ-003B.png` 未出，效果待人工看。
3. **r2v 路线插入镜端到端出片**——装配层已修且验证，但未实跑渲染。

---

## 七、遗留与建议

1. **fl2v 二采精修先单镜试**：拿一个身份特征明显的单人镜跑通用01，比对二采前后脸部与服装。
   漂移明显 → 结论是"fl2v 与 refine 不兼容"，通用01 退回备查状态（README 已写明边界）。
2. **r2v 侧插入镜实跑一次**：目前只验证到装配层。建议用东方不败 S003B 走一遍 r2v 装配 + 渲染。
3. **门禁覆盖差异仍存在（有意）**：r2v 侧**没有** `check_camera_craft`（运镜多样性）。
   这是按 r2v 规则刻意不移植的——**不是漂移，不要补**。
   详见 `7_经验库/fl2v工作流优化经验库.md` §19《两套方案的规则不同源》。
4. **r2v 侧门禁仍有其他缺口**：`check_camera_landing.py` 两版 MD5 **不一致**，
   `check_prompt_content.py`、`check_segment_length.py` 等多个文件两版也不一致，
   且 r2v 侧无 `check_fl2v_timeline.py`（该脚本本就是 fl2v 专属，合理）。
   本次只补了与**插入镜直接相关**的部分；其余差异需另开一轮逐项核对。
