---
name: H3跨层一致性锁
description: 检查「分镜诊断 → 视频提示词 → CSV → 装配 JSON」四层是否单一事实源一致，锁住运镜意图落地、全身露脚景别、CAST+SET 继承、四槽顺序、global/段级分工与图像锚落地。用户说「跨层一致性」「提示词和分镜对不上」「装配丢细节」「全身露脚」「CAST+SET」「场景漂移/桌向不一致」「N2 到 N7 别漏东西」时用。只定位不一致并给回写要求，不改剧本与分镜职责。
agent_created: true
---

# H3 跨层一致性锁

> 知识型 Skill（无 CLI）。在 N2 写完提示词后、N7 装配前由 Agent 主动调用；也是「完美视频」提升点的统一收口处。
> 依据：经验库第 18 章（CSV 装配信息丢失）、13.3/11.8（起始帧 CAST+SET）、30.7/30.9（运镜诊断正交）、31 章（本次体检）。

## 一、要解决的根因（一句话）

**写对了不等于用上了。** 办公室 15 镜实测：视频提示词.md 写好了身份与几何，CSV 装配层却掏空成 `on-screen speaker` / `office scene plate`，90 处 `[Shot N]` 全变 `[Shot 1]`；EP001 实测：出图工作流已修成全身露脚，分镜和提示词里仍留着「胸上 / waist-up」。两层各写各的，就是返工来源。

## 二、四层事实源与允许改的字段

| 层 | 文件 | 权威内容 | 谁负责 |
|---|---|---|---|
| ① 分镜诊断 | `分镜.md`【导演运镜诊断】 | 情绪、镜内可变项（焦点/光/缓推）、落点锚 | 导演运镜 Skill |
| ② 提示词 | `视频提示词.md` 六段式 | 镜头句、动作、台词、声音、全身景别 | drama video-prompts + 本 Skill 回写 |
| ③ 装配中间 | `shotlist.csv` 六列 | 逐字复制②，不改不简化 | csv_to_timeline.py |
| ④ 出片 JSON | `H3-*.json` timeline_data | 由③装配，段 prompt 与 refs 对齐 | 门禁校验 |

**铁律**：②是唯一事实源。③必须逐字来自②；④必须逐字来自③。禁止在③④里"顺手简化"或"通用模板化"。

## 三、八道锁（逐条查）

1. **运镜落地锁**：每镜诊断写「缓推/极缓推」的，提示词 `detailed_description` 必须有 `slow push / dolly in` 镜头句；诊断写「固定/彻底固定」的，提示词必须明写 `no push / camera locked`。二者矛盾即 FAIL。
2. **景别锁**：全片统一 `full-body wide two-shot, head to shoes visible, terrazzo floor underfoot`，禁 `胸上 / 腰部以上 / chest-up / waist-up / upper body shot`。起始帧图已是全身，文字半身会直接把构图拉回半身。
3. **CAST+SET 继承锁**：每张起始帧 prompt 与每段 `subject_definitions` 必须自带逐字复用的 CAST（性别/年龄/发型/服装）+ SET（场景板几何与光向），不能只写动作。四槽顺序固定：`<Picture 1>` 起始帧 / `2` 说话人板 / `3` 场景板 / `4` 双人身份站位板。
4. **镜号与槽位锁**：`[Shot N]` 的 N 必须等于该段镜号；`refAudios` 恒 0 基；`Audio: reference / fully_copy / none` 三路路由与台词归属一致。
5. **global/段级分工锁**：`global.prompt` 只写**场景几何**（同场景同一空间），不写机位与站位；站位/动作只写段级 `detailed_description`，避免全局锚压平镜间差异。
6. **站位连续锁（2026-12-01 回灌，经验库 §42）**：分镜.md 必须有「站位连续表」（每镜：各人物 首/末 位置 + transition）；
   相邻镜同一人物 末态≠首态 时，transition 必须 `镜内动作/过场镜/动作剪辑点/合法省略` 四选一成立，且位移确实写进了对应镜的提示词动作句。缺表、缺 transition、裸切不成立即 FAIL——这是「PPT 感瞬移」的根治点，文本层能拦就不留到成片返工。
7. **身份链锁（2026-12-01 回灌）**：每个人物镜的首帧来源必须可追溯且链条安全——基准链为 `人物参考图(REF) → 场景母版 → 首帧`，且任一环 denoise ≤ 0.6；**禁止三级高 denoise 串联**（实测 REF→0.88→0.88→0.5 三次重生成后脸已换人）。人物镜缺身份来源记录、或链上出现两级 ≥0.85 的重采样即 FAIL；结尾关键镜优先从**同人物已锁帧低 denoise 派生**，不走多人母版再生链。
8. **图像锚落地锁（2026-12-02 回灌，经验库 §50）**：前七道管"文本层写对"，这一道管"图像层用上"——文本写对但图像槽没挂，等于没锁。每张静帧出图配置必须能追溯四项：
   - ① `plate_ref` 场景板 PNG **实际挂进图像槽**（Qwen-Edit `image_3` / img2img 底图）；若走降级纯 T2I，须有 `degraded_mode=true` 记录并按母版派生铁律执行，不得声称已锁场景；
   - ② **家具四要素齐全**（位置 + 相对次序 + 长边朝向 + 款式/数量禁项），缺一即锚不全；
   - ③ **逐镜机位词与桌向锚不冲突**（"侧面机位"在派生时会把横向桌沿重绘为斜向，须统一正面平视或显式锁定桌向）；
   - ④ **多维度基准镜已分维度登记**（`dimension_anchors`：桌型/门窗/主光/坐姿各自基准镜 ID，禁止默认同一镜统管全部）；
   - ⑤ **源头母版已过朝向验收**（W2，2026-12-02）：源头母版有验收标记（如 `MASTER-A.accepted.json`），下游母版派生记录含 `derivation: <已验收源头>`；无验收标记的派生、或从已锁静帧反向派生的源头，即 FAIL（§49.6 源头镜像整族继承）。
   任一缺失即 FAIL。此项为出图层检查，需核对出图配置 JSON / 母版派生记录与场景板条目，不能只看提示词文本。

## 四、脚本门禁

```bash
python h3_lint/check_camera_landing.py 分镜/分镜.md 分镜/视频提示词.md
python h3_lint/check_castset_slot.py 分镜/视频提示词.md --expect-shots 5
python csv_to_timeline.py --check-only --strict-assets
python <drama>/storyboard_lint.py 分镜.md --csv 分镜.csv
python h3_lint/md_to_h3_lint.py 分镜/视频提示词.md -o out/视频提示词_lint视图.html --lint
```

`check_camera_landing.py` 抓 ①⑤ 冲突；`check_castset_slot.py` 抓 ②③④ 缺项；`check_blocking_continuity.py`（站位连续锁，项目内脚本）抓 ⑥；身份链 ⑦ 由出图记录人工核对（`--frame-source-map`）；图像锚落地锁 ⑧ 由场景板 `plate_ref`/`dimension_anchors` 字段 + 出图配置 JSON 挂槽记录 + 家具四要素清单人工核对（项目侧可加 `check_scene_consistency.py` 辅助，但桌向/布局须并排人工比对，像素指标测不了）。全部 PASS 才算 N2→N7 一致性闭环。

## 五、回写纪律（重要）

- 只**新增或修正提示词层字段**，不改剧本、不分镜职责、不冻结关键帧、不改时长。
- 每次回写前备份 `.bak-<日期>`；回写后重跑四层门禁，禁止只改一处不校验下游。
- 若一致性修复需要动工作流结构（i2v / 首尾帧锁 / global 场景锁默认化），按项目规定走 `2_工作流` 权威库 → `工作流底座` → GUI 副本的顺序，禁止反向或直接改底座。

## 六、与其它技能的分工

| 技能 | 分工 |
|---|---|
| `导演运镜与机位构图` | 产出诊断；本 Skill 保证诊断进提示词 |
| `H3成片质量审片` | 出片后媒体层验收；本 Skill 是出片前文本层防控 |
| `short-drama-review` | 通用跨环节审查；本 Skill 只管 H3 四层事实源 |
