---
name: sound-design
description: 为分镜每一镜设计四层声音——对白、环境声、拟音、音乐意图，并写出 J-cut/L-cut 闭环。用户提出"声音设计/配乐/环境声/拟音/J-cut/L-cut/声音empty"时使用；只往分镜的 - 声音： 字段写。
source_skill: 节点契约/07-声音设计.md
merged_from: film-storyboard-generator + tudou(VOICE_BIBLE/音色绑定) + universal + drama(voice-layer-craft)
cinema_element: 声音设计 / 配乐 / J-cut/L-cut
---

# S10 · 声音设计（逐层补 L4）

> 卢卡斯："声音占电影一半体验"；IndieWire 2026 声音设计师圆桌："观众能闭眼，关不上耳朵"。
> drama 原版声音散在 video-prompts 与 edit 两处，且只有三层（画内声/环境底/配乐）。本层收敛成 `- 声音：` 一个字段 + 一道门禁。

## 输入 / 输出

- 读：`剧本.md`、`分镜.md`（L0–L3 已完成）、`剪辑单.md`
- 写：`分镜.md` 每镜的 `- 声音：` 行（四层 + 闭环）
- 门禁：`check_sound_layers.py`（四层齐全 + 裸 N/A 报出 + J/L-cut 闭环，新项目 `--film-quality`）
- 注意：`check_n2_film_fields` 只查"写了没"，本门禁查"写得好不好"——两层都要过

## 四层声音

| 层 | 内容 | 判据 |
|---|---|---|
| 对白 | 逐字不改，位置可查 | N2⑤ + check_prompt_content |
| 环境声 | 场景底噪（竹风/湖水/市井） | 每场至少一条 |
| 拟音 | 动作触点的声音（酒液、指节、剑锋） | 有动作就有拟音 |
| 音乐意图 | 情绪引导与主题强化 | 关键情绪点必须写，无则显式 N/A + 理由 |

**冲突裁决（配乐归属）**：film-storyboard-generator 把"音乐情绪"放进音效设计列；drama `voice-layer-craft.md` 规定配乐**不进** `声音` 字段、写 `non_diegetic_music: N/A`。
**本工作流四层取前三层进 `声音` 字段，音乐意图按节点契约 07 显式写意图（含 N/A+理由），非叙事配乐仍走 `non_diegetic_music` 独立决策**——两者都不放弃，但分属不同字段，避免门禁误判。

### 与 drama 三层格式的对应（写法兼容）

drama 原版是三层结构：`画内声（人声质地；道具音=材质+接触面+单次/连续）; 环境底（距离|方位|延续）; 无对白/台词`。
四层与三层的映射：**对白 = 画内声的人声**；**拟音 = 画内声的道具音**（材质+接触面+单次/连续）；
**环境声 = 环境底**（距离|方位|延续）。两种格式门禁均兼容，但同一项目内只用一种：
- 新项目用四层显式写法（本契约第三节 L4 格式）；
- 兼容 drama 格式的老项目，`check_sound_layers` 按三层结构解析。
两条 drama 警示沿用：只含配乐词（M2-①）、有台词但无环境/画内声（M2-②）都是 WARN。

## 四层细化（★来自 film-storyboard-generator）

- 分层描述顺序：`环境底噪 + 主要音效 + 特效音 + 音乐情绪`。
- 恐怖专项听觉五维：持续低频压迫、贴耳人声、动静反差（突然的寂静比噪音更恐怖）、阈下低频（18–20Hz 次声波）、拟音细节。心理恐惧优先于视觉冲击。
- **声线圣经 VOICE_BIBLE + 音色绑定**（tudou）：每个角色的音色特征、语速、情绪基调登记成表，跨镜一致；音频参考绑定八字段一一锁定（audio_label / filename / target_character / vocal_role / audio_mode / retention_marker / copied_or_referenced_scope / excluded_content），默认一对一锁。文件名不进提示词正文。
- 声音节奏 pulse：把声音当节奏工具，不只当"配上去的层"。

## J-cut / L-cut 闭环

- **J-cut**：下一镜声音提前入本镜尾部 → 制造预期。
- **L-cut**：本镜声音延入下一镜 → 制造余韵。
写**有来有回的闭环**，不是每镜孤立写。项目 §54 闭环示例：
```
S001 琴音 J-cut 入 → S002 琴音 L-cut 入 S003 → S003 静默 L-cut 入 S004 → S005 台词 L-cut 入空径
```
universal 的 panel 标注格式（SFX / Music 分列）作为逐镜标注参考。

## 输出格式（写回分镜 L4 字段）

```markdown
- 声音：对白「逐字」+ 环境声 <场景底噪> + 拟音 <动作触点> + 音乐意图 <情绪引导 或 显式 N/A + 理由>；
  <下一镜 J-cut 提前入 / 本镜 L-cut 延出>
```

## 边界

这里只写**设计意图**。实际执行交 `13-媒体生产` 与 `14-剪辑成片`；fl2v 段式不改变段边界，所以 J/L-cut 在 AI 生成阶段只能靠剪辑端兑现，不能指望提示词直接产出。

## 合并来源索引

| 来源 | 并入内容 |
|---|---|
| 节点契约 07 | 四层、J/L-cut 闭环、裸 N/A 报出 |
| film-storyboard-generator | 四层细化、恐怖听觉五维 |
| tudou | VOICE_BIBLE 声线圣经、音色绑定八字段、声音节奏 pulse |
| universal | panel SFX/Music 分列标注 |
| drama voice-layer-craft | 配乐不进声音字段的边界（保留，见冲突裁决） |
