# r2v 工作流优化经验库


> **定位**：**r2v（Reference to Video · 全参考 Ref2VA 路线）专属**经验库。
> 只收「只有走 r2v 才会遇到 / 只有 r2v 才有意义」的结论：物理四槽契约（`refs[0..3]` = 每镜帧 / 角色板 / 场景板 / 服装站位板）、`<Subject N>` + `shown in <Picture N>` 语义、`commonEnabled` 全局场景锁、r2v 认不住参考脸与 FaceRefine 边界、Ref2VA 官方六段式与官方符合性对齐（12 条门禁）等。
>
> **公共经验不在本库**：分镜与档位体系、静帧出图链、锁脸铁律、TTS 引擎与韵律、
> 剪辑交付、门禁链与质量编排 → 请查 **[公共经验库](工作流优化经验库.md)**。
> **官方原始参考**（唯一权威基准）→ [`官方参考/`](官方参考/)。
>
> > **与 fl2v 库规则不互通**：r2v 用官方 Ref2VA 语义，fl2v 用首帧像素锚语义。
>
> 维护约定：每条记录含【问题 / 根因 / 方案 / 状态 / 验证方式】；新增问题追加到对应章节末尾，
> 已解决的问题更新状态；未验证的方案标 `[待验证]`。

---

## 零、本库目录

| 章节 | 内容 | 来源 |
|---|---|---|
| 一 | 主库迁入章节（r2v 机制、实跑与身份漂移，原编号保持不变） | 公共库原 §2.3–§2.4、§第十五章、§第十六章、§第十八章、§27.6–§27.7、§28.1–§28.10、§34、§36 |
| 二 | 独立文档整合（r2v 专属文档全文） | 3 份独立文档 |
| 三 | r2v 专属速查铁律（本轮归纳） | 本库归纳 |
| 四 | ComfyUI 第三方仓库本地补丁（`<d>` 方言承重依赖 + 升级禁忌） | 本库归纳 |

---

## 一、主库迁入章节（原编号保持不变，便于与历史记录对照）

### 1.1 导演台机制：分段模式 / 全局场景锁 / 段长硬约束（原 §2.3–§2.4）

#### 2.3 r2v 分段模式下 global prompt 需 commonEnabled 才生效 `[已验证]`
- **问题**：想用全局"场景圣经/drama 锁定"统一所有镜头场景，写了 `global.prompt` 却无效。
- **根因**：`timelineMode=prompt_batch` 会把 editMode 强制为 `segment`；源码（gen_timeline.py）只有在 `global.commonEnabled=true` 时才执行 `concat_common_segment_prompt(global, segment)` 把全局提示词拼进每镜。
- **方案**：`tl["global"]["prompt"] = 场景圣经` + `tl["global"]["commonEnabled"] = True`，在 n7_submit.build_api 统一注入。
- **状态**：✅ 已验证（2026-11-20，003/008 HD 双镜对比：楼梯方位、窗框、桌椅、道具全对齐；旧版 001 暗色卡座、005 多余餐盘等漂移消失）。
- **验证方式**：新旧镜头中点抽帧并排对比图 `_scene_compare.png`。

#### 2.4 段长与台词时长的硬约束
- **规则**：对白段的段长必须 ≥ 台词朗读时长，否则音轨被截断；无对白镜可随便用 4 步加速，**对白镜必须 25step + 参考音色**（4 步会导致对白空白）。
- **状态**：✅ 已固化为规范（README 二节）。

### 1.2 N10 快出预览与办公室 source 档首跑（原 §第十五章、§第十六章）

#### 第十五章 N10 快出预览首次实跑：r2v 不锁首帧 + 道具特写放大（2026-11-22）

> 项目《同学会暗恋》EP001-G01；提交脚本 `生产线/N10快出预览.py`（--dry 预检 / --submit 提交，复用 render_submit 的 gui_to_api/wait/snapshot）；审片报告 `out/N10预览审片报告_20261122.md`。

##### 15.1 执行事实
- 整组一次提交 `dual_preview.json`（通用01 / r2v / 4step / 960×544 / 875帧 / 22帧接力），prompt_id `4c0e8c60…`，**耗时 12m16s**（远超手册 2–4min 估算：参考音色+875帧+接力叠加）。
- 产物 5 段 `minimax_seg_export/<ts>/seg_0000~0004.mp4`（6.58/5.67/10.63/8.50/7.08s，合计 38.46s）+ 1 整片。
- **整片只有 7.084s = seg4 尾段时长，码率 1.25Mbps 低于分段版 1.8–3.0Mbps**：这是 SaveVideo 归档版只落尾段的已知行为（1.2「产物成对，分段版优先」），**正片以 seg_*.mp4 为准，整片不可交付**。

##### 15.2 审片不通过（硬指标 2 项失败）
- ✅ 场景（夜走廊+暖黄门光+红消防柜）/ 站位（男左女右面对面全身露脚）/ 画风（2D 插画统一）/ 镜间衔接（Axis 锁定+接力无跳切）全过。
- ❌ **服装/身份锁定**：视频里男=深蓝毛衣+白内搭、女=深蓝/军绿大衣+黑靴，与方案 A 修好的起始帧（深灰西装+米白开衫绿裙）完全不符。
- ❌ **道具穿帮**：seg3/seg4 出现占画面 1/3 的巨型黄铜手电+巨手，从 0.85s 起全程存在，遮挡两人。

##### 15.3 根因（三层，md5+prompt 全文交叉验证）
1. **主因·r2v 只锁主体语义不锁首帧**：`task_type = r2v — 参考主体生视频`，`<Picture 1>` 是"0秒主体参考"**不是 i2v 首帧**。铁证：seg0 首帧已是深蓝毛衣，而 `input/frames/SHOT-EP001-001.png` md5=`d56e5e3a34d9` 与方案A合格图 `output/TXH/SHOT-EP001-001_00002_.png` **完全一致**——起始帧图对，视频第一帧没跟随。4step 参考遵循度低，把 `deep gray blazer/oatmeal cardigan` 抽象描述渲染成模型先验的"校园毛衣+大衣"。**结论：方案 A 修好的 CAST+SET 起始帧板在 r2v 下只影响构图，不锁服装**（对 13.7「构图层闭环」的适用边界限定）。
2. **次因·道具特写被放大**：seg4 prompt 写 `hand slipping into pocket` / `keychain passing between their hands`，4step 下"手+钥匙扣"被当前景主体放大成巨物。
3. **档位代价**：全局 `audioMode=generate` 但 3 对白段 prompt 内是 `Audio: reference`+挂 wav，未触发「generate+4步语音崩坏」铁律；崩的是画面遵循度非音频。

##### 15.4 修复路径（待用户拍板，先诊断未改代码）
- **A（推荐）**：升级 N12 通用02 25step 整组复验，看服装锁定是否随步数改善（零结构改动，15–25min/5s）；仅当 25step 仍漂移才动结构。
- **B**：改 i2v/首尾帧让 `<Picture 1>` 真锁首帧（改结构，须先改 `2_工作流` 现役库再同步）。
- **C**：弱化 seg3/seg4 道具特写句为 `small keychain held at chest level, natural size`（零结构，配合 A）。
- **D**：inswapper 只解同脸不解服装/道具，本轮暂不需要。

##### 15.5 通用铁律（新增）
- **r2v ≠ i2v**：r2v 的参考图只锁"主体语义/构图"，**不锁首帧像素**。若镜头要求服装/道具逐帧严格一致，必须 i2v 或首尾帧模式，或靠 25step 高遵循度 + 去掉易放大的前景特写句；不能假设"起始帧图修对了视频就会跟随"。
- **快出预览耗时**：含参考音色+长组+接力的 r2v 4step，实测可达 4 倍于手册估算，排队上限按 30min 给。

##### 10.14 两工作流（高清 reference / 对白 source）路由与 source 试装配（2026-11-22）`[已定线·已实测]`

**背景**：用户问「两个出片工作流在整体方案执行步骤要不要分开/二选一」。结论：**不拆两条产线、不在开头二选一**——N0–N11 准备与 N13–N17 后期完全共用，只有 N12 出片一个点按镜头自动路由，钩子就是 CSV 现成的 `audio_tag` 列（EP001 分布 none×2 / reference×3）。

**三路路由定线**：

| audio_tag | N12 底座 | 适用 | 代价 |
|---|---|---|---|
| `none` | 通用02 generate 不挂音频 | 无对白空镜 | 无 |
| `reference` | 通用02 generate + `Audio: reference` | 默认档，台词可能改、只要音色对 | 改词即重跑；情绪/语速整段粒度 |
| `fully_copy` | 配音流水线切段音轨 → 通用04 source | 台词定稿、逐句情绪/语速、口型逐字贴真声 | 改词=重配音+重出画面；段长须≥音轨 |

**三条铁律**：① 标签写 `fully_copy` 不是 `source`（H3 官方 source 卡 prompt 尾标签），装配脚本把 `audio_tag` 原样写进段尾；② 段长按配音音轨重算并对齐 `5+17n` 网格，段短于音轨会连口带音截断；③ source 镜跳过 N14 `audio_tighten.py`（停顿/抢话已在 assemble 阶段处理）。

**试装配实证（2026-11-22，未出片，只验证装配链路）**：
- 构造独立 `shotlist_source_trial.csv`（不动原表）：S002/S003/S004 改 `fully_copy`，`ref_voice` 指向配音流水线切段音轨（`input/同学会暗恋/voices/S002|003|004.wav`，源自 `_run/成片/shots/S008|S009|S012.wav`），清空多余 `ref_voice_2`（原 reference 档 S003 挂双音色，source 档切段音轨已含全部说话人，多挂会污染）。
- 段长按 `5+17n` 重算并与 ffprobe 实测音轨时长比对：S002 73帧=3.042s ≥ 2.695s（+0.347）；S003 192帧=8.000s ≥ 7.909s（+0.091）；S004 209帧=8.708s ≥ 8.060s（+0.648）——**全部 PASS**。
- 装配产物 `H3-vibe-EP001-source-trial.json` 校验：`audioMode=source` 继承成功、1344×768、continuity=True/22、**场景锁未注入**（`global.prompt=''`、`commonEnabled=None`，符合 source 档留空要求）、三镜段尾均为 `Audio: fully_copy`、单条 refAudios 挂载正确、体检 0 错误。

**试装配暴露并已修的两处脚本缺口**（`csv_to_timeline.py`，现役仅主干一份，_备份/历史内容/参考版本/第一版为历史快照不动）：
1. **门禁写死**：`audio_tag` 校验只允许 `reference/none`，`fully_copy` 被拒 → 放开为三值，并要求 `fully_copy` 必须有 `ref_voice`（source 档需挂切段音轨）。
2. **PACE 注入破坏 source 语义**：`inject_dialogue_timing` 把 generate 档对话节奏追加到段尾，会把 `Audio: fully_copy` 挤出末行 → source 档跳过该注入（停顿/抢话已在 assemble 阶段处理）。修复后重跑：0 错误、段尾标签正确。原脚本备份 `csv_to_timeline.py.bak-source-20261122-*`。

**边界**：脚本 `--scene-bible` 对 source 档无特判，仍会套 generate 场景锁，source 装配不要传该参数（手册 N9 已标注）。本项目现有场景漂移问题（第十五章）属 generate 档，与 source 档无关。

---

#### 第十六章 全新场景《办公室》source 档全链路首跑（2026-11-22）

> 项目 `D:/剧本及分镜/办公室/`《最后一盏灯》；霸总陆沉×实习生苏晚，深夜办公室，克制暧昧；**source+TTS 单轨一句一镜 15 镜**。人物=资产男女主图，音色=资产音色，走配音流水线+source 档。

##### 16.1 全链路执行（剧本→装配全 PASS）
- **N1 剧本**：15 镜 15 句，台词定稿（source 档改词=重配音+重出画面）；`## 人物` 段供配音 parse 抽角色。
- **parse 句数=镜数校验**：初稿写了 12 镜但 parse 出 15 句（部分镜两句），重写为 15 镜每镜恰好一句才对齐。**铁律：source 档剧本镜号必须与「」句数严格 1:1，写完先 parse 数一遍**。
- **cue→plan**：15 句 cue 自动推导，2 处误判人工覆盖（005“别太快”被当紧张→calm；008“鼓起勇气”被当愤怒→sad），印证 README「plan 结果可人工再改」。
- **shot 列坑**：parse 自动按行号给 shot=S009/S012…，与镜号 S001~015 不符。**render 按 line_id 命名 VL-*.wav 不受影响，但 assemble 按 shot 分组出切段音轨**，故 assemble 前必须把 voice_sheet + voice_plan 的 shot 列改成 S001~S015。
- **render 15/15**（6m44s，约27s/句 CPU）；assemble → 对白_full.wav 82.23s + 15 切段音轨 + 时间线 CSV。
- **段长公式**：音轨秒数×24 向上取整，再对齐 5+17n 帧网格（5,22,39,…），保证 ≥ 音轨。15 段全 PASS。
- **CSV 体检 0 错误**；**source 装配**（不传 --scene-bible、底座=通用04 source）得 15 段/2302 帧/95.917s，audioMode=source、global.prompt 留空、15 段尾全 `Audio: fully_copy`、单条 refAudios 挂切段音轨、拓扑 13/11 一致、逐段校验 ALL PASS。

##### 16.2 审片发现：14 张起始帧供料不合格（未通过）
- ✅ 场景板 IMG-OFFICE 合格（深夜办公室/木桌+台灯暖光/夜窗/无人物无字）。
- ⚠️ 双人板 IMG-PAIR 构图对（面对面男左女右全身服装对），但**中央渲染出 "LUCHEN" 文字**（no text 未杜绝）。
- ❌ 起始帧 SHOT-001 出现 **3 个人 + 白人面孔**（应 2 个东亚男女主）；SHOT-008 只有手部特写+后脑勺+纸上画头像；SHOT-014 同样 3 人白人。
- **根因**：出图工作流是 11 节点纯 T2I（Z-Image Turbo，**无 LoadImage**），不消费资产图；资产虽复制到 chars/ 但出图阶段无任何节点读取，模型按文字先验自由联想成白人+多人。**与第十三章同源：供料缺项**。

##### 16.3 修复路径（待拍板，未擅自出片）
- **A（推荐）· 出图读资产图**：现役库 `01-分镜图片/02-角色板-A2三参考换人-QwenEdit.json` / `03-三视图-B独立电影合成-QwenEdit.json` 带 LoadImage，但要 `qwen_image_edit_2509_fp8_e4m3fn` + `qwen_2.5_vl_7b_fp8_scaled` + `qwen_image_vae`；**本机 UNET 枚举仅 z_image_turbo + minimax_h3，无 Qwen-Image Edit 权重**，需用户手动下载。
- **B · 靠 H3 出片阶段锁身份**：source 25step 读 Picture 2=资产身份板、Picture 4=双人板，身份锚在出片阶段；起始帧 Picture 1 只管构图。可先试出 1 镜验证白人/多人起始帧是否被 2/4 纠成资产身份，纠正则可接受。
- **C · 重出起始帧（当前权重）**：提示词强化 `two people only, East Asian faces, no extra persons`、弱化手部特写。可改善人数/构图，但纯 T2I 无法锁“资产同一张脸”，治标。

##### 16.4 通用铁律（新增）
- **source 档剧本=一句一镜严格 1:1**：写完必跑 parse 数句数，句数≠镜数就重写。
- **assemble 切段音轨按 shot 列分组**：render 按 line_id 命名不受 shot 影响，但切段音轨名=shot 列值，装配前必须把 shot 列对齐镜号 S001~S0NN。
- **资产图“复制进 input”≠“出图消费”**：纯 T2I 工作流不读 input 图片；要靠资产身份必须 LoadImage（图生图/QwenEdit）或在 H3 出片阶段用 Picture 2/4 锚定。复制资产图只解决 H3 装配的 ref 挂载，不解决出图阶段的脸。

---

### 1.3 场景/站位跨镜漂移的真正根因（原 §第十八章）

#### 第十八章 场景/站位跨镜漂移的真正根因：CSV 装配层信息丢失（2026-11-22）

> 触发：《最后一盏灯》15 镜 25step 出片预览，出现「沙发位置逐镜变、桌子比例忽大忽小、女主拿文件背对男主」。用户问：是分镜的问题还是其他？
> **结论：分镜没错、视频提示词也没错，问题在 CSV 装配层把细节掏空 + r2v 机制不锁空间。**

##### 18.1 证据链（四层材料对齐）

| 层 | 文件 | 状态 | 证据 |
|---|---|---|---|
| ① 剧本 | `小说/剧本.md` | ✅ 正确 | 苏晚只在 S001 抱文件站门外，S002 放桌角后文件离手；**全剧无「拿文件背对男主」桥段** |
| ② 分镜 | `分镜/分镜.md` | ✅ 正确 | SCENE BIBLE 有空间锚：桌一侧、落地窗夜景、茶水台侧墙、沙发近门、台灯暖光从画面右、机位总锁、两人不并排 |
| ③ 视频提示词 | `分镜/视频提示词.md` | ⚠️ 写对了但没被用 | S004 写了 `SUWAN perched on the edge of the sofa, LUCHEN moving a cooled paper cup aside at the tea counter` + Picture3 详尽几何（desk/lamp RIGHT/window LEFT/tea counter/sofa near door）|
| ④ CSV→JSON | `out/shotlist.csv` + `H3-办公室-source-15镜.json` | ❌ **主因** | subject_definitions 只剩 `the late-night office establishing frame for S004`；Picture2 只剩 `on-screen speaker SUWAN`（无身份/服装/发型）；Picture3 只剩 `office scene plate`；detailed_description 只剩 `Fixed camera + 台词 + 环境音` |

**致命模板 bug**：15 镜共 90 处 `[Shot N]` 全部写成 `[Shot 1]`（视频提示词.md 与装配 JSON 均如此，JSON 内 30 处）。等于告诉 H3「15 段都是第 1 镜的开头」，镜次信息完全丢失。

##### 18.2 两个根因

- **根因 A（主因）· 装配层信息丢失**：`csv_to_timeline.py` 的 `PROMPT_SECTIONS`（subject_definitions/summary/retention_analysis/detailed_description/overall_soundscape/non_diegetic_music）**原样搬运 CSV 六列**，不做增强。早期生成 CSV 时用了通用模板，没把分镜/视频提示词里的详尽空间与站位描述写进 CSV 列。写好的视频提示词.md 只是「存档」，从未流入出片底座。**沙发在哪、桌子多大、谁朝谁——这些约束根本没进 prompt**。
- **根因 B（放大器）· r2v 机制**：`task_type=r2v`，`<Picture 1>` 只是「0 秒主体参考」，**不是 i2v 首帧锁定**。每段独立采样，场景几何无绝对坐标锚 → 沙发/桌子逐镜漂移。25step 提升画质与参考遵循度，但**不解决场景几何跨镜一致性**的结构问题（第十五章已证 4step r2v 不锁服装，本章证 25step 仍不锁空间）。

##### 18.3 三现象 → 根因对应

| 现象 | 根因 |
|---|---|
| 沙发位置一直在变 | A（无几何锚）+ B（r2v 每镜重采样空间） |
| 桌子比例变化大 | 同上；景别变化（全景/中近/近景）叠加无焦段/距离锚 |
| 女主拿文件背对男主 | A：起始帧 prompt 只剩 `establishing frame for S004`，动作站位全丢，模型按先验自由联想出「抱文件背对」|

##### 18.4 预防方法（可复用，按优先级）

1. **CSV 六列必须写满具体锚，禁止通用模板**（根因 A 的直接修复）：
   - `subject_definitions`：Picture2 写全身份（`LUCHEN, 29yo East Asian man, navy suit, brown tie, mid-length black hair, right silver ear-thread...`），不能只写 `on-screen speaker`；Picture3 写全几何（`desk frame RIGHT, window frame LEFT, tea counter side wall, sofa near door, lamp warm from RIGHT`）；
   - `detailed_description`：逐镜写具体动作与朝向（`SUWAN perched on sofa edge, facing LUCHEN across the desk, holding no files after S002`），不能只写 `Fixed camera + 台词`；
   - **每镜 `[Shot N]` 的 N 必须等于镜号**（加断言：`[Shot (\d+)]` 与 shot_id 不符即 FAIL）。
2. **建立「提示词单一事实源」**：视频提示词.md 与 CSV 不能各写一套。应让 CSV 由视频提示词.md 生成（或反过来），并加校验：CSV 的 subject_definitions/detailed_description 与视频提示词.md 对应镜的内容**逐字一致**。否则出现「写对了但没用上」。
3. **场景几何绝对锚**：不要只写 `sofa near the door`（相对位置模型会自由解释），写画面坐标 `sofa at frame LEFT-BACK, one-third from left edge` + 固定焦段 `35mm locked` + 距离 `desk 1.5m from camera`，每段复用同一串。
4. **r2v 空间一致性靠「同场景板 + 连续段」**（根因 B 的缓解）：
   - 同一场景所有镜用**同一张**场景板（Picture3），且 temporal 上相邻段放一组（continuity 接力已有 22 帧 overlap，但只管运动连续、不管空间几何）；
   - 若要求像素级场景一致，r2v 做不到，需换 **i2v / 首尾帧锁**任务类型（改工作流结构，按第十二章先改 `2_工作流` 现役库再同步），或接受 r2v 的语义漂移。
5. **出片前增设「prompt 内容体检」门禁**：除现有资产路径/音频模式检查外，加内容断言——`Picture2 描述长度 > 80 字符`、`detailed_description 含该镜动作关键词`、`[Shot N]` 镜号匹配、`subject_definitions 不含孤立 on-screen speaker`。这类问题应在提交前拦住，而不是等 2 小时出片后才发现。

##### 18.5 本次处置
- 用户中断出片（task Vgn6kB）并停止 ComfyUI 服务，未重启。
- 已生成的 6/15 段保留在 `ComfyUI/output/minimax_seg_export/20261122_181644/` 供诊断，不作为成片。
- 修复方向：先修 CSV 六列 + `[Shot N]` 镜号 + 提示词单一事实源，再重装配；是否改 i2v 待用户拍板。

##### 18.6 丁方案复验：global 场景锁能锁几何、锁不住站位（2026-11-22）
- **背景**：丙修复（CSV回填+镜号）解决了身份/台词，但 r2v 场景几何仍漂。丁方案验证 global.prompt + commonEnabled 场景锁（源码机制见第二章2.3，已在 003/008 验证过楼梯/窗框对齐）。
- **注入**：timeline_data.global.prompt=722字绝对坐标场景锚（desk RIGHT/lamp RIGHT/window LEFT/sofa LEFT-BACK/35mm/IDENTICAL in all shots），commonEnabled=true，节点级 widgets_values[1] 同步。零结构改动。
- **复验结果（S001+S004 4step）**：✅ 场景从「竖纹墙+高脚椅+红门框」全新错误空间回到「落地窗+深木桌+沙发+铜台灯」设定空间，两镜窗/桌/沙发/台灯位置一致 → **用户问题①沙发漂移②桌子比例解决**；❌ 但两镜都是「陆沉站+苏晚门口拿文件+陆沉坐」几乎雷同 → **问题③站位没解决**，且全局锚压制了段级站位差异（镜间趋同副作用）。
- **关键边界（新增认知）**：global.prompt 场景锁是**纯语义锚**，对「场景几何/道具摆位」有效（所有段共享同一段描述→同空间），但**对人物站位/动作无效**——站位写在段级 detailed_description，全局锚把构图拉平反而抹平镜间动作差异。**正确分工：global 只写场景几何，段级写逐镜站位动作**；global 里别写机位/站位。
- **多人穿帮是独立问题**：r2v 参考主体机制会把 slot2 角色板 + slot4 双人站位板 IMG-PAIR 里所有人都画进画面 → 陆沉同时站+坐、苏晚门口拿文件。与场景锁无关，须减参考板人数（slot4 换单人服装板或去掉）或改 i2v/fl2v（乙方案）。
- **落档**：办公室/生产线/out/丁验证审片报告_20261122.md；脚本 丁_注入全局场景锁.py / 丁_提交验证.py。

---

### 1.4 出片阶段：身份漂移与 FaceRefine 边界（原 §27.6–§27.7、§28.1–§28.10）

#### 27.6 坑五（重大）：H3 r2v 认不住参考脸——换拼贴板/干净肖像都无效，身份必须后处理

- 现象（2026-11-23 实测）：整片用 IMG-*-SHEET 拼贴板 → 视频人物变短发硬朗脸（参考是中长发秀气+耳线）；换成干净正脸肖像 IMG-*-PORTRAIT 单镜验证（S07，226帧）→ t=7s 特写仍是短发中年脸，毫无改善。
- 结论：**MiniMax H3 的 r2v（参考主体生视频）不做身份克隆**。refs 里的人脸图只影响"构图/人数/大致服装"，不影响具体长相——模型按语义模板重画（"霸总"→短发西装中年男）。肖像板再干净也没用。
- 静帧阶段用 inswapper 精确换脸是对的（静帧与参考一致），但 H3 把静帧当构图参考而非逐帧续写，换好的脸被丢弃。
- **正解：身份一致性必须在 H3 出片之后做后处理**——对视频逐帧 inswapper/ReActor 换脸（用已验证的静态肖像板或参考照）。这是唯一能保证"视频里的脸=参考脸"的路径。
- 推论：本项目的正确管线应为 静帧(换脸锁身份) → H3 出片(只管运动/构图/口型) → **视频逐帧换脸(锁身份)** → 拼接成片。经验库第五章 inswapper 方案可直接复用。
- **【27.7 修正】上面"逐帧 inswapper 是唯一路径"已被单帧实测证伪——inswapper 本项目无效，见 27.7。正解是导演台内置 FaceRefine，不是 inswapper。**

#### 27.7 r2v 身份漂移的真正根因 + r2v 路线内正解 FaceRefine（2026-11-23 源码级定位）

##### 现象串起来
- 静帧身份 100% 正确（inswapper 换脸后 S009/S011 与参考男主一致：中长发秀气+耳线）。
- r2v 视频身份全错（短发背头硬朗中年脸 / 女主长卷发披肩）。
- 换干净正脸肖像（第2槽 SHEET→PORTRAIT）单镜验证：**无效**，t=7s 仍短发硬朗脸。
- 换逐帧 inswapper 单帧验证（face_restore=none）：**无效**，换后与视频原脸几乎无差（短发、硬朗脸型全不变）。

##### 根因（读源码定死）
1. **r2v 的参考图是"语义条件"不是"像素身份锚"**：`executor_core.py` r2v 分支把 refs 转成 `ref_images[ref_image_0..3]`，且 `tensor[:1]` 只取每槽第一张；prompt 靠 `<Picture N>` 标签引用。模型走的是 Qwen3-VL 语义条件——理解"一个东亚男性/霸总"的**概念**，然后按训练模板**重画**，不复制参考图的具体长相。所以参考图再干净也只影响"人数/大致服装/构图"，不影响身份。
2. **inswapper 救不了本项目**：第17章已证——它只换皮肤纹理，换不了发型/脸型骨架/耳饰；本项目辨识度恰在"中长发+耳线 / 高马尾"。视频里短发→换脸后仍短发，视觉上完全没变。单帧实测再次确认。
3. **锁脸静帧在 r2v 里只是构图参考**：SHOT-00x 静帧作为 refs[0]，但 r2v 不把它当视频首帧续写（那是 i2v 的活），换好的脸从第一帧就丢了。
4. **连续性 pin 放大**：first_frame 在 r2v 里每靠 MC（motion context）继承前段尾帧，首段脸漂了后面全漂。

##### r2v 路线内正解：导演台内置 FaceRefine（本次用户指定不走 i2v）
- **发现**：`ComfyUI_MiniMaxH3_Director/director/face_refine/` 是导演台自带的**成片后逐帧修脸**模块，r2v 路线原生支持，不改 task_type。
- **原理**（runtime.py）：对成片每段检测人脸 → 裁脸 → 把参考脸图作为 r2v 的 `ref_images`（`task_key="r2v"`）注入官方 conditioning → 用低 denoise（默认 0.40）+ 8 steps 二次采样局部重绘该脸 → `inject_video_latent` 把修好的脸编码回联合 AV latent 的视频流 → stitch 回成片。**这就是"用 r2v 给视频换脸"**，比 inswapper 强在它能重绘脸型/发型轮廓（走扩散重绘而非纹理粘贴）。
- **当前工作流完全没接**：`nodes/director.py:130` 有 `face_refine` 输入（类型 `MMX_DIR_FACE_REFINE`），但项目 15 镜 doc 里 `face_refine: 0`——官方保脸能力一直闲置。
- **启用方式**：在导演台节点接一个 FaceRefine pack（detector=face_yolov8m.pt / select=largest_face / paste_region=face_only / denoise≈0.35-0.45 / steps 8 / colour_match=1.0 / blend=1.0），参考脸用 REF-LUCHEN / REF-SUWAN（或干净肖像板）。双人镜需配 `detect_gender` 或分性别处理（face_refine 默认 largest_face 只修最大的脸）。
- **参数出处**：`director/face_refine/pack.py::pack_face_refine()`；`nodes/director.py:130,226` 输入校验；`director_common.py:342 _attach_face_refine()`。
- **区别澄清**：`MiniMaxH3DirectorRefine`（通用03模板的"二采精修"）是同分辨率二次采样提画质/动态，**不是换脸**；`face_refine` 才是锁身份，两者不同，别混。

##### 待验证（下一步）
- 先在单镜 S007 上接 FaceRefine 跑一次，抽帧确认短发硬朗脸能否修回中长发秀气脸；成功再整片接。
- 风险：FaceRefine 用 largest_face，单人镜 OK；双人镜需确认性别过滤/多人处理，否则可能把男女修成同一张脸。

#### 28.1 头号教训：DynamicVRAM 模型加载报 `hostbuf_file_reader_read failed` / `not enough memory` = 磁盘满，不是内存问题

- 现象：FaceRefine 验证连续多次失败，报错在 `alloc_cpu.cpp` 申请 1.6~2.8GB 失败、或 `HostBuffer.read_file_slice failed` / `hostbuf_file_reader_read failed`。系统可用物理内存明明有 17~49GB，页面文件也充足。
- 真凶：**D 盘 121GB 占满，仅剩 243MB**。H3 三件套大模型（TextEncoder 15GB + MiniMaxH3 20GB + VideoVAE 5GB）用 DynamicVRAM 从 safetensors **流式切块读取**，需要磁盘 staging 空间；磁盘满 → 流式读取失败 → 表现为"内存分配失败"的假象。
- **诊断口诀**：ComfyUI 报 `not enough memory` / `hostbuf` 读文件失败，先看磁盘剩余（PowerShell `Get-PSDrive`），再看内存。这两台机器都踩过：一次是 ComfyUI 进程私有内存膨胀到 61GB（真内存问题），一次是磁盘满伪装成内存问题。
- 正解：清理 `ComfyUI/output/minimax_seg_export/` 历史 run（32 个空壳目录 + 11/19–11/22 试错 run）、`output/video/` 历史验证片（90 个 155MB）、各轮审片中间图。**模型权重、成片、源素材一律不动。**
- 磁盘占用大头（本机器）：diffusion_models 44GB + text_encoders 31GB + vae 6GB + python 6.7GB + input 1.15GB → 81GB+ 是模型，属不可动资产。

#### 28.2 六问诊断表（用户审片反馈 → 根因 → 归属）

| # | 用户反馈 | 根因 | 归属环节 | 可修性 |
|---|---|---|---|---|
| 1 | 参考图已换脸，为何视频不用后期换脸 | r2v 参考图是**语义条件**（Qwen 读概念重画），非像素身份锚；静帧换好的脸第一帧就丢，静帧只当构图锚 | H3 机制 | 只能后期修脸或改 i2v |
| 2 | 口型与对白不同步 | 15 段音轨全部比视频短 0.09~0.61s（S01 差 0.61s 最明显），音轨结束嘴还在动 | 配音拼接配置 | 易修（对齐时长） |
| 3 | 场景总在转 | 提示词写了 `Fixed camera, no push` 但模型没全遵守；S02 机位稳，**S08 从窗户侧转到证书墙侧**——r2v 长段（260帧/10.8s）累积漂移 + 段间 pin 放大 | H3 生成 | 拆短段 / 降 overlap |
| 4 | 有个镜头人物多了 | S007 两个陆沉已修（换单人锚一次通过）；动态中某几帧的多人物需 45 帧密抽复查（单帧抽帧易漏） | H3 生成 | 已修 / 待复查 |
| 5 | 对白不自然 | `voice_plan` 情绪与台词错配：15 镜 12 镜标"平静"；S002"先笑紧张"配"欣喜"、S006"发紧犹豫"配"平静"、S008"鼓起勇气尾音发虚"配英文 `sad`、S014"声音发颤"配"平静" | TTS 配置 | 易修（重映射 emotion） |
| 6 | 只跑几个看效果 | 不跑全片，挑代表镜做端到端验证 | 流程 | — |

#### 28.3 关键认知：r2v 参考脸守不住是机制决定，不是调参能救

- r2v 把 refs 转成 `ref_image_0~3`，走 Qwen3-VL 语义理解——模型读"东亚男性霸总"的**概念**后按训练模板重画每帧，从不复制参考图具体长相。所以拼贴板、干净肖像板都试过，脸照样漂（见 27.6）。
- inswapper 也救不了本项目：只换皮肤纹理，换不了发型/脸型骨架/耳饰，而本片辨识度全靠"中长发+耳线 / 高马尾"（见第17章）。单帧实测换后与原脸几乎一样。
- **r2v 内正解**：导演台内置 FaceRefine（见 27.5 机制），扩散重绘能改脸型/发型轮廓。**不后期修脸的唯一路**：改 i2v（静帧当真首帧续写），但用户指定不走。
- 口型/场景漂移/对白属**可修配置问题**，与身份问题分开处理，别混为一谈。

#### 28.4 治理顺序（按成本从低到高）
1. 腾磁盘（硬阻塞）→ 2. 重配音（对白+口型对齐）→ 3. 密抽复查多人物 → 4. 身份（FaceRefine 或 i2v）→ 5. 场景漂移（拆短段重跑，成本最高）

#### 28.5 落档
- 诊断脚本/数据：`D:\剧本及分镜\办公室\生产线\`（voice_plan.json / voice_sheet.csv / 各审片 PNG）
- 成片：`D:\剧本及分镜\办公室\生产线\out\最后一盏灯_成片.mp4`（修复版，1:42.44）

#### 28.6 决定性实测：FaceRefine 也救不了 r2v 身份（2026-11-23 S011 单镜验证）

- 验证配置：S011 单镜 90 帧，r2v + FaceRefine（detector=bbox\face_yolov8m.pt / canvas 384 / denoise 0.4 / steps 8），refs 精简为[静帧 SHOT-011 + 干净正脸 REF-SUWAN]，音轨换修正配音。
- 结果：**静帧（高马尾碎刘海+米白针织+棕裙+单人特写）→ 视频变成（长卷发+米色西装+开放办公区+两个女人）**，脸、发型、服装、场景全丢。FaceRefine 完全无效。
- 根因：FaceRefine 只对"视频已生成的脸"做局部重绘（8 steps/低 denoise），但 H3 r2v 主采样阶段已把静帧身份/场景整体重画了——它面对全新的脸和全新的场景，无从修起。**局部修脸救不了整体重画。**
- 附带失误：refs 精简时删掉了场景锚 IMG-OFFICE，导致场景也自由发挥。即使保留，身份仍救不回（见 27.6）。
- 结论固化：**MiniMax H3 r2v 路线内无法锁定参考身份**——拼贴板、干净肖像、inswapper、FaceRefine 四条路全部实测无效。要保身份只有两条：(1) 改 i2v 首帧续写（用户未选）；(2) 放弃 H3、改用逐帧可控的图生视频方案。继续在 r2v 内调参是死路。

#### 28.7 重要工程发现：hostbuf_file_reader_read failed = 锁页内存池碎片化，用 --disable-pinned-memory 解决

- 现象：FaceRefine/单镜验证反复报 `hostbuf_file_reader_read failed`，发生在 H3 模型加载阶段（node 12），非采样阶段。磁盘 1.2GB 仍失败，排除纯磁盘因素。
- 源码定位：`comfy/memory_management.py` + `comfy/model_management.py:1557 pinned_hostbuf_size()` = `min(model_size, RAM*0.4)*2`，20GB 模型要申请约 40GB **锁页内存（pinned memory）**。反复启动 ComfyUI 后锁页内存池碎片化，连续大块申请失败 → hostbuf 读取失败。
- **正解：ComfyUI 启动加 `--disable-pinned-memory`**，改用普通 RAM + offload。实测：加此参数后同一 doc 一次通过（2 分钟跑完 90 帧），彻底解决。
- 教训：本机器跑 H3 必须带 `--disable-pinned-memory`，否则多跑几次后必现 hostbuf 错误。启动命令：`python.exe -s ComfyUI/main.py --disable-auto-launch --port 8188 --disable-pinned-memory`。

#### 28.8 决策转向：暂停身份一致性，回 r2v 验收修正配音（2026-11-23）

- 背景：FaceRefine 决定性失败（28.6）后，用户指令"先不解决身份一致性，生成部分分镜看音频"。即把**身份问题冻结**，回到原 r2v 路线，专门验收第28章修好的配音（情绪重映射 + 口型对齐）。
- 治理原则固化：**问题分域处理**——身份（机制死路，冻结）、音频（配置可修，本轮验证）、场景漂移（拆段，最后做）。不要因为身份没解决就把音频/场景的修复也停下来。
- 修正配音落地核查：重跑的情绪 wav（S002/S008/S011/S014）已在 `D:/ComfyUI-aki-v3.2/ComfyUI/input/办公室/voices/`，原 doc 每段 refAudios 正指向此处，提交即自动带新音轨——**无需改 doc 音轨引用，只换文件即可**。
- 时长匹配实测（段帧时长 @24fps vs 新音轨时长）：
  - S002 8.71s vs 8.73s = **+0.02s 完美对齐**（欣喜→紧张，speed 1.06 拉长补足）
  - S014 5.88s vs 5.72s = **-0.15s 接近**（平静→悲伤）
  - S008 10.83s vs 9.39s = **-1.44s 缺口大**（英文sad→悲伤）
  - S011 3.75s vs 2.11s = **-1.64s 缺口大**（平静→温柔，speed 0.94 反而更短）
  - 认知：情绪改 speed 会改音轨时长，可能对齐也可能更短。**口型同步验收必须逐镜算时长差**，不能假设重配音就同步了。缺口大的镜（S008/S011）音轨放完嘴还在动，需后续补静音或重排帧数。
- 验收做法：从原15镜 doc 抽 S002/S008/S011/S014 四段成独立 doc（`构造_音频验收4镜.py`），保持 4槽 refs + 原prompt(fully_copy) + 修正音轨，重排 start 连续、total_frames=700、continuity=True（False 会触发 pack_latents access violation），**不注入 FaceRefine**。一次提交，抽帧+提音轨+concat 验收。
- 工程约束再确认：本机器跑 H3 **必须带 `--disable-pinned-memory`**（见28.7）。守护脚本 `ensure_comfy()` 的拉起命令原本没带此参数——若守护自行拉起 ComfyUI 会踩坑；本次是复用了已带参数的在线进程（PID 9636）才安全。**已修：给 `守护_单镜验证.py` 的启动命令补上 `--disable-pinned-memory`**，以后守护自行拉起也安全。
- 排查坑：查本次提交是否失败，别只看 `comfy_guard_stdout.log` 尾部（是追加式，含历史报错）。要看两条——`rs.get('/history/<prompt_id>')` 为空 + `/queue` running 含该 id = 正常执行中；日志最后修改时间可判断是否旧报错。

#### 28.9 音频验收实测结果 + 两个工程发现（2026-11-23）

- 生成结果：4段/700帧一次提交 execution_success（约44分钟，22:43完成）。H3 的 SaveVideo 节点**只输出最后一段副本**（6.38s=S014），必须自己 concat 散段——与28章"成片只有3.54秒"同一个坑，已再次确认。
- 散段只落盘 3 个（seg_0000=S002 / seg_0002=S011 / seg_0003=S014），缺 seg_0001=S008（260帧最长段）。根因见下（磁盘满），S008 的 804MB latent 缓存已算出但导出阶段失败。
- **关键发现1：H3 source 档会把音轨自动 pad/拉伸到视频帧时长**（实测 video 内音轨时长 == 段帧时长，而非注入的 wav 时长）：
  - S002 视频音轨 8.71s / 修正源 8.73s（本就一致）
  - S011 视频音轨 4.27s / 修正源 2.11s（补静音到帧长）
  - S014 视频音轨 6.36s / 修正源 5.72s（补静音到帧长）
  - 意义：口型不同步不是 H3 内部问题——H3 已把音轨对齐帧长。28.2 表里的"音轨短0.09-0.61s"是**最终成片 concat 后**的拼接问题（各段末尾静音被截），不是生成阶段。若还不同步，去查成片拼接配置，别改 H3 生成。
- **关键发现2：D 盘长期 0 可用空间**（121GB 中 models 88GB + custom_nodes 10.6GB + pagefile 9.4GB 全不能动）。本次生成中途撑爆盘 → ffmpeg concat/音轨提取报 `No space left on device`，PNG 编码也失败。CSV/HTML 小文件能写，视频/PNG 大文件写不出。
  - 排查：别只看 ffmpeg 报错，先 `shutil.disk_usage('D:/')`。
  - 安全腾空间：① minimax_seg_cache/<run>/*.pt latent 缓存（任务成功后无用，本次1.5GB）；② 回收站里刚删的缓存项（$RG* + $I* 成对删）。**模型/input/其他项目成片一律不动**。
- 验收产物：`D:/剧本及分镜/办公室/生产线/out/音频验收/`（配音试听对比.html 自包含4镜新旧配音 / 验收片段_3镜.mp4 / 验收审片_3镜抽帧.png / 3段单独视频+音轨）。

#### 28.10 用户审片"男主变女+声音不自然"根因深挖（2026-11-23）

- 反馈：用户看验收片后"越来越离谱了，男主变女的了，声音还是不自然"。
- **"冻结身份"策略被推翻**：性别错乱是硬伤，不能冻结。脸不像可忍，性别错不能忍。

##### A. 男主变女 —— 根因在选参考图，不在生成
- 决定性证据：看 `ref_faces/REF-LUCHEN.png`——参考脸本身就是**中长发+耳环+精致无喉结的中性/女性向脸**，第一眼就是女的。H3 r2v 本就守不住身份（见27.6/28.6），遇到性别模糊的参考必然被画成明确女性。
- 音色参考没问题：`voices/陆沉.wav` 基频中位 140Hz（男声区），`苏晚.wav` 248Hz（女声区）——**音色本身对**。
- 结论：**源头缺陷**。要修必须换男主参考脸为轮廓硬朗的明确男演员照（短发/下颌线/喉结/无耳环），重做 IMG-LUCHEN-SHEET/PORTRAIT + 全部 frames + source doc refs。继续在 r2v 调参无用。
- 教训固化：**选参考脸先过"性别可辨"关**——中性/雌雄莫辨的脸在 r2v 里会被模型默认往女向画。男主参考必须硬朗明确。

##### B. 声音不自然 —— 情绪重映射用力过猛（不是情绪错，是表演过度）
- 声学实测（旧→新）：
  - S002 基频 227→266Hz（紧张向量 afraid=0.55 把音调拔高近40Hz，尖细发飘）
  - S008 基频 218→253Hz；静音比例 11%→45%（pause 拉太长+尾音发虚）
  - S014 基频波动 47→67（忽高忽低像过山车）；静音 27%→49%
  - S011 基频 245→231Hz（温柔向量压低，尚正常）
- 根因：28章重配音时把每个 emotion_vector 拉满、speed 乱调(0.88~1.06)、pause 拉长(0.3~0.6)、gain 乱压(-2~-7dB)。结果声音**尖、飘、断、碎**——不是情绪对了，是演过头。
- 正解方向：情绪向量**减半**（emotion_control_weight 从 1.0 降到 0.4-0.5，或向量值整体×0.5），保留音色自然度；speed 收敛到 0.95-1.05；pause 别超过 0.3s；gain 别低于 -3dB。宁可情绪淡一点，也不要机器味重。
- 工具：基频分析脚本思路=wave读PCM→分帧自相关→成年男85-155Hz/女165-255Hz；可快速判断音色/情绪向量是否把声音带偏。

### 1.5 Ref2VA 官方语义与官方符合性对齐（原 §34、§36）

#### 34. Ref2VA 官方语义 vs 本地四槽契约（2026-11-29 · 网络调研）

**口径**：只取官方资料与社区公开实践，不用本地实跑数据判断模式优劣。全文见 `7_经验库/Ref2VA官方流程与本地R2V差异分析_20261129.md`。

- 官方明确 FL2VA / Ref2VA **不是质量档位，是任务分工**：首/尾帧归 FL2VA，角色/道具/场景/音色参考归 Ref2VA。Ref2VA 上限 9 图 + 3 视频 + 3 音频、混合 ≤12 文件。
- 官方六段提示词：`subject_definitions` → `summary` → `retention_analysis` → `detailed_description` → `overall_soundscape` → `non_diegetic_music`；同一标签六段含义必须一致。
- **核心差异**：只用来定义角色/场景/服装/风格的图，官方要求写成 `<Subject N>` 并在其中引用图片来源，不单独建 `<Picture N>`；本地四槽把角色板/场景板/服装板全写成 Picture（帧锚语义）。
- 另五条差异：`detailed_description` 的 `<Subject 1/2>` 在 `subject_definitions` 无定义；拼贴板未逐项声明职责；无视频参考通道；r2v 的 Picture 1 是软首帧而非 FL2VA 像素首帧（首尾帧与参考通道官方互斥）；未做 RefMod 预编码。
- 结论：**不缺参考图，缺的是语义声明**。槽位固定化正确不改；只改提示词语义角色。仓库已拆双版本：`1_AI漫剧全流程解决方案/1_FL2V-全流程解决方案/` 保持原契约，`1_AI漫剧全流程解决方案/2_R2V-全流程解决方案/` 按官方语义改造。


> **目录拆分说明（2026-11-29）**：本文中的 `1_AI漫剧全流程解决方案` 是当时路径；现已拆为 `1_AI漫剧全流程解决方案/1_FL2V-全流程解决方案`（原契约）与 `1_AI漫剧全流程解决方案/2_R2V-全流程解决方案`（Ref2VA 官方语义版）。按出片模式选目录。

---

#### 36. 官方 Ref2VA 符合性对齐（2026-11-30 · r2v 副本全量逐条比对）`[已执行·已验证]`

触发：用户要求「再次检查是否 r2v 是否符合官方标准写的，不符合的都彻底修改。**原则以官方为准**」。

- **权威基准**：官方 `skills/h3-prompt-writing/references/ref-en.txt` + `base-en.txt`（`ref-zh.txt`/`ref-ja.txt` 实测 404，不存在）。
- **查出 6 类不符合项**：summary 缺方括号任务类型前缀（§3）／retention 缺官方位置标注与完整标记集（§4）／
  detailed_description 用「」直引、无 `(Sx)`、无 `<d>[Language]`（§5.1/§5.4）／`<Video N>` 语义缺失（§2.3）／
  定义用图被误建独立 `<Picture N>` 条目（§2.2）／`<Audio N>` 三处不一致（§2.4/§4.2/§5.3）。
- **关键设计（作者层 ↔ 装配层）**：作者层（CSV 六段）**按官方写** `<d>[Language]` + `(Sx)`；
  装配层（`csv_to_timeline.py`）翻译成本机导演台方言 `台词逐字为：「…」`（经验库 11.5：Qwen3-VL 不认 API 方言 `<d>`），
  `--no-dialect` 可关。**不是推翻 11.5，而是把它下沉到装配层**。
- **门禁**：`check_prompt_content.py` 从 5 条加到 **12 条**（新增第 6~12 条官方符合性）；
  新增 `--shot-index-mode single|group` 统一镜号口径（与 `check_castset_slot.py` 同口径）。
- **顺带修掉两个真 bug**：`md_to_h3_lint.py` 的 retention 拆条吞条目（旧正则贪婪）、说话人 ID 推错（用 Subject 编号代替真实 `(Sx)`，EP001 的 LINWAN 被错标 S1）。
- **迁移**：`5_漫剧/东方不败…/shotlist.csv`（5 行）、`5_漫剧/WUXIAFLOW…/shotlist.csv`（2 行）改官方形态；
  EP001 已出片的 `视频提示词.md` **只加头部说明不改正文**（生产记录不可篡改）。
- **验证**：三份 CSV 官方门禁全 PASS（仅词数提醒）／`check_segment_length` PASS／`--check-only` 0 ERROR／
  `h3_regression_tests` PASS／EP001 lint 视图 h3_prompt_lint + h3_unit_lint 全 PASS／37 个 py 全编译通过／
  **fl2v 副本改动文件数 = 0**（md5 逐文件比对）。
- **完整记录**：`7_经验库/官方Ref2VA符合性对齐_20261130.md`（含官方条款 → 门禁对照表）。


---

## 二、独立文档整合

### 2.1 Ref2VA官方流程与本地R2V差异分析 20261129

> 原文件：`7_经验库/Ref2VA官方流程与本地R2V差异分析_20261129.md`（已移入 `_备份/历史内容/_备份-20261129-整合/`）

### Ref2VA 官方流程与本地 R2V 四槽契约的差异（2026-11-29 · 网络调研）

> 口径：本文只采用官方资料与社区公开实践，**不拿本地实跑数据做模式优劣判断**。本地实跑结论见 `fl2v正式版六问题根因分析与修复经验_20261129.md`，两者结论不完全一致，不可混用。
> 落地：本仓库已拆成 `1_AI漫剧全流程解决方案/1_FL2V-全流程解决方案/`（保留原契约）与 `1_AI漫剧全流程解决方案/2_R2V-全流程解决方案/`（按本文改造规则）两份。

#### 1. 官方立场：两种 checkpoint 是任务分工，不是质量高低

MiniMax H3 Wiki（Reviewed，依据 3 份官方源）原文：

> **"They are task-specific conditioning checkpoints, not quality tiers. The right choice depends on the input relationship."**
> **"Use FL2VA for where the image sits on the timeline. Use Ref2VA for what the image teaches the target shot."**

| 输入 | 官方指定模式 |
|---|---|
| 纯文字 / 首帧 / 尾帧 / 首尾帧 | FL2VA（T2VA / I2VA / L2VA） |
| 角色或产品参考图 | Ref2VA |
| 动作、运镜参考视频（V2V） | Ref2VA |
| 音色、声音参考（需搭配视觉输入） | Ref2VA |

Ref2VA 输入上限：最多 9 张图片、3 段视频（每段 2–15s、合计 ≤15s）、3 段音频（每段 2–15s、合计 ≤15s），混合文件总数 ≤12。音频不能是唯一参考类型。

#### 2. 官方全参考提示词六段结构（`ref-en.txt`）

六段顺序固定，全部用英文写（对白/画面内文字保留原语言）：

| 段 | 作用 |
|---|---|
| `subject_definitions` | 定义被跟踪的参考内容与标签 |
| `summary` | 任务类型前缀 + 全片概述与参考关系 |
| `retention_analysis` | 每个标签逐条声明保留/迁移/复用关系 |
| `detailed_description` | 按播放顺序逐镜写画面、动作、镜头、声音、对白 |
| `overall_soundscape` | 环境音与物理声 |
| `non_diegetic_music` | 评委可闻的背景音乐 |

四类标签的语义：

- `<Subject N>`：**可复用**的可见内容——人物、物体、场景、服装、道具、风格、动作、表情、姿势。一个 Subject 可由多份素材定义，一份素材也可提供多个 Subject。
- `<Picture N>`：**具体来源帧**——首帧、关键帧、尾帧、编辑关键帧、构图/分镜锚点。
- `<Video N>`：原片编辑源、续写起点、整体时间/剪辑结构。
- `<Audio N>`：音色、表达、对白、音效、节拍、音乐风格或音频连续性。

**关键规则（本地最容易违反的一条）**：

> "If an image is used only to define a character, scene, costume, or style, do not create a standalone `<Picture N>` entry. Instead, cite the image source inside the corresponding `<Subject N>` definition."

且同一标签在六段中必须保持同一含义：`subject_definitions` 定义 → `retention_analysis` 声明保留 → `detailed_description` 首次出现时引用 → 后续镜头沿用不重定义。

关系标记（固定英文值）：
- 可视内容：`fully_preserved` / `partially_preserved` / `attribute_transfer` / `weak_reference`
- 音频：`fully_copy` / `partially_copy` / `reference` / `weak_reference`

说话人写法：`<Subject N> (Sx)`，`(Sx)` 来自目标视频全局说话人顺序，不在音频定义里另编号。

#### 3. 社区第二条路线：RefMod 预编码

`ComfyUI-MiniMaxH3Mod`（社区节点包）把同一主体的多角度图/视频预编码成约 **1.1–1.6MB** 的 `.safetensors` 模组，像 LoRA 一样装进 `Load H3 RefMods` 的 8 个槽，再由 `Apply H3 RefMod` 注入 conditioning（位于条件加载器与 BasicGuider / MotionContext 之间）。

- 优点：不用每次把原图塞进图像槽、token 消耗低、减少背景干扰导致的姿态渗漏（pose bleed）、成熟角色可沉淀成可复用"身份档案"。
- 提取一次即可复用，无需训练循环；可用 `--mode encode --concept-type identity` 隔离面部几何。
- 多角色同框时按槽位分配模组，模型依提示词属性自动映射身份。
- 注意：RefMod 是**社区**方案，不是官方输入规范；与本文第 2 节的官方六段式属于两条互补路线。

#### 4. 本地现状：四槽固定契约

本仓库 `1_AI漫剧全流程解决方案/1_FL2V-全流程解决方案/`  handbook 的现行约定：

- `<Picture 1>` = 每镜起始帧（vibe 出，`frames/`，每镜换）
- `<Picture 2>` = 角色定妆/三视图板（`chars/`，全片固定）
- `<Picture 3>` = 场景板（`scenes/`，同场景固定）
- `<Picture 4>` = 服装/双人站位板（`props/`，全片固定）
- 槽位固定化：缺图留空不重排，避免"用顺序当身份"导致跨镜串味
- 六段提示词外壳与官方一致；本机 ComfyUI 方言不用 `<d>` 标签，台词写「台词逐字为」

#### 5. 六条差异（网络流程 vs 本地流程）

| # | 维度 | 网络官方 | 本地 fl2v 版 |
|---|---|---|---|
| 1 | **板语义** | 角色/场景/道具板是 `<Subject N>`，图片来源写在 Subject 定义里 | 三张板全部写成 `<Picture N>`，当"帧锚"用 |
| 2 | **标签一致性** | 同一标签六段含义必须一致 | `detailed_description` 用 `<Subject 1/2>` 指说话人，但 `subject_definitions` 只定义了 4 个 Picture，这两个 Subject 无定义 |
| 3 | **拼贴板职责** | 一张素材提供多主体须逐项写明各自提供什么 | SHEET（三视图+表情板）、PAIR（双人站位）在 retention 里一句话带过 |
| 4 | **参考通道** | 9 图 + 3 视频（动作/运镜）+ 3 音频（音色） | 只用 4 图，无视频参考；音色写在 `<Audio 1>` 但走本机方言 |
| 5 | **首尾帧互斥** | 官方 API 层首尾帧角色与参考媒体角色分属独立通道，不能同请求 | Picture 1 是 r2v refs 里的"软首帧"，不等于 FL2VA 像素首帧 |
| 6 | **资产复用** | 社区把成熟角色/场景板预编码为 RefMod，跨镜复用 | 每镜重新挂原图，未做预编码 |

**最实质的两条**：#1 使模型把整张三视图板/站位板当构图锚，排版与多人站位可能渗进画面；#2 使同一个标签在段间断裂，现有门禁不查这项。

#### 6. 结论

不是缺参考图，而是缺"把板声明为 Subject、让六段标签一致"这一步。**槽位固定化本身正确，不要改**。

- 已有全套人物/道具/场景参考图时，网络流程不是把三张板塞三个槽就完事：先声明这是什么角色（Subject），再声明必须保留什么（retention），最后才在逐镜里引用。
- 本地四槽的**挂图顺序**可保留，但**提示词里的语义角色**要改成官方口径——这就是 r2v 副本的改造范围。
- fl2v 副本保持原契约不动，避免破坏已跑通的首帧像素锚链路。

#### 7. 来源

- MiniMax H3 Wiki · FL2VA vs Ref2VA：https://minimax-h3.wiki/local/minimax-h3-fl2va-vs-ref2va
- 官方全参考模式提示词指南：https://github.com/MiniMax-AI/MiniMax-H3/blob/main/skills/h3-prompt-writing/references/ref-en.txt
- Ref2VA 输入与工作流指南：https://minimaxh3.run/zh-tw/minimax-h3-reference-to-video
- 社区 RefMod 节点与指南：https://comfyui-wiki.com/zh/news/2026-09-07-minimax-h3-refmods
- H3 多参考生视频教程（四槽用法）：https://juejin.cn/post/7677780984579571753


### 2.2 出片漂移根因分析 办公室场景20261122

> 原文件：`7_经验库/出片漂移根因分析_办公室场景20261122.md`（已移入 `_备份/历史内容/_备份-20261129-整合/`）

### 出片场景/站位跨镜漂移 · 根因分析与预防（案例：办公室《最后一盏灯》2026-11-22）

> 归类：出片质量 / 装配层 / r2v 机制 / prompt 门禁
> 关键词：场景漂移、沙发位置变、桌子比例、站位错、Picture2/3 掏空、[Shot N] 全写成 1、单一事实源
> 关联：主经验库 `工作流优化经验库.md` 第十八章（同一分析的完整版）；本项目诊断 `D:/剧本及分镜/办公室/生产线/out/出片漂移根因诊断_20261122.md`

#### 一、问题现象（用户反馈）
1. 场景布局不一致——沙发位置一直在变
2. 桌子比例变化大
3. 站位不符剧本——出现「女主拿文件背对男主」（剧本无此桥段）

#### 二、结论
**不是分镜的问题。** 分镜 SCENE BIBLE 与视频提示词都写对了；问题在**装配层（CSV→JSON）把细节掏空**，加上 **r2v 机制不锁空间几何**。

#### 三、四层材料对齐（证据链）
| 层 | 文件 | 判定 | 关键证据 |
|---|---|---|---|
| ① 剧本 | `小说/剧本.md` | ✅ 无错 | 苏晚只 S001 抱文件站门外、S002 放桌角后离手；全剧无「拿文件背对」桥段 |
| ② 分镜 | `分镜/分镜.md` | ✅ 无错 | SCENE BIBLE 有空间锚：桌/落地窗/茶水台/沙发近门/台灯暖光从右/机位总锁/两人不并排 |
| ③ 视频提示词 | `分镜/视频提示词.md` | ⚠️ 写对但没被用 | S004 写了 `SUWAN perched on the edge of the sofa, LUCHEN moving a cooled paper cup aside at the tea counter` + Picture3 详尽几何 |
| ④ CSV→JSON | `out/shotlist.csv` + `H3-办公室-source-15镜.json` | ❌ 主因 | 细节全丢：Picture2=`on-screen speaker SUWAN`（无身份）、Picture3=`office scene plate`（无几何）、detailed_description=`Fixed camera + 台词` |

**致命模板 bug**：15 镜共 90 处 `[Shot N]` 全写成 `[Shot 1]`（装配 JSON 内 30 处）。等于告诉 H3「15 段都是第 1 镜开头」，镜次信息全丢。

#### 四、两个根因
- **根因 A（主因）· 装配层信息丢失**：`csv_to_timeline.py` 的 `PROMPT_SECTIONS` 原样搬运 CSV 六列、不增强。早期 CSV 用通用模板，没把分镜/视频提示词的空间站位写进去。沙发在哪、桌子多大、谁朝谁——约束根本没进 prompt。视频提示词.md 沦为存档，与出片底座是两套内容。
- **根因 B（放大器）· r2v 不锁空间**：`task_type=r2v`，`<Picture 1>` 只是「0 秒主体参考」，非 i2v 首帧锁定。每段独立采样、无绝对几何锚 → 逐镜漂移。25step 提画质遵循度，但不解决跨镜空间一致性。

三现象对应：沙发/桌子变 = A+B；女主背对 = A（起始帧站位全丢，模型自由联想）。

#### 五、预防 SOP（可复用，按优先级）
1. **CSV 六列写满具体锚，禁通用模板**
   - Picture2 写全身份：`LUCHEN, 29yo East Asian man, navy suit, brown tie, mid-length black hair, right silver ear-thread...`（禁孤立 `on-screen speaker`）
   - Picture3 写全几何：`desk frame RIGHT, window frame LEFT, tea counter side wall, sofa near door, lamp warm from RIGHT`
   - detailed_description 逐镜写动作朝向：`SUWAN perched on sofa edge, facing LUCHEN across desk, no files after S002`
   - `[Shot N]` 的 N 必须等于镜号——加断言拦截
2. **提示词单一事实源**：CSV 由视频提示词.md 生成，逐镜内容校验逐字一致，杜绝「写对了没用上」。
3. **场景几何绝对锚**：`sofa near the door` → `sofa at frame LEFT-BACK, one-third from left edge` + `35mm locked` + `desk 1.5m from camera`，每段复用同一串。
4. **r2v 空间一致性缓解**：同场景用同一张场景板；相邻段成组走 continuity 接力（现有 22 帧 overlap 只管运动连续不管几何）。**要像素级一致必须换 i2v / 首尾帧锁**（改 `2_工作流` 现役库再同步）。
5. **出片前 prompt 内容体检门禁**：断言 `Picture2 描述 > 80 字符`、`detailed_description 含该镜动作关键词`、`[Shot N]` 镜号匹配、无孤立 `on-screen speaker`。提交前拦住，而非出片 2 小时后发现。

#### 六、本次处置
- 用户中断 25step 出片（已出 6/15 段）并停 ComfyUI，未重启；6 段保留 `ComfyUI/output/minimax_seg_export/20261122_181644/` 供诊断，不作成片。
- 修复方向：丙方案——先修 `[Shot N]` 镜号 + Picture2/3 身份几何，快速验证 1-2 镜，再决定是否全量。


### 2.3 官方Ref2VA符合性对齐 20261130

> 原文件：`7_经验库/官方Ref2VA符合性对齐_20261130.md`（已移入 `_备份/历史内容/_备份-20261129-整合/`）

### 官方 Ref2VA 符合性对齐（2026-11-30 · r2v 副本全量逐条比对）

> 触发：用户要求「**再次检查是否 r2v 是否符合官方标准写的，不符合的都彻底修改。原则以官方为准**」。
> 范围：`1_AI漫剧全流程解决方案/2_R2V-全流程解决方案/AI漫剧全流程自动化方案/`（**fl2v 副本零改动**）。
> 权威基准：MiniMax 官方 `skills/h3-prompt-writing/references/ref-en.txt`（23,553 B，Full-Reference 模式）
> 与 `base-en.txt`（15,773 B，通用格式）+ `SKILL.md`（2,623 B）。
> 注：官方仓库只有 `ref-en.txt` / `base-en.txt` 两份参考文件，**没有** `ref-zh.txt` / `ref-ja.txt`（实测 404），
> 所以中文语境只能靠英文原文翻译对齐，不存在「官方中文版」可抄。

---

#### 36.1 官方六段结构与四类标签（一句话版）

| 段 | 官方职责 | 官方硬要求 |
|---|---|---|
| `subject_definitions` | 定义被引用内容及其标签 | 每个被追踪项**独占一行**，`<标签> is ...`；只用来定义内容的图**不得单独建条目** |
| `summary` | 概述任务类型、目标视频、主要引用关系 | **必须以方括号任务类型前缀开头**；不得引入新标签 |
| `retention_analysis` | 逐项说明保留/转移/复用关系 | **每个标签一行** + 官方位置标注 + 固定标记集；**禁写 `(Sx)`** |
| `detailed_description` | 播放顺序的视觉/动作/声音/对白 | 正文**英文**；`<d>[Language] ...</d>`；`(Sx)` 稳定声源；`[Shot 1]` 无时间戳、后续 `At MM:SS.mmm` |
| `overall_soundscape` | 全片环境声/物理声 | 1–4 句英文；**`N/A` 仅在明确要求全片静音时** |
| `non_diegetic_music` | 观众专属配乐 | 1–3 句英文；无配乐写 `N/A`；**完整对白不在这两段重复** |

四类标签（官方 §2）：

- `<Subject N>` = 从参考资产抽象出的**可见内容单元**（人/物体/场景/服装/道具/风格/动作…）。
  一个 Subject 可由多个资产定义；一个资产也可提供多个 Subject。
- `<Picture N>` = **具体目标帧/分镜规划锚**（首帧/关键帧/尾帧/编辑后关键帧/构图锚）。
  **只用来定义角色/场景/服装/风格的图不得单独建 `<Picture N>`**，须在该 `<Subject N>` 定义内部引用来源。
- `<Video N>` = **整段视频关系**（剪辑源/续接起点/运镜·剪辑·节奏·时序结构）。
  视频里被复用的人物/物体/场景/动作/效果**仍归 `<Subject N>`**。
- `<Audio N>` = 独立音频资产或参考视频的同步音轨。对应目标说话人时**复用该说话人全局 ID** 写 `<Subject N> (Sx)`，
  **不得在音频定义里另起编号**。`<Video N>` 与 `<Audio N>` 各自独立编号，索引不编码配对。

官方 summary 任务类型表（6 个，只能取这些）：
`keyframe completion` / `reference generation` / `video editing` / `video continuation` / `audio reuse` / `audio reference`。
多类型用 ` + ` 拼接且不重复。

官方 retention 标记集：
- 可见内容（Subject/Picture/Video）：`fully_preserved` / `partially_preserved` / `attribute_transfer` / `weak_reference`
- 音频（Audio）：`fully_copy` / `partially_copy` / `reference` / `weak_reference`

---

#### 36.2 比对结果：r2v 全目录 6 类不符合项

| # | 不符合项 | 官方条款 | 改法 | 落地文件 |
|---|---|---|---|---|
| 1 | `summary` 无方括号任务类型前缀 | §3 | 模板与门禁全改 | `shotlist_vibe_template.csv`、`check_prompt_content.py` 第 6 条 |
| 2 | `retention_analysis` 无官方位置标注、用全角 `；` 串行、标记集不全 | §4 | 模板改「每标签一行 + `(appears in [Shot N])`」；门禁第 7 条 | 同上 + `md_to_h3_lint.py` |
| 3 | `detailed_description` 用「」直引、无 `(Sx)`、无 `<d>[Language]`、正文夹中文 | §5.1/§5.4 | 模板全改；门禁第 9 条；**装配层加方言翻译** | `csv_to_timeline.py` |
| 4 | `<Video N>` 语义全目录缺失 | §2.3 | 手册 0.5 补四类标签表、0.6 补条款 | `H3-vibe-生产线操作手册.md` |
| 5 | 只用来定义内容的图被单独建成 `<Picture N>` 条目 | §2.2 | 模板改「在 `<Subject N>` 定义内 `as shown in <Picture 2/3/4>`」；门禁第 8 条 | 模板 + 门禁 |
| 6 | `<Audio N>` 未在定义/保留/正文三处一致绑定 `(Sx)` | §2.4/§4.2/§5.3 | 模板补 `<Audio N> is ... for <Subject M> (Sx)`；门禁第 10/12 条 | 模板 + 门禁 |

---

#### 36.3 关键设计：作者层按官方写，装配层做方言翻译

**这是本轮最关键的工程结论。**

- 官方要求对白写 `<d>[Language] 文本</d>` + `<Subject N> (Sx)`。
- 但经验库 11.5 已实测：本机 ComfyUI 导演台主提示词由 **Qwen3-VL 自由解析，不认 API 方言 `<d>`**，
  整句塞进 `<d>` 会出现「画面对了、台词没了」。

**解法：两层分工，不是二选一。**

| 层 | 载体 | 写法 | 门禁查哪层 |
|---|---|---|---|
| 作者层 | `shotlist.csv` 六段列 / N2 `视频提示词.md` | **官方形态**：`<Subject 1> (S1) ... says, <d>[Chinese] 让了。</d>` | ✅ 查这层 |
| 装配层 | `csv_to_timeline.py::build_prompt()` → `segment.prompt` | 翻译成本机方言：`台词逐字为：「让了。」口型与台词逐字精准对齐，吐字清晰、对白突出。` | 只做**可逆**翻译 |

开关：`--no-dialect` 关闭翻译（直连官方 API 方言的部署保留 `<d>` 原样）。

配套改动：段长 vs 台词朗读时长的核对改为**同时认 `<d>` 与「」两种写法**（`extract_dialogue_text()`）。

> 与既有经验的边界：经验库 11.5 说的是「生产提示词里不要留 `<d>`」——
> 本轮不是推翻它，而是把它**下沉到装配层**：生产提示词（`segment.prompt`）里仍然没有 `<d>`，
> 但**作者写的东西**是官方形态，门禁查的是官方形态。

---

#### 36.4 顺带修掉的两个真 bug（md_to_h3_lint.py）

1. **retention 拆条吞条目**：旧正则 `([^。]+)` 贪婪匹配，把「第一条之后的全部条目」都吞进第一条的 body，
   拆行后出现大段重复文本。现在改为**按标签位置切分**（`split_retention()`），body 到下一个标签为止。
2. **说话人 ID 推错**：旧代码用「Subject 编号」推 `(Sx)`（`sx = "S" + subject_no`）。
   EP001 里 `<Subject 1> (LINWAN, S2)` 会被推成 `S1` —— **声源 ID 全错**。
   现在改为**从 md 里的真实 `(Sx)` 取**（`<Subject N> (NAME, Sx)`），角色名也从 md 推导，不再硬编码 SHENYU/LINWAN。

> 附：`name_to_sx` 抽取时 `<Subject 1> (LINWAN, S2)` 的正则捕获到 `"LINWAN, "`（含逗号空格），
> 导致角色名比对失败、`<Audio N>` 绑不上说话人 → lint 报「`<audio 1>` must be cited at its actual English vocal/audio event」。
> 修法：`re.sub(r",\s*$", "", ...)` 去掉尾逗号。

---

#### 36.5 门禁升级：check_prompt_content.py（r2v 副本）

原 5 条断言保留并加严，新增第 6~12 条官方符合性断言：

| # | 断言 | 官方条款 |
|---|---|---|
| 6 | summary 方括号任务类型前缀 / 类型合法 / 不重复 / 不引入新标签 | §3 |
| 7 | retention 每标签一行 + 官方位置标注 + 标记集合法 + 禁写 `(Sx)` | §4 |
| 8 | `subject_definitions` 每标签独占一行；定义用图不建独立 `<Picture N>` 条目 | §2 |
| 9 | detailed_description 英文正文 + `<d>[Language]` + `(Sx)` + 时间戳 + 风格开场 + 词数 | §5 |
| 10 | `<Audio N>` 定义/保留/正文三处一致 + summary 音频任务类型唯一且兼容 | §2.4/§4.2/§5.3 |
| 11 | `overall_soundscape` 不得 `N/A`；两段句数 | §6 / §4.6-4.7 |
| 12 | `audio_tag` 列 ↔ `<Audio N>` 语义映射 | §3/§2.4 |

**镜号口径统一**（此前第 1 条「N 必须等于 shot_id 镜号」与生产实况冲突）：

- 新增 `--shot-index-mode single|group`，默认 `single`（每镜独立出片，只用 `[Shot 1]`）
- `group` = 整组 timeline，`[Shot N]` 的 N 必须等于段号
- 与 `check_castset_slot.py --shot-index-mode` 同口径；官方 base-en §4.2 明确 `[Shot 1]` = 开场镜且无时间戳

**词数口径**：官方 §5.2 说生成任务通常 350–500 英文词。本副本每段是**单镜独立生成**，
按官方「按信息负载分配细节 / 单镜不自动等于短描述」折算：
硬线 FAIL = **< 60 词**（官方完整示例里最短的单镜约 60 词）；350 词以下给 WARN 提醒。

---

#### 36.6 同步迁移的非 r2v 文件（生产档案 / 测试数据）

| 文件 | 改动 | 原因 |
|---|---|---|
| `5_漫剧/东方不败名场面-流程测试/shotlist.csv` | 5 行六段全量改官方形态；补 `[Shot N] At MM:SS.mmm` 切点时间 | 它是仓库唯一的多镜回归数据，新门禁必须能过 |
| `5_漫剧/WUXIAFLOW-流程测试/shotlist.csv` | 2 行同上 | 同上 |
| `5_漫剧/EP001-同学会暗恋/剧集/EP001/视频提示词.md` | **只加头部说明，不改正文** | 这是**已出片的生产记录**；改写它等于篡改「实际渲染时用的提示词」。新项目一律按 `shotlist_vibe_template.csv` 的官方形态走 |

两处测试数据的切点时间（24fps，按帧数累加）：
东方不败 S001 0s / S002 5.167s / S003 9.417s / S004 15.083s / S005 20.042s；
WUXIAFLOW S001 0s / S002 5.167s。

---

#### 36.7 官方条款 → 本副本门禁对照表（速查）

| 官方条款 | 门禁函数 | 文件 |
|---|---|---|
| §2 四类标签语义、来源引用不建独立条目 | `official_subject_definitions()` | `h3_lint/check_prompt_content.py` |
| §2.4 `<Audio N>` 绑定 `(Sx)` | `official_subject_definitions()` + `official_audio()` | 同上 |
| §3 summary 任务类型前缀 | `official_summary()` | 同上 |
| §4 retention 形态 + 标记集 | `official_retention()` | 同上 |
| §5 正文英文 / `<d>` / `(Sx)` / 时间戳 / 词数 | `official_detailed_description()` | 同上 |
| §6 音频段句数与 `N/A` | `official_audio_sections()` | 同上 |
| §3/§2.4 `audio_tag` 映射 | `official_audio()` | 同上 |
| 字段名单独占一行 | `build_prompt()` | `csv_to_timeline.py` |
| 官方 `<d>` → 本机方言 | `render_dialect()`（`--no-dialect` 关闭） | `csv_to_timeline.py` |
| 六段形态 → lint 视图 | `build_english_block()` / `split_retention()` | `h3_lint/md_to_h3_lint.py` |

---

#### 36.8 验证结果（2026-11-30）

| 项 | 结果 |
|---|---|
| `check_prompt_content.py shotlist_vibe_template.csv`（single） | PASS（仅 2 条词数提醒） |
| `check_prompt_content.py 东方不败 shotlist.csv --shot-index-mode group` | PASS（仅 5 条词数提醒） |
| `check_prompt_content.py WUXIAFLOW shotlist.csv --shot-index-mode group` | PASS（仅 2 条词数提醒） |
| `check_segment_length.py`（模板） | PASS |
| `csv_to_timeline.py --check-only`（模板 + 两个测试 CSV） | 0 ERROR |
| `h3_regression_tests.py` | PASS |
| `md_to_h3_lint.py … --lint`（EP001 5 个 unit） | h3_prompt_lint PASS + h3_unit_lint PASS |
| r2v 副本 37 个 py 全编译 | 全通过 |
| **fl2v 副本改动文件数** | **0**（md5 逐文件比对） |

---

#### 36.9 遗留与后续

1. **EP001 已出片提示词不回改**（生产记录不可篡改）；若要重出 EP001，按 `shotlist_vibe_template.csv` 的官方形态重写 CSV。
2. **官方 `ref-zh.txt` / `ref-ja.txt` 不存在**（实测 404），中文侧只能自译，无官方中文基准可对。
3. **词数区间**按「单镜独立生成」折算成硬线 60 词 + 350 词提醒；若某项目改成整段多镜一次生成，应把硬线提到 350。
4. `h3_prompt_lint.py`（tudou 契约校验器）本轮**未改**：它要求的「所有被引用标签都要有独立定义行」比官方更严，
   而 r2v 当前模板里 `<Picture 2/3/4>` 只在 `<Subject N>` 定义内被引用、**不单独列条目**（官方 §2 推荐形态）——
   该 lint 跑的是 lint 视图（由 `md_to_h3_lint.py` 从 md 生成，md 的 `<Picture N>` 仍是独立行），当前不冲突；
   若将来 md 也全面改成官方形态，需同步放宽这条。

---

## 三、r2v 专属速查铁律（2026-11-29 归纳 · 详情见上文）

| # | 铁律 | 出处 |
|---|---|---|
| 1 | **物理四槽固定**：`refs[0..3]` = 每镜帧 / 角色板 / 场景板 / 服装站位板；提示词层与挂图层**解耦** | §34 / 一 |
| 2 | **提示词层用官方语义**：角色/场景/服装板记作 `<Subject N>`，在定义内写 `shown in <Picture 2/3/4>`；`<Picture 1>` 只是**软帧锚**，不是像素首帧 | §34 / §36 |
| 3 | **只用来定义角色/场景/服装/风格的图，不得单独建 `<Picture N>` 条目** | §36.1 |
| 4 | **`global.prompt` 必须配 `commonEnabled=true` 才生效**；且 global 只写场景几何，站位动作写段级 | §2.3 / §18.6 |
| 5 | **段长 ≥ 台词朗读时长**；对白镜必须 25step + 参考音色（4 步会致对白空白） | §2.4 |
| 6 | **r2v 认不住参考脸**（机制决定，非调参可救）；FaceRefine 也救不了 → 身份必须后处理 | §27.6 / §27.7 / §28.3 / §28.6 |
| 7 | **r2v 空间一致性靠「同场景板 + 连续段」**；要像素级一致须换 i2v / 首尾帧锁任务类型 | §18.2 / §18.4 |
| 8 | **官方六段式硬约束**：`summary` 方括号任务类型前缀、`retention_analysis` 每标签一行 + `(appears in [Shot N])`、`detailed_description` 英文正文 + `<d>[Language]` + `(Sx)`、`<Audio N>` 三处一致 | §36.1 |
| 9 | **作者层按官方写，装配层做方言翻译**：作者写 `<d>[zh]`，装配层 `render_dialect()` 转本机导演台方言，`--no-dialect` 可关 | §36.3 |
| 10 | **镜号双口径**：`single` 模式每镜独立出片（只用 `[Shot 1]`，官方语义 = opening shot）；`group` 模式 N 必须等于段号 | §36.5 / 公共库 §10.2 |

> 公共条目（分镜/静帧/锁脸/TTS 引擎/剪辑/门禁链）不在此表，请查 **[公共经验库](工作流优化经验库.md)**。
> **与 fl2v 库规则不互通**，冲突时以官方 `官方参考/ref-en.txt` 为准。

---

## 四、ComfyUI 第三方仓库本地补丁（2026-11-30 · `<d>` 方言的承重依赖）

> 位置：`2_工作流/02-漫剧/02-H3漫剧流程/03-公共/ComfyUI补丁/`（只存 .patch，不存被改文件本体）

### 4.1 为什么要在主库存补丁

ComfyUI 是**第三方上游仓库**（`remote = github.com/Comfy-Org/ComfyUI`），
按项目规则**不擅自改动第三方仓库、不向上游推送**。
但整合包工作区里有 2 处本地改动，其中 1 处**承重**——重装整合包就丢。
故把 diff 导出成 .patch 存主库留档，可随时 `git apply` 复现。

### 4.2 `minimax.py` 补丁（★ 承重，勿删）

给 MiniMax H3 的 Qwen3-VL tokenizer 补 7 个 special token：
`<d>` `</d>` `<|cutoff|>` `<|lyrics_start|>` `<|lyrics_end|>` `<|caption_start|>` `<|caption_end|>`

**实测验证（2026-11-30，`D:/ComfyUI-aki-v3.2/python/python.exe`）**：

| 检查项 | 结果 |
|---|---|
| 补丁前 `<d>` | `None`（不在 vocab） |
| 补丁后 `<d>` / `</d>` | **151669 / 151670**，与补丁硬编码 id **完全吻合** |
| 分词 | `他说 <d>[Chinese] 让了。</d> 结束` → `<d>`/`</d>` 各自成**单个 token**，未被切碎 |
| 边界安全 | tokenizer vocab 151669→151676；嵌入表 `model.embed_tokens.weight` = **[151936, 5120]** → 最大 id 151670 < 151936，**不越界** |

**丢失后果**：`<d>` 被切成碎片 token → 对白边界丢失 → 表现是「画面对了、台词没了」。
这与本库 §5.1「本机 ComfyUI 不认 API 方言 `<d>`」是**两件事**：
那条讲的是**导演台主提示词由 Qwen3-VL 自由解析**（所以生产 prompt 走「台词逐字为」方言）；
这条讲的是**tokenizer 层 `<d>` 是否被整体识别**（官方形态部署 / 直连 API 时才用得上）。
两者不冲突，**不要混为一谈**。

### 4.3 `memory_management.py` 补丁（非承重，可删）

2026-11-28 排查 `aimdo VRAM Allocation failed` 时加的 `_lg.error` 调试日志（`[AIMDO-DBG]`）。
排障已结束（结论：fl2v 8step turbo LoRA 配 ref2va 会触发 aimdo 分配失败，
本机 fl2v 走「无 LoRA + 12 步」路线），日志无保留价值。
补丁留档只为**复现排障现场**。

### 4.4 ComfyUI 升级禁忌

本机 `master` **落后上游 17 个提交**，上游后续有
`Support int8_convrot VAE (#15334)`、`Fix MiniMax H3 latent noise mask sampling (#15322)` 等修复。
**不要盲目 `git pull`** —— 会与整合包本地改动冲突。
正确顺序：先 `git stash` 本地改动 → pull → 再 `git apply` 本目录补丁 → 验证 `<d>` token 仍为 151669。

### 4.5 GUI 副本不入 ComfyUI 仓库

`ComfyUI/user/` 被 ComfyUI 仓库 `.gitignore` 第 20 行 `/user/` 排除，
所以 `user/default/workflows/` 下的 GUI 副本**不随 ComfyUI 提交**。
权威库是 `2_工作流/`，GUI 副本靠「权威库 → 工作流底座 → GUI」三处同步维护。


---

## 五、插入镜落地：r2v 侧曾会静默吞掉插入镜（2026-11-30 第十轮）

### 5.1 问题

上一轮给东方不败出了「S003B 手部特写插入镜」方案，但只覆盖了 fl2v 路线。
把同一方案拿到 r2v 路线走一遍，发现 **r2v 装配器会把插入镜的字母后缀抹掉**：

```python
# 旧实现（r2v csv_to_timeline.assemble_per_shot）
sid_num = re.sub(r"\D", "", r["shot_id"]) or r["shot_id"]
target = out_dir / f"SHOT-{sid_num.zfill(3)}.json"
```

| shot_id | r2v 旧行为 | 后果 |
|---|---|---|
| `S003` | `SHOT-003.json` | — |
| `S003B` | **`SHOT-003.json`** | **与母镜同名 → 插入镜覆盖母镜** |

叠加第二处：r2v `preflight` 原本**只查 `shot_id` 字符串重复**，
`S003` 与 `S003B` 是两个不同字符串 → 查不出撞名。

**为什么这是最危险的一类缺陷**：文件覆盖**不报错**。
报错会停下来，覆盖不会——它一路跑到成片才发现少了一镜。

### 5.2 根因

fl2v 侧在 2026-11-30 P1-6 已修过同一问题（引入 `safe_shot_key()`），
但 **r2v 副本没跟上**——两套装配器是两份独立文件，改一处不会自动同步。

> **教训**：同一份逻辑在两条路线各存一份时，**修一条必须核对另一条**。
> 本条与本库 §19「两套方案的规则不同源」是**同一类问题的两面**：
> 不是"规则该不该相同"，而是"**代码会不会漏改**"。

### 5.3 修法

1. `pipeline_common.py` 新增 `safe_shot_key()`（与 fl2v 侧同规则：
   数字补 3 位 + 保留字母后缀）。
2. `assemble_per_shot()` 改用 `safe_shot_key()`。
3. `preflight()` 增加**安全化镜号去重**：`S006B` 与 `S006-B` → 都归一为 `006B` → 报 ERROR。

### 5.4 反向验证（真数据）

| 验证 | 期望 | 实测 |
|---|---|---|
| `S006B` + `S006-B` | 报镜号撞名 | ✅ 报「安全化镜号 006B 与前面镜重复」 |
| `S006` + `S006B` | **不**误报 | ✅ 未误报 |
| 修后命名 | `S003B` → `SHOT-003B.json` | ✅ |

### 5.5 顺带补齐：r2v 侧站位契约门禁（原本整套没有）

核对发现 r2v 侧**完全没有**站位契约这一套：

| 项 | fl2v | r2v（补之前） |
|---|---|---|
| `blocking.py` | 有 | **无** |
| `h3_lint/check_blocking.py` | 有 | **无** |
| CSV 模板 `blocking` 列 | 有 | **无** |
| 装配器 preflight 站位体检 | 有 | **无**（`anchor` 出现 0 次） |
| `run_quality_chain` CSV④ | 有 | **无** |

即 r2v 路线下"站位经常不对"在出片链路上**毫无拦截**——
而插入镜换机位（左右合法互换）恰恰是站位契约最该管的场景。

**已移植**（`blocking.py` 与 `check_blocking.py` 两文件 MD5 与 fl2v 侧一致，
`blocking.py` 是**两路线共用**的纯解析模块，无路线分支、无外部依赖）：

- CSV 模板补 `blocking` 列（19 → 20）
- `build_prompt()` 注入 `blocking:` 坐标（r2v 语义与像素双约束 → 两侧同源）
- `preflight()` 接入站位体检
- `run_quality_chain` 新增 CSV④ 阶段

**反向验证**（东方不败真数据 5 镜）：原数据 PASS；
造错 ×3（左右对调 / 删 anchor / 格式错）全 FAIL；
正解（插入镜换机位，左右互换 + anchor 不变 + angle PROFILE）PASS。

> ⚠️ **blocking 列格式必须带 `frame` 关键字**：
> `'<角色名> frame LEFT foreground ...'`。
> 漏掉 `frame` → 解析不出任何站位项 → 报"格式错"。
> 这是移植时最容易踩的一步。

### 5.6 明确**不是**漂移的一处

r2v 侧**没有** `check_camera_craft.py`（电影运镜体检）是**刻意的**：
r2v 的节奏靠**景别阶梯**不靠运镜，按 r2v 规则**不移植** fl2v 的运镜多样性检查。
r2v 侧的对应物是 `check_shot_size_ladder.py`（景别阶梯 + 缺特写落点 + `--allow-single-size` 降级）。

**不要**把这个差异当"漏改"去补齐——那是本库 §19 说的"规则不同源"，
补了反而会让 r2v 按 fl2v 的规则判。

### 5.7 完整对照文档

见 `2_工作流/02-漫剧/02-H3漫剧流程/插入镜出片调整方案-fl2v与r2v对照.md`。

### 5.8 EP01 竖屏整片复核（2026-12-07，来吧奶爸）

- **问题**：4step 快出预览跑完整 13 段（50.8 分钟），出片后的画面与合并片都不能直接用于审片。
- **根因与复核**：
  1. **4step 画面也崩坏（新）**：权威库此前只记「4step + generate 对白语义崩坏」，本次实拍确认**画面同样严重失真**——人物形变、重影、参考图杂物（尿布台/奶瓶/行李箱）乱入、多手多脸，抱娃站位完全读不出。**4step 只能验连通性（段数/时长/能跑通），不能审站位/动作/身份**；视觉审片必须上 25step。
  2. **SaveVideo 尾段坑再次复现（复核，非新坑）**：13 段分片齐全（`/minimax_seg_export/<时间戳>/seg_0000~0012.mp4`），SaveVideo 合并片却只有 136 帧 / 5.667s（≈1 段）——与本库 §1.2、§28 的「尾段归档版只落一段、正片取 seg_*.mp4」完全一致。ffmpeg `-f concat -c copy` 拼出 73.2s 全片。拼接脚本固化在项目工作区 `concat_segs.py`。
  3. **API 提交 LoRA 回填生效**：`LoraLoaderModelOnly` 的 lora_name/strength_model 从 GUI `widgets_values` 回填为 4step turbo（默认 8step 会让预览档失效）。
- **状态**：✅ 4step 定位为连通性验证档；25step 正式片待跑。
- **验证方式**：抽 seg_0000/0004/0008/0010/0012 代表帧核对；整片用 ffmpeg 拼接后核时长=73.2s、段数=13。
### 5.9 EP01 25step 前 30s 试跑复核（2026-12-07，来吧奶爸）

- **跑法**：final 卡复制为 `H3-来吧奶爸_EP01-r2v-竖屏_final-前30s试跑.json`，只改 timeline `runSelectEnabled=True` + `runSelection=[0..5]`（前 6 段 29.75s），原 final 零改动；API 提交（prompt_id=ba3f25bf），LoRA 回填 25step，用时 57.8 分钟。
- **结论（对比 §5.8 的 4step）**：
  1. **25step 画面质量达标**：人物形变/多手多脸消失，S001 标题字「几点喂的…第 3 次答不上来了」甚至被模型正确渲染进画面；抽 12s 特写、16s 厨房、20s/26s/31s 站位帧全部干净，可正常审片。
  2. **音轨生效**：`output.audioMode=generate` 出 32kHz stereo AAC，全片 mean −18.4dB / max −0.5dB、无静音段——4step 那次「无声+嘈杂」是低步数导致，不是链路问题。
  3. **新风险：双人类参考图的瞬时复制**：S003（挂 `爸妈_双人定妆板` + `一家三口_服装站位板`，两图各含两人）在 ~14s 出现约 1–2s 的「两个爸爸+两个妈妈」复制帧，前后秒（12s/16s）干净。属双人类参考被实例化多份的瞬时抖动，复核时对**挂双人板镜次**逐段抽中段帧检查。
- **归集**：SaveVideo 合并口仍只落首段（1.3MB），真实分段 `minimax_seg_export/20261207_125253/seg_0000~0005` 齐全，concat 拼成 `EP01-正式25step-前30s试跑.mp4`（33.5s/12.5MB）。注意 concat_segs.py 输出名为固定值，换档后须改名，勿覆盖上一档拼接片。
- **状态**：✅ 前 30s 试跑通过；剩余 7 段可直接用 final 卡整片跑（runSelect=False）。
### 5.10 generate 档对白上限实锤（2026-12-07，来吧奶爸 EP01 前 30s 试跑）

- **现象**：25step 试跑片用户审片发现三症状——对白内容不对（说出的词与剧本不符）、口型与说话不同步、出现非对白的多余语音。
- **排除装配层**：逐段核对卡内提示词，对白以 MD 方言 `台词逐字为：「X」` 内嵌在 detailed_description，文本与剧本逐字一致（段1「宝宝上次几点吃的？」等），无错漏。三症状均为 H3 generate 档模型端上限，非配置错误。
- **根因**：generate 档由模型按提示词自由生成语音，只能**锁定音色**（参考音色生效，全片有声无静音），不能**锁定台词内容与口型对位**——与 03-配音流水线项目经验文档预判一致（「只有需要逐字贴真声、口型 100% 对位才上 source 档」）。
- **两条路线定界**：
  1. generate 档（现状）：画面+音色参考出片快，音频只能当**临时参考音**，适合表演/站位审片；
  2. source 档（成片路线）：IndexTTS2 逐句合成真声 → voice_pipeline 按时间轴拼轨 → H3 以音轨为输入（`Audio: fully_copy`）生成对口型画面，台词逐字、口型对位、无幻觉语音。source 装配路径此前已验证（CSV 体检 0 错误、拓扑一致、逐段校验 ALL PASS），段长按音轨重算（不同于 generate 的 119 帧等长网格）。
- **复用结论**：**generate 档音频一律视为临时参考音，不进成片**；成片必须走 source 档配音流水线。画面路线（r2v 参考栈）两档通用，S003 单段重跑结论不受影响。
### 5.11 H3 种子确定性与坏段重骰（2026-12-07，来吧奶爸 EP01 全段审计）

- **种子位置（实锤）**：H3 导演台节点的 seed 在 `widgets_values[4]`（基础 seed，= CSV 首行 seed），`widgets_values[5]` 为控制模式（本卡 `fixed`）。**timeline JSON 的 gen 段为空，seed 不在 timeline_data 里**；导演台内部按「基础 seed + 段序号」派生各段 seed（CSV 每行 seed=101001+行号只是记账同源）。
- **同配置重跑=逐帧复现**：S003 单段重跑（runSelection=[2]，其余零改动）产出的 seg_0002 与上次 **MD5 完全相同**——fixed 模式下重跑不是重骰。**坏段重骰必须改 widgets_values[4]（基础 seed 换代，如 101001→102001）**；只跑坏段（runSelection）时改基础 seed 不影响未跑段的既有产物。
  > 📌 **边界补充（2026-12-08，见 §5.22）**：本条"逐帧复现"成立的前提是**同一本地栈**（同权重/同注意力实现/同配置）。官方"种子不保证完全相同"针对的是跨 checkpoint/跨注意力实现/换硬件/云端 API 等**跨实现**场景，与本条不矛盾。另："多次出片内容都不一样"的真因是**本项目一直在换 seed 和改 global.prompt**，不是同配置重跑失控。
- **全段审计结果（25step 前 30s 试跑，逐段×3 帧探针）**：
  1. S001（段0）坏：~3s 起「2爸+2妈」复制 + **模型自发编造多集钩子标题卡**（1几点喂的→3拉了几次→4转奶怎么转，抖音封面风蒙太奇）。标题卡文字**不在任何参考资产里**（逐张核过起始帧/定妆板/场景板/服装板均无文字），系 H3 短剧先验自发幻觉——「拉了几次/转奶第几天」正是喂养类短剧最高频钩子话术。提示词已写 `no on-screen text` 但压不住。
  2. S003（段2）坏：~2.5–4.5s 拼贴复制（两个动作态的爸+两个妈）。
  3. S002/S004/S005/S006 干净。
- **复用结论**：① 审片必须**逐段抽探针帧**（每段首/中/尾三点），单点抽样会漏；② 坏段处理=换基础 seed 单段重骰→MD5/抽帧验收→按段号拼接替换；③ 标题卡/字幕一律**后期贴**，成片验收时把生成端任何叠加文字都当缺陷；④ 同栈不同段一崩一净 → 崩坏是 seed 相关的概率事件，不是资产或提示词错误，别改资产，重骰即可。（⚠️ ④ 已被 §5.20 证伪，见下方更正）

> ⚠️ **2026-12-07 23:17 更正（见 §5.20 单变量对照实验）**：本条观察到的「标题卡/复制」现象成立，但**归因已被推翻**。真凶是装配层把整份 `006-视觉设定.md`（3371 字）原文塞进 `timeline_data.global.prompt`，其中「四集封面文案」表（L92–95）列着四集台词含「新旧奶粉各冲几勺？」；H3 把 global.prompt 当**全局台词库+画面指令**，造成标题卡、串台、自烧字幕与人物复制。**铁证：所有 generate 档重骰卡（seed 101001/102001/103001/104001/105001/106001）global.prompt=3371 全污染；两张 source 档卡 global.prompt=0。** 换 seed / 减参考栈 / 加负向词只是随机波动或治标，根治＝清空 global.prompt 只留风格锚点。

### 5.12 修正 §5.11④：换种子治不了人物复制（2026-12-07，来吧奶爸 EP01 重骰实测）

- **实测**：基础 seed 101001→102001 重骰 S001+S003 两段：
  1. ✅ **假标题卡被治好**——新 S001 两处探针帧均无叠加文字（旧 seed 下 0.8s/3.0s 各有一张钩子标题卡）。标题卡蒙太奇确属 seed 相关的随机幻觉。
  2. ❌ **人物复制原样复现**——新 S001 ~3s 仍「2爸+2妈」（站着的爸+趴沙发上的爸+抱毛巾的妈+抱娃的妈），新 S003 全段仍多出一个抱臂妈（前后景两个妈）。两个不同 seed 同一崩法。
- **修正结论**：人物复制**不是 seed 概率事件，是系统性多参考实例化**——崩法与镜次内容强相关：崩的两镜（S001/S003）都是「人物有状态变化/双拍」镜（问答推进、位置移动），模型把含人参考图（起始帧 2 人 + 服装站位板 2 人 + 定妆板 1-2 人）的各套人物**同时实例化成多个时刻的拼贴**，复制的"第二套人"还带着邻镜的道具语境（尿布/毛巾/本子）。不崩的镜（S002/S004/S005/S006）多为单拍静态镜。
- **修法方向（待验证，按优先级）**：
  1. **减含人参考**：人物镜在「起始帧」与「服装站位板」二选一挂载（二者锚定同一批人，各含 2 人是复制源）；保起始帧（构图）+ 单人定妆板（身份）+ 场景板。
  2. 负向提示词加 duplicate people / cloned persons / extra copies of the same person 类词。
  3. 都不行再考虑把双人定妆板降级为单人板+口播描述。
- **复用结论**：坏段处理流程改为「先辨型」——**标题卡/杂物类随机幻觉 → 换 seed 重骰；人物复制类系统性崩坏 → 改参考栈**，换 seed 无效。（⚠️ 此辨型结论已被 §5.20 证伪，见下方更正）

> ⚠️ **2026-12-07 23:17 更正（见 §5.20 单变量对照实验）**：本条观察到的「换 seed 后标题卡消失、复制仍在」现象成立，但**归因已被推翻**。标题卡不是「seed 相关的随机幻觉」、复制也不是「系统性多参考实例化」——真凶是 `timeline_data.global.prompt` 被塞入整份 `006-视觉设定.md`（3371 字，含四集台词表），H3 把它当全局台词库+画面指令。**铁证：所有 generate 档重骰卡（seed 101001/102001/103001/104001/105001/106001）global.prompt=3371 全污染；两张 source 档卡 global.prompt=0。** 换 seed / 减参考栈 / 加负向词只是随机波动或治标；清空 global.prompt 后同 seed 标题卡、串台、复制一并消失。

### 5.13 复制根因终判：短剧钩子蒙太奇先验（2026-12-07，来吧奶爸 EP01 第三轮重骰）

- **减含人参考无效（修正 §5.12 修法①）**：S001 参考栈减到 3 个人实例（起始帧 2 人 + 爸爸单人定妆板 1 人 + 无人场景板，服装站位板已摘），seed 换代 103001 重骰——**复制原样复现**（3.0s/4.0s 仍 2 爸 2 妈）。参考栈数量不是驱动因素。
- **关键证据——跨镜同蒙太奇**：新 S003（seed 103001）的 4.0s 帧与 S001 的 3.0s 帧是**几乎同一个发明场景**：尿布台 + 左「毛巾/尿布妈」+ 右「抱娃妈」+ 中间懵爸 + 桌上本子软尺体重秤 + 钩子标题卡。这两个镜次的提示词内容完全不同（S001=抱娃被问、S003=双人问答），模型却渲染了同一套画面——**抖音奶爸短剧「冷开场钩子蒙太奇」先验强侵入**：懵爸站在尿布台前、被两个时刻的妈妈夹击、叠钩子字幕，是这类短剧最高频的开场模板。钩子卡还会跨镜漂移（S003 里渲染出 S001 的钩子文案）。
- **现行修法（组合拳，验证中）**：
  1. 负向提示词追加：`重复人物，画面中出现多个相同人物，人物复制，多套人物同时出现，字幕，标题文字，贴片文字，花字`；
  2. 正向 detailed_description 在 `no on-screen text.` 后插硬约束段：Exactly one father and exactly one mother appear in the frame for the entire take / one single continuous real-time moment: no montage, no flash-forward, no hook sequence / All actions happen strictly in temporal order, never rendered as parallel copies。
  3. seed 再换代（104001），单变量对照前两轮。
- **方法论沉淀**：AI 短剧模型对「爆款模板」先验极强，提示词层面的场景描述**压不过**训练数据里的钩子蒙太奇；对抗顺序应为 ①负向词封堵表象（复制/文字）→ ②正向硬约束声明时空连续性 → ③仍不行则考虑画面描述改写规避「多时刻同框」的语义引力（如把「问答推进」改为单一动作锚点）。（⚠️ 此归因已被 §5.20 证伪，见下方更正）

> ⚠️ **2026-12-07 23:17 更正（见 §5.20 单变量对照实验）**：本条观察到的「跨镜同蒙太奇、钩子文案跨镜漂移」现象成立，但**归因已被推翻**——不是「抖音奶爸短剧冷开场钩子蒙太奇先验强侵入」，而是 `timeline_data.global.prompt` 被塞入整份 `006-视觉设定.md`（3371 字，含四集封面文案/台词表），H3 把它当**全局台词库+画面指令**，故不同段提示词也会渲染同一套「钩子」画面并互相串文案。**铁证：所有 generate 档重骰卡（seed 101001/102001/103001/104001/105001/106001）global.prompt=3371 全污染；两张 source 档卡 global.prompt=0。** 换 seed / 减参考栈 / 负向词 + 正向硬约束只是随机波动或治标，清空 global.prompt 才是根治。

### 5.14 空窗假说实锤：source 档根治钩子蒙太奇（2026-12-07，来吧奶爸 EP01 四轮对照终审）

- **四轮对照数据**（同为 S001/S003 两坏镜，同挂参考栈）：
  | 轮 | 音频档 | 约束 | 结果 |
  |---|---|---|---|
  | 1-2 | generate | 无 | 复制+钩子标题卡全崩 |
  | 3 | generate | neg防复制/防文字+pos单实例 | 文字消失✅、复制仍在❌ |
  | 4 | **source（fully_copy 真声）** | 同第3轮 | **全段 6 探针帧零缺陷**✅ |
- **空窗假说**：generate 档蒙太奇的漂移起点 ≈ 剧本台词说完之时（S001 一句≈1.5s → 2-3s 崩；S003 两句≈3.5s → 4s 崩）。模型把剩余时长用「自由发挥音频+钩子蒙太奇画面」填满。source 档音轨被逐句真声对白占满（fully_copy），**先验没有空窗可发挥**，画面被锁死贴真声口型——蒙太奇、复制、标题卡一次性根治。（⚠️ **当时的猜想，真因见 §5.20**——见下方 23:17 更正）
- **防复制约束的正向价值保留**：generate 档下约束治不了复制但治得了文字（第 3 轮无标题卡）；source 档下约束与真声双保险。**正式卡保留 neg 防复制/防文字词 + pos 时空连续性约束**。
- **方法论终稿**：含对白的 r2v 项目**直接走 source 档**（IndexTTS2 真声 → voice_pipeline 拼轨 → fully_copy），generate 档只作表演/站位审片的临时参考；不要在 generate 档上反复重骰对抗先验。（⚠️ 走 source 档的结论仍对，但理由已更正，见下方 23:17 批注）

> ⚠️ **2026-12-07 23:17 更正（见 §5.20 单变量对照实验）**：本条四轮对照的现象成立——source 档确实根治复制/标题卡，但**机制解释「空窗假说」应降级为「当时的猜想」**。source 档根治的**真因是 `global.prompt=0`**（两张 source 档卡未注入设定文档，global.prompt=0）；不是「音轨被真声占满、没有空窗可发挥」。同 seed=106001 的 generate 档卡仅清空 global.prompt（3371→147 字）即同样零字幕、零复制、零串台，证明与音频档无关。**铁证：所有 generate 档重骰卡（seed 101001/102001/103001/104001/105001/106001）global.prompt=3371 全污染；两张 source 档卡 global.prompt=0。** 换 seed / 减参考栈 / 负向词只是随机波动或治标。走 source 档作为成片路线仍成立，但那是因为逐字真声，不是因为「占满空窗」。

### 5.15 音色到口型的完整链路定界（2026-12-07，来吧奶爸 EP01 source 正式片）

- **source 档不是「渲染时实时生成语音」，是两步离线+直灌**：
  1. **IndexTTS2 离线克隆合成**：参考音色 wav（爸爸=男-温柔清亮、妈妈=女-软萌口播）→ 声音克隆逐句合成真声。台词逐字、情绪处方、语速在合成时全部锁死；seed 按 line_id 派生，**单句可重跑不变其他句**。
  2. **H3 原声直灌**：切段音轨挂进段（audioMode=source、Audio: fully_copy），H3 **不生成任何语音**，只生成贴真声口型的画面。
- **三档对照表**（回答「参考音色到底锁住了什么」）：

  | 档 | 音色来源 | 台词内容 | 口型 |
  |---|---|---|---|
  | generate | H3 用参考音色实时生成 | ❌ 模型自由发挥，说错词、幻觉语音 | ❌ 对不上 |
  | source | 参考音色克隆，合成后直灌 | ✅ 逐字锁定 | ✅ 贴真声生成 |

- **职责边界**：参考音色在 source 档的作用点是 **IndexTTS2 的克隆源**（进 TTS 侧），不是 H3 的 refAudios 音色参考（refAudios 在 source 档只承载已合成的切段真声）。调音色/情绪/语速 → 改配音本重合成对应句；调口型对位 → 重切该镜音轨 + 单段重跑。两层完全解耦，互不牵连。
- **复用结论**：排查「对白不对/口型不齐」先分层定位——台词错 → 配音本/合成层；音色不像 → 克隆源 wav；口型不齐 → H3 生成端（音轨占满度、段长网格）。别在 H3 侧反复重骰去修 TTS 层的问题。

### 5.16 source 档成片时长膨胀：H3 每段固定 +0.5–0.71s（2026-12-07，来吧奶爸 EP01 正式片）

- **现象**：17 段 timeline 理论 1713 帧 = 71.4s，concat 成片实测 **81.69s**，多 10.3s。
- **根因**：H3 引擎每段输出比 `length_frames/24` 固定多 **0.5–0.71s**（17 段逐段实测，短段 +0.5s、长段 +0.71s，三段抽样一致）。generate 档试跑同样有此现象（119 帧理论 4.958s → 实测 5.667s，+0.71s）——与音频档无关，是 H3 段封装的固定尾帧/缓冲。音轨随时长同步延伸（fully_copy 轨被拉满段时长），不成静音。
- **影响与处置**：① 台词逐字与口型对位不受影响（音轨随段同步）；② **成片时长不可按 timeline 理论值写死**，交付前必须 ffprobe 实测；③ 需卡总时长的项目（如 45s 硬指标），在 timeline 设计阶段按每段 +0.6s 预留，或剪辑端按节拍裁尾。
- **验收数据**：mean −20.8dB / max −4.5dB，无 ≥1.2s 静音段；17 段逐段三点探针零复制、零蒙太奇、零标题卡。

### 5.17 对白念错/多说话/嘴空转的真正根因：卡内提示词用了本机方言而非官方 `<d>` 标签（2026-12-07 重大修正）

- **推翻前判**：§5.10「generate 档模型上限锁不住台词」结论**错误**——未查官方文档就下的结论。查官方权威库 `官方参考/ref-en.txt` L5/L220/L274 与 `base-en.txt` L129：
  - 「Write dialogue and lyrics as `<d>[Language] ...</d>`」
  - 「Inside `<d>`, include only the language tag and the actual user-provided spoken content. **Preserve every original word and punctuation mark verbatim; do not translate or rewrite them.**」
- **实证根因**：逐段导出卡内 prompt，台词是**本机导演台方言** `台词逐字为：「宝宝上次几点吃的？」口型与台词逐字精准对齐，吐字清晰、对白突出。` 夹在英文描述中，**4 段全部没有 `<d>` 标签**。H3 模型根本不认识这段中文是指令性台词，只当普通描述短语，于是自由发挥——念错词、多说话、话完嘴继续动。**方言是给本机 lint 看的（MD 层），CSV 侧才转 `<d>`（官方层），但真正喂给模型的是卡内 prompt——装配时没有做 MD→官方 的转换，把方言直接灌进了 H3。**
- **官方解法（三件套，缺一不可）**：
  1. **对白标签**：`<d>[Chinese] 逐字台词</d>`，说话人绑定 `(S1)/(S2)` stable ID，台词原文逐字进标签
  2. **闭嘴约束**（官方 README 案例原句）：`Exactly as his voice stops, his lips meet in a relaxed, peaceful smile, and his jaw ceases speaking motion.` —— 治「话说完嘴还在动」
  3. **静音镜约束**：无对白段写 `lips remain completely closed, no dialogue, no narration`（社区实测可降幻觉 80%+）
- **官方/社区共识**：H3 原生音画一体对提示词格式极敏感；官方与 Comfy 团队直播明确「音频作 reference + prompt 引号写台词并放进对应镜头描述」可显著提升对白稳定性。台词严谨度要求高时**双保险**：官方 `<d>` 标签 + source 档 fully_copy 真声。
- **修正后的行动**：① 装配脚本必须在写入 H3 卡前把 MD 方言 `台词逐字为：「X」…` → `<d>[Chinese] X</d>`；② 每段对白后补闭嘴约束；③ 无对白镜补闭嘴声明；④ 20s 官方格式验证卡提交中（`H3-来吧奶爸_EP01-r2v-竖屏_generate-官方d标签20s.json`）。
- **复用结论**：**「r2v 念错台词」先查卡内 prompt 有没有 `<d>` 标签**，别急着归因为模型档位上限或重骰种子。（⚠️ 「真因是缺 d 标签」已被 §5.20 更正——d 标签是必要条件非充分，见下方 23:17 批注）

> ⚠️ **2026-12-07 23:17 更正（见 §5.20 单变量对照实验）**：本条「方言未转 `<d>` 导致念错」的现象成立、补 `<d>` 标签的方向也对，但**「真因是 d 标签缺失」已被推翻**——`<d>` 只是**必要条件，非充分条件**：§5.18 官方 d 标签实测 **仅 1/4 逐字**（S1 短句被替换+串台、S2 漏标签、S3 有标签仍串「几勺」），补标签压不住污染。真凶是 `timeline_data.global.prompt` 被塞入整份 `006-视觉设定.md`（3371 字，含四集台词表），H3 当全局台词库执行。**铁证：所有 generate 档重骰卡（seed 101001/102001/103001/104001/105001/106001）global.prompt=3371 全污染；两张 source 档卡 global.prompt=0。** 换 seed / 补标签 / 负向词只是治标；排查第一顺位应是 global.prompt 是否干净，再看 `<d>` 完整性。

### 5.18 官方 d 标签 20s 实测：补标签≠逐字锁死，generate 档仍是「概率复述」（2026-12-07，来吧奶爸 EP01）
> 验证 §5.17 官方解法的对照实验。卡 `H3-来吧奶爸_EP01-r2v-竖屏_generate-官方d标签20s.json`，seed=106001，576×1024，25step，前 4 段；4 段拼接 `EP01-官方d标签20s验证片.mp4`（22.2s），逐段音轨转写核对。

**卡内标签实况（转换脚本只转了每段第一句）**
| 段 | 期望台词 | d 标签 | 实际转写 | 判定 |
|---|---|---|---|---|
| S0 | 宝宝上次几点吃的？ | ✅ 有 | 宝宝上次几点吃的？ | ✅ 逐字准确 |
| S1 | 呃…… | ✅ 有 | 嗯。/ **这个税卡了几项？** | ❌ 短句被替换+串台 |
| S2 | 今天拉了几次？／好像……两次？ | 前半有、**后半漏标签仍是方言** | 港枪今天拉了几次。/ **好像拉了几次。** | ❌ 漏标签句跑偏 |
| S3 | 这个月长了几两？ | ✅ 有 | 这个月涨了几两**几几勺几几勺**。/ 的几次。 | ❌ 有标签仍串台胡言 |

- **【根因】** 官方 `<d>` 标签是**必要条件不是充分条件**。generate 档（H3 音画一体生成）对台词是**概率复述**——标签把台词放进高优先指令区，但不保证逐字；短句、「呃/嗯」类语气词、多余未标签中文（漏转的句子）最易被模型改写或串台，且会从相邻段借词（「几勺」来自另一句）。（⚠️「几勺」实际来自 `global.prompt` 里的四集台词表，非邻段，见 §5.20）
- **【闭环证据】** 唯一逐字准确的 S0 恰是「单标签 + 完整句 + 无其他中文干扰」；S2 漏标签句、S1 短语气词、S3 长句全部跑偏——与「干扰越多越漂」一致。
- **【画面】** generate 档仍自烧错别字幕（「转奶怎么转」「新旧奶粉各冲几勺？」与台词无关）+ 双人复制（左右两个妈妈），闭嘴约束也未能根治；段3 语音到 5.17s 仍在「的几次」，画面嘴微张，**「话完嘴还在动」在 generate 档依旧存在**（闭嘴约束证据不足）。
- **【结论】** ① `<d>` 标签必须**每句都加**，转换脚本用 `re.search` 只转首句是致命漏项（本项目 S2 即因此跑偏）；② 台词逐字 + 口型对齐的**可靠路径仍是 source 档 fully_copy 真声**（§5.15/5.16），generate 档即使官方格式也只能「大意对、逐字不稳」；③ 官方 d 标签 + 闭嘴约束应作为 source 档的**提示词层补充**，而非替代真声。
- **【复用结论】** 台词严谨的成片：走 source 档；generate 档只适用于「台词大意即可」的预览。转换脚本逐句校验：`d 标签数 == 台词句数`，缺一即 FAIL。（⚠️ 补标签实测只 1/4 逐字，仍非根治，见下方 23:17 更正）

> ⚠️ **2026-12-07 23:17 更正（见 §5.20 单变量对照实验）**：本条「补标签≠逐字锁死、仅 1/4 逐字」的**实测数据与现象成立**，但把串台归因于「generate 档概率复述 / 从相邻段借词」只是表象。**真凶是 `timeline_data.global.prompt` 被塞入整份 `006-视觉设定.md`（3371 字），其中「四集封面文案」表列着「新旧奶粉各冲几勺？」等台词，H3 当全局台词库执行**；S3 的「几勺」即来自该表而非邻段。**铁证：所有 generate 档重骰卡（seed 101001/102001/103001/104001/105001/106001）global.prompt=3371 全污染；两张 source 档卡 global.prompt=0。** 同 seed=106001 仅清空 global.prompt（3371→147 字），S001 仅「宝宝上次几点吃的？」、S002 仅「嗯。」，且零字幕零复制——补标签/负向词只是治标，清 global.prompt 才是根治。










---



### 5.19 「声音自然但有多余声音」的官方/社区正解全集（2026-12-07，来吧奶爸 EP01）
> 用户反馈：官方 d 标签 20s 片声音自然，但「有其他声音」。按硬纪律 13 第①段重查官方文档+社区，汇总 4 个成因与正解，其中前 3 条是 §5.17/5.18 未用上的增量。

**官方原文（本地权威库 `官方参考/`，逐字）**
- `ref-en.txt` L276（§5.4）：**"When only timbre, rhythm, emotion, or delivery is referenced, do not carry the original dialogue from the reference audio into the target video."** → 只借音色时，参考音频里的原台词**不得**带进成片。这正是「ref 音色链串出台词」的直接成因与解法。
- `base-en.txt` L129：**"Inside `<d>`, include only the language tag and the actual user-provided spoken content. Preserve every original word and punctuation mark verbatim; do not translate or rewrite them."** → `<d>` 里只放语言标签+逐字台词，不夹描述词。
- `base-en.txt` L136/139（voiceover）：**"Immediately after every voiceover `<d>` block, state that the corresponding on-screen character's lips remain closed ... while his lips remain completely closed."** → 画外音镜必须补闭嘴声明，否则画面人物嘴动。
- `base-en.txt` L154/162：**"Use `N/A` only when the user explicitly requests complete silence"** / **"Use `N/A` when there is no non-diegetic music."** → 无声、无配乐段用 `N/A` 明确声明，别留空让模型自由发挥。
- `ref-en.txt` L194–196：`<Audio N>` 三种关系 `fully_copy` / `partially_copy` / `reference`——**借音色必须写 `reference`，不能写 copy**，否则原台词/原声会被搬进来。

**社区实测增量（HuggingFace H3 System Prompts / comfy-MiniMax-H3-workflows，2026-08 验证）**
- **"A speech event exists only when speech/narration/voiceover/singing is explicitly indicated AND the actual words are enclosed in quotation marks ... If an interval has no valid speech: `No dialogue or narration.`"** → 无声段**显式写 `No dialogue or narration.`**，防模型补话（治 S1「呃……」被补成完整句）。
- **"Do not invent dialogue when the user has not indicated that a character should speak"** / **"The language setting does not authorize additional dialogue, narration, voiceover, singing, or other speech events that the user did not request."** → 指定语言≠授权加戏。
- **"Audio: ... No music, no voice. Do not add on-screen text, subtitles, or a watermark."** → 声音行 + 文字负面约束，成套写；治 H3 自烧错字幕（「转奶怎么转」）。
- **"Verified Aug 2026 ... H3 fills gaps confidently — structure buys obedience"** → 模型默认「填空」，留白必被补，所以每个音频轨/每段都要显式声明有或没有。

**四成因 ↔ 四正解**
1. ref 音色台词被带入 → retention 写 `audio reference` + 显式「只借音色不复制台词」。
2. 无声/语气词段被补话 → `No dialogue or narration.` + 语气词也进 `<d>` + 闭嘴约束。
3. 画面文字被当字幕/被念 → `Do not add on-screen text, subtitles` + 声音行 `No music, no voice`。
4. 台词概率复述（§5.18 实测仅 1/4 逐字）→ 逐字仍须 source `fully_copy` 真声；generate 档保留自然声做底。

- **【复用结论】** 遇到「声音自然但有多余声音」，**先按这 4 条逐项查提示词缺哪条声明**——大概率是留白（无声段/音轨关系/文字）没写死，而非模型上限。修完仍要实测转写（硬纪律 13 第②段），别停在①。（⚠️ 补这四条约束后串台仍在，见下方 23:17 更正）

> ⚠️ **2026-12-07 23:17 更正（见 §5.20 单变量对照实验）**：本条四条官方约束（只借音色/无声段不补话/No music no voice/禁字幕）与「ref 音色链串出台词」的解释属**当时的治理尝试**——现象成立，但**归因不完整**：§5.20 已确证串台/自烧字幕的真凶是 `timeline_data.global.prompt` 被塞入整份 `006-视觉设定.md`（3371 字，含四集台词表与字幕规范），H3 当**全局台词库+画面指令**执行；补完四条约束串台仍在。**铁证：所有 generate 档重骰卡（seed 101001/102001/103001/104001/105001/106001）global.prompt=3371 全污染；两张 source 档卡 global.prompt=0。** 音色 copy/reference、留白声明可作为规范保留，但不是根治手段；排查第一顺位应是 global.prompt 干净与否。


### 5.20 【重大根因】串台/多说话来自 global.prompt 被塞入整份设定文档（2026-12-07，来吧奶爸 EP01）
> 20s 官方 d 标签片（§5.18）与 10s 约束片都出现「念别的台词」：S001 串出「新旧奶粉各冲几勺」、S002 串出「各几勺」。先补了 §5.19 四条官方约束（音色只借音色/无声段不补话/No music no voice/禁字幕），**串台仍在** → 说明方向错了。按硬纪律 13 第②段深挖实测数据，定位到真正根因。

- **【根因】** `timeline_data.global.prompt` 被装配层塞进了**整份 `006-视觉设定.md`（3371 字）原文**，其中「四集封面文案」表（L92–95）列着四集台词：「宝宝上次几点吃的？／第 3 次答不上来了」「宝宝今天拉了几次？」「这个月长了几两？」「转奶第几天了？／新旧奶粉各冲几勺？」。H3 把 global.prompt 当**全局台词库**，于是前两段就串出后面几集的「几勺」。
- **【反直觉点】** 段级 prompt 里 `<d>` 标签完整、闭嘴约束在、补话诱因已删，都**压不住** global.prompt 的污染——全局层优先级高于段级约束。这解释了 §5.18/§5.19 为什么补标签/补约束都只治标。
- **【正解 / 装配铁律】** `global.prompt` **只放风格锚点**（画风/色调/画幅，一两句，绝不含任何台词文本），设计文档全文属于人类可读的上游材料，**不得整体注入**。装配脚本必须校验：`global.prompt` 里不得出现台词句、封面文案表、任何「？」结尾的中文问句；超长（>几百字）即 FAIL。
- **【验证·已确证 2026-12-07 23:17】** 对照卡 `generate-官方d标签10s-无global污染.json`：global.prompt 3371→147 字（仅留风格锚点），其余字节一致、同 seed=106001。对照片 `EP01-官方d标签10s验证片-无global污染.mp4`（10.7min，10.9s）逐段转写：**S001 仅「宝宝上次几点吃的？」、S002 仅「嗯。」——串台「几勺」完全消失**。对照原片（global.prompt 未清）：S001 串「冲几勺」、S002 串「各几勺」。**单变量证明根因就是 global.prompt 污染**。
- **【连带确证】** 画面侧也一并根治：对照片抽帧**零字幕、零人物复制**（单个爸爸抱娃+妈妈门口）；原片自烧错字幕「转奶怎么转」+左右两个妈妈。此前归因「generate 档固有行为」是错的——同样来自 global.prompt 里的「字幕规范/封面文案」文本被 H3 当画面指令执行。

- **【复用结论·已实证】** 遇到 r2v「念错台词/多说话/串台/自烧字幕/人物复制」，**第一件事查 `timeline_data.global.prompt` 有没有被塞整份文档或台词表**——这比段级标签/音色关系更优先。排查顺序更新为：global.prompt 污染 → 段级 `<d>` 完整性 → 音色 copy/reference → 无声段声明。
- **【历史卡 global.prompt 核查表（2026-12-07 23:17）】** 所有 generate 档历史卡 global.prompt=3371（含 seed 101001 / 102001 / 103001 / 104001 / 105001 / 106001 的重骰卡，全污染）；两张 source 档卡 global.prompt=0。→ 真因分野只在 global.prompt 干净与否，与 seed / 音频档 / 参考栈无关。


### 5.21 【再验证】清 global.prompt 出正式片：画面全根治，但方言提示词被念出（2026-12-08，来吧奶爸 EP01）
> 5.20 是 10s 官方 d 标签对照片（段级已是 `<d>` 标签）。本条是**装配线正式片**（`csv_to_timeline.py` 装配的卡，段级仍是本机方言「台词逐字为：「X」口型与台词逐字精准对齐」），只清了 global.prompt。全片 13 段 73.2s 转写验收结果。

- **画面侧：完全根治**——13 段抽帧零字幕、零人物复制、单个爸爸抱娃+妈妈站位、场景几何一致、手机录屏镜正常。再次印证 5.20「字幕/复制真凶是 global.prompt」。
- **台词侧：串台根治，但方言指令词被念出**——「几勺」等跨集串台**完全消失**（5.20 结论成立）；然而 generate 档不理解本机方言，把提示词里的指令文字也当台词念：
  - S0「台词逐字为宝宝上次几点吃的，可以是台词逐字精准对的」❌（期望「宝宝上次几点吃的？」）
  - S1「嗯，口型与台词逐字精准对答」❌（期望「呃……」）
  - S2「今天拉了几次口气，一台竹子精准对倒」❌（期望「今天拉了几次？」）
  - S4「逐字为别急，我查一下逆台词逐字精准对象」❌
  - S5「喂养记录、睡眠时长、尿布次数，首页全都有」✅ 逐字（长句反而干净）
  - S8「20喂的120ml，今天拉了3次都正常」✅ 基本准确
  - S10「妈妈凭感觉带娃…我靠数据看娃」⚠️ 中间夹指令词
  - S12 定版镜无台词 ✅
- **13 段统计**：约 2 段完全准确、5 段夹指令词、多段把「台词逐字为/口型与台词逐字精准对齐」念进音频。**根因**：段级 prompt 用方言而非官方 `<d>[Chinese]…</d>`，H3 把「台词逐字为」「口型与台词逐字精准对齐」这些**元指令当文本念**；5.17 的「方言不能直接喂 H3」结论再次验证。
- **【复用结论】** r2v 正式片必须**两个条件同时满足**：① `global.prompt` 清空为风格锚点（治串台/字幕/复制，5.20）；② 段级台词用官方 `<d>[Chinese] 逐字台词</d>`（治指令词被念出，5.17）。只做①出 generate 档仍不可用。当前正确路线：清污染 + 官方 d 标签 + source 真声兜底（逐字可靠）。

---

### 5.22 「同一项目多次出片内容都不一样」三层归因 + seed 确定性的适用边界（2026-12-08，来吧奶爸 EP01）

> 用户问："为什么 r2v 跑的这几次视频内容都不一样？""后续参数一样，第二次和第一次会不会一样？" 按三段式（官方正解→本地实测→结合定论）梳理，并**更正一处本库此前表述的过度泛化**。

**【问题】** 同一 EP01、同一 r2v 路线，前后出了十几版卡/成片，画面与对白每次都不同；用户预期"参数一样就该一样"。

**【官方/社区正解（先查）】**
1. MiniMax H3 官方创作手册明确写：**"种子不能保证生成结果完全相同。要复现或比较结果，还应尽量保持参考素材、画幅、时长和其他参数一致。"** —— seed 只固定初始噪声，不是复刻开关。
2. 社区技术评测（andyx.net H3 加速实测）给出机理：扩散式视频生成经多轮去噪，**Full/Pruned checkpoint、SDPA/SageAttention、Cache-DiT 复用**都会改变中间数值，微小差异在连续去噪中累积，最后构图/动作/纹理/细节走向另一条轨迹。**同 seed 像素不同 ≠ 质量更差；高 SSIM 也 ≠ 观感/语义/动作一致。**
3. 社区 seed hunting 共识：固定 seed 的用途是"调整提示词时减少随机变化"、方便 A/B 对比；做法是低步数(4–8)扫多个种子挑顺眼的，再用它出全片步数(约20)。
4. 跨 seed 锁身份的正解：给 r2v 的 `ref_videos` 喂该角色先前的一版成片做参考。社区实测（gavmor.com 四 seed×16 臂）参考视频把 seed 间像素距离从 33.02 降到约一半，且**保住动作**（须与"把角色压成静止肖像"的假稳定区分——用 within-clip motion 判据）。

**【本地实测：把 16 张卡配置拉平对比】** 见下表（seed / global.prompt 字数 / 音频档）：

| 阶段 | seed | global.prompt | 音频档 |
|---|---|---|---|
| preview / final / 前30s试跑 | 101001 | 3371 字(污染) | generate |
| S001S003换种子 / 去服装板 / 防复制 | 102001 / 103001 / 104001 | 3371 字(污染) | generate |
| 口型对比20s / d标签10s·20s | 105001 / 106001 | 3371 字(污染) | generate |
| 验证修复 / d标签全片 | 101001 | 540 字(干净) | generate |
| d标签10s-无global污染 | 106001 | 147 字(干净) | generate |
| source-final / source验证 | 101001 | 0 字 | source |

**内容不一样的三个叠加原因（分层，勿混为一谈）：**
1. **seed 被反复换代**（101001→102001→…→106001）——**画面差异的最大来源**。换基础 seed = 换生成轨迹，连脸和衣服都可能变（社区实测）。
2. **global.prompt 从没统一过**（3371→540→147→0 字）——这是**修 bug 导致的质变**，不是随机：污染版塞了整份设定文档当"全局台词库+画面指令"（5.20），造成串台/自烧字幕/复制人；清空后画面才干净。**这段差异是"改配置"，不是"同配置重跑"。**
3. **音频档/台词写法切换**——generate(概率复述) vs source(真声 fully_copy)；方言元指令 vs 官方 `<d>` 标签。**对白差异来自这里**（5.17–5.21）。

**【关键更正：seed 确定性的适用边界】** ⚠️ 本次口头答复曾把官方"种子不保证相同"**过度泛化**成本地同栈也如此，与 §5.11 实测冲突，现更正：

- **本地同栈、同配置、同 seed 重跑 = 逐帧复现**。§5.11 实测：S003 单段重跑（runSelection=[2]，其余零改动）产出的 seg_0002 与上次 **MD5 完全相同**。所以"参数完全一样 → 第二次和第一次一样"在**本地同一台机器、同一权重、同一注意力实现、同配置**下**成立**。
- 官方"不保证相同"针对的是**跨实现/跨环境**：换 checkpoint(Full↔Pruned)、换注意力实现(SDPA↔SageAttention)、开 Cache-DiT、换硬件或云端 API——这些才会让同 seed 分叉。**本项目全程同一本地栈，不涉及这些变量。**
- 两者不矛盾：**本地同栈同配置 → 相同；跨实现或改任一配置(seed/global.prompt/参考素材/画幅/时长/步数) → 不同。** "每次都不一样"的真实原因是本项目**一直在改配置和换 seed**，不是同配置重跑失控。

**【复用结论】**
1. 要"和上一版完全一样" → **直接复用上一版的分段文件，不要重生成**；本地同栈重跑理论上 MD5 相同，但没必要再花 2.5h。
2. 要"受控复现" → 六项全锁：seed + 参考素材 + 提示词(含 global.prompt) + 画幅 + 时长 + 步数，且同一本地栈。
3. **不要为"画面细节不够好"随便换 seed** —— 换 seed 是换轨迹，收益低、全片成本高(2.5h)；只在具体镜次出现身份/构图系统性错误时才换代，且先查 global.prompt 是否干净(5.20)。
4. 要跨镜/跨 seed 锁同一角色身份 → r2v `ref_videos` 喂该角色的既有成片做参考（社区实测降 seed 敏感度约一半），并用 within-clip motion 排除"压成静止肖像"的假稳定。
5. seed 的正确定位 = **A/B 对比与受控复现的工具**，不是"质量保证"或"复刻开关"。

**【状态】** 已验证（官方手册 + 社区实测 + 本地 16 卡配置对比 + §5.11 MD5 实测交叉印证）。**关联**：5.11 / 5.12 / 5.20 / 5.21。

### 5.23 路线选型裁决：r2v 是特定需求备用路线（2026-12-08）
> 派生摘要，权威全文见公共库 §71。用户问「fl2v 比 r2v 稳、哪个好」的横向裁决。
- **结论**：r2v 身份锚=语义概念注入（genImage 恒空、每段从噪声重画），跨镜身份/空间稳定性天然弱于 fl2v 首帧像素锁，25step 只提画质不解决漂移。r2v 仅两种需求值得上：①音色克隆（Ref2VA 真能力，fl2v ref_audios 恒 None）②硬高清（现役 1344×768，fl2v 锁 960×544）。
- **治理前提**：用 r2v 必须清 global.prompt（§5.20）、段级用官方 `<d>` 标签（§5.21）、要受控复现六项全锁（§5.22）、跨 seed 锁身份用 ref_videos 喂既有成片。缺任一项即漂移/串台风险。

### 5.24 表演括注必须放在 says: 之前（2026-12-08，EP01 S08 A/B 实测）
> 权威全文见公共库 §72。官方 `官方参考/base-en.txt` L129、`ref-en.txt` L332 范例：说话人身份、音色、语气、表演说明**全部写在 `<d>` 之前**，`</d>` 后只接画面动作（"She smiles and raises..."）。
- **旧写法（悬顶之剑）**：`says <d>[Chinese] 台词。</d> (starts ... measured and confident) with exact lip sync...`；括注紧跟 `</d>`。虽此前全片转写未念出元指令，但属运气，不是保证。
- **新写法**：`<Subject 1> (S1) using ... <Audio 1> (starts ... measured and confident) says: <d>[Chinese] 台词。</d> with exact lip sync...`
- **A/B 证据**：seed 101001 / S08 170 帧 / 画面帧数 refs refAudios 全不动，仅移动括注；large-v3 转写「上午9点20：喂的120毫升。今天拉了3次：都正常。」逐字正确，small 元指令扫描 0 处，与移动前同段转写内容一致 → **位置修正不改变可听台词**。
- **复用**：全片 14 句统一变换（`make_cue_move_full.py`），硬校验 `<d>` 标签、画面、帧、引用、seed 逐字不变；严禁顺手改台词字面。
- **状态**：已验证（官方范例 + 本地单段 A/B + 双模型 ASR）。**关联**：5.21 / 5.22。

### 5.25 台词后显式静音句防"补话"（2026-12-08，EP01 S11 A/B 实测）
> 权威全文见公共库 §73。机理：长镜头只写一句短台词时，模型会自己补出没写的话（复述/串台/自烧字幕的官方解释）。对策=在 `</d>` 后接一句官方式画面动作句（ref-en.txt L331 "He closes his mouth into an apologetic smile..."）声明闭嘴与静音。
- **写法**：`says in ...: <d>[Chinese] 台词。</d> with his lips matching the line exactly. As soon as the line ends, he closes his mouth and holds ...; the remaining seconds of the clip contain no dialogue, no narration, and no vocal sound of any kind.`
- **A/B 证据**：S11（品牌收尾镜，11字/119帧，补话风险最高），seed 101001 / 其余全不动；small+large-v3 双模型转写台词逐字正确，语音止 4.36s/片长 5.73s（台词后 ~1.4s 净静音），静音句英文零残留、零补话。
- **与 §5.21/§5.24 的关系**：三者是同一官方 d 标签体系的三层——d 标签根治元指令被念（§5.21）、括注位置防 `</d>` 后文字被念（§5.24）、静音句防台词后补话（本条）。`dialogue_direction` 的全段级兜底句保留，静音句是时间点级加强。
- **复用**：优先用于"台词短/镜头长"的段与品牌收尾镜；EP02–EP04 逐段落笔时直接按此写法生成，不必事后补丁。现阶段全片 ASR 无补话残留，属加固防复发，非修 bug。
- **状态**：已验证（S11 单段 A/B + 双模型 ASR）。**关联**：5.21 / 5.24。

### 5.26 说话人短语加固定声音文字描述（2026-12-08，EP01 S08 A/B 实测）
> 权威全文见公共库 §74。官方 `base-en.txt` L129：说话人识别短语应含 pitch/timbre/rate/accent；`ref-en.txt` L332 范式 `replies in the same clear youthful voice referenced from <Audio 1>`。
- **写法**：`<Subject 1> (S1), the father with a warm low male voice, measured unhurried delivery and clear standard Mandarin, using the voice-timbre reference from <Audio 1> ... says: <d>...</d>`。固定描述与 `<Audio N>` 音色引用并列成"双锁"：wav 锁音色本质，文字锁跨集理解。
- **跨集价值（主收益）**：EP02–EP04 复用同一对男女主时，文字描述逐字不变地贴，防模型对"这个人说话什么感觉"的理解漂移。单集内 ASR 验证：台词逐字全对（large-v3 含标点全对），语速 2.81字/s vs 无描述版 2.89（韵律未受扰），元指令残留 0。
- **复用**：批量插入按 `<Audio 1>`→爸爸描述、`<Audio 2>`→妈妈描述映射（`make_voice_desc_full.py`，14 句硬校验 d 标签/画面/帧/引用/seed 不变）。描述文本一经定稿**跨集一字不改**。
- **状态**：已验证（S08 单段 A/B + 双模型 ASR + 语速对照）。**关联**：5.24 / 5.25。

### 5.27 高清二采放大（MiniMaxH3DirectorRefine）竖屏实测（2026-12-08）
> 权威全文见公共库 §75。链路：一采 25step 576×1024 → Refine(mode=upscale, lanczos, beta 3步 denoise 0.2, seed inherit) → 成片放大档。
- **注入方法**：给 Director 加 `refine` 输入槽（type=MMX_DIR_REFINE）+ BasicScheduler(beta,3,0.2) + Refine 节点，sage patch 输出同时喂 scheduler.model 与 refine.refine_model。**三处双向校验必须过**（fl2v §21.5）：links 数组 ↔ 源 outputs.links ↔ 目标 inputs.link。
- **⚠️ megapixels 语义**：放大比例**始终跟随导演台一采画布**（`aspect_ratio` 已废弃，"自定义"宽高实测不生效）；目标尺寸 = megapixels 按一采比例取整到 32 倍数。一采 576×1024 + mp2.4 → 1184×2112；mp1.8 → 1024×1824；mp1.4 → **896×1600**。
- **⚠️ CPU 内存上限（本机 61GB RAM 实测）**：lanczos 放大按**整段帧批量一次性分配 float32**（帧数×W×H×3×4B）。2.4MP 申请 6.27GB、1.8MP 申请 4.68GB 均 `DefaultCPUAllocator: not enough memory` 失败（自动回退保留一采 latent，输出=一采分辨率，**不报错只 WARNING**）；1.4MP（3.5GB）成功。**失败必须查 Director 运行日志**，成片文件大小/分辨率会如实反映。`enable_latent_chunking`/`enable_tiling` 只省显存，不治这个 CPU 分配。
- **音频**：refine 不动音频 latent，ASR 复核台词逐字全对（small 偶发误字为模型误差，large-v3 全对）。
- **耗时**：S08（170帧）一采 8.3min → 一采+二采 15.4min（**+85%**，与通用03 卡"+70%"量级一致）。全片 13 段预计 ≈3.5h。
- **画质**：896×1600 对比帧目检无伪影、无重影、身份/服装保持；denoise 0.2 带来微小重绘差异属预期。
- **复用**：竖屏二采档固定 `mode=upscale + lanczos + megapixels=1.4 + seed inherit`；更大分辨率先小段试内存再全片。h3_latent 更优路线需手动下载 `minimax_h3_latent_upscaler_3d_*.safetensors`（用户自管权重，未测）。
- **状态**：S08 单段已验证；全片 13 段渲染进行中（2026-12-08 19:45 启动）。**关联**：5.21–5.26 / fl2v §21。

### 5.28 拆段机制与 fl2v 对照：r2v 也能 build 拆分跑，但拆的理由不同（2026-12-08）
> 触发：用户在 fl2v §26（导演台 / 出片脚本 / 投递实例分层 + 手动运行不拆段）基础上连问「r2v 也可以这样吗」「r2v 也可以 build one 拆分跑」。结论以**脚本源码 + 模板 JSON + 本库实测记录**为准。fl2v 侧权威全文见 **fl2v §26**，本条是 r2v 侧对照。

#### 5.28.1 同：导演台都能一次跑多段，出片脚本都主动拆
- **导演台模式无关**：r2v 与 fl2v 用同一个 `MiniMaxH3Director` 节点。`director/plan.py:714 _parse_run_selection()` 对 `timelineMode` 无分支，仅在 `runSelectEnabled=False` 时返回 `None`（= 全部段运行）。所以 r2v 手动点运行同样**不拆**，一次跑完整条时间轴。
- **模板差异**：r2v 卡 `H3-通用01-快出预览-r2v-4step-960x544.json` 的 `timelineMode=prompt_batch`、`editMode=segment`、`segments=1`、`runSelectEnabled=False`、`exportMode=segments`；fl2v 卡是 `timelineMode=fl2v`、`editMode=global`、`exportMode=all`。模式不同，但"一次跑多段"的行为一致。
- **脚本同样拆**：`r2v预览出片-构造与提交.py` 第 82 行 `def build(sid, fc)`（fl2v 对应函数名为 `build_one()`），第 124–129 行 `seg = tl['segments'][0]` → `tl['segments'] = [seg]`，再交给 `submit()` 逐段投递。**函数名不同，机制相同**：一份导演台工作流 → 脚本逐段 build → N 次单段提交 → 剪辑端拼接。

#### 5.28.2 异：拆段根因不同（r2v 是配置约束，fl2v 是物理约束）
| | fl2v | r2v |
|---|---|---|
| 拆段根因 | 首帧像素锁，每段必须挂自己的首帧图做像素锚 | **global.prompt 独占**：脚本第 132 行 `tl['global'].update({'prompt': prompt, 'refs': refs})` 把每段台词/设定写进全局 prompt，拆段才能让每段独占自己的那份 |
| 每段挂载 | 1 张首帧图（`refs[0]`） | 3 张图（关键帧 + 2 张身份板）+ 独占 global.prompt |
| 多段同跑后果 | 主要是显存/稳定性压力 | **global.prompt 只有一份 → 串台、台词被念出**（§5.20 单变量实证：3371→147 字后串台"冲几勺"消失） |

#### 5.28.3 r2v 多段一次跑的额外坑（本库实测）
1. **global.prompt 污染** → §5.20：整份设定文档被塞进 global.prompt，台词串台、把提示词念进音频；§5.21 清到 147 字后画面全根治。
2. **SaveVideo 只输出最后一段副本** → §28.9：4 段/700 帧一次提交 `execution_success`，SaveVideo 只落 6.38s（末段 S014），必须自己 concat 散段；同次还因磁盘满丢失一段 latent 导出，散段只有 3 个。
- **裁决**：r2v 手动多段同跑可行，但**比 fl2v 更依赖脚本逐段拆**——fl2v 多段同跑顶多显存压力，r2v 多段同跑会直接污染台词且丢段。若要试手动多段，前提是先把 global.prompt 清到只剩风格锚点，并自行处理散段拼接。
- **状态**：`[已验证]` — 脚本源码 + 模板 JSON 实读 + 本库 §5.20/§5.21/§28.9 实测支撑。**关联**：fl2v §26 / 本库 5.20 / 5.21 / 28.9。
