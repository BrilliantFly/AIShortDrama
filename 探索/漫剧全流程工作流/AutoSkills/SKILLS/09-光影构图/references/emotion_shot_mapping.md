> 复制自: vendor/参考SKILLS/director-storyboard/references/emotion_shot_mapping.md
# 情绪×镜头映射速查手册
# 来源：综合《五个C》（Mascelli）、《电影镜头设计》（Katz）、《电影布光》（Landau）的实战映射表
# 使用方法：描述你的场景情绪 → 查表得到完整镜头方案 → 直接用提示词

---

## 一、核心情绪速查表

> 每一条都是"情绪词 → 完整镜头设计方案（使用具体布光术语）"。直接套用。

### 1. 恐惧 / 威胁逼近

**镜头方案**：
- 景别：特写（角色反应）→ 极远景（揭示规模）
- 角度：低角度（怪物/威胁视角）或平视（受害者视角）
- 运镜：缓慢推镜（压迫感）+ 手持（不安）
- 布光：underlighting, key light from below (monster face) OR backlight silhouette (keep suspense, don't reveal full monster)
- 构图：满构图（只露局部，不直接展示全貌）
- 色彩：冷色（蓝/绿）、低饱和

**Seedience 提示词（修正版）**：
```
[场景描述], extreme close-up of face, low angle, handheld slight shake, 
underlighting key from below, harsh top light from above creating deep eye sockets, 
cold blue tone, high contrast chiaroscuro, horror atmosphere, cinematic, 16:9
```

**Mascelli 原理**：低角度=强大感；底光=非人感；《五个C》P.XX

---

### 2. 英雄觉醒 / 决心

**镜头方案**：
- 景别：近景 → 中景（展示全身姿态）
- 角度：仰拍（英雄感、力量感）
- 运镜：缓慢推镜（向人物）或固定（稳如磐石）
- 布光：rim lighting from behind both sides, backlit heroic silhouette, low angle key light (from below or from ability source), warm gold vs cold blue color separation
- 构图：中心构图或对称构图（庄重、力量）
- 色彩：暖色（金/橙）、高对比

**Seedience 提示词（修正版）**：
```
medium shot, low angle looking up at character, slow dolly in, 
rim lighting from behind both sides, backlit heroic silhouette, 
low angle key light (golden glow), warm gold #F2C166 vs cold blue #4A5876 color separation, 
symmetrical composition, heroic atmosphere, cinematic, 2.39:1
```

**Katz 原理**：升降镜头/推轨镜头用于"宏大、超越、命运感"；《电影镜头设计》第十八章

---

### 3. 绝望 / 孤独

**镜头方案**：
- 景别：远景 / 极远景（人物在环境中极小）
- 角度：俯拍（脆弱、被压迫）
- 运镜：缓慢拉镜（远离人物，加深孤独感）
- 布光：top-down harsh light (interrogation feel) OR kicker light from side-back (cold, lonely), deep shadows, low fill
- 构图：负空间（大量留空，强调渺小）
- 色彩：冷蓝、低饱和、灰

**Seedience 提示词（修正版）**：
```
extreme wide shot, character small in frame, high angle top down, 
slow pull back, top-down harsh light creating deep shadows, 
kicker light from side-back, cold blue #4A5876 desaturated, 
negative space, lonely atmosphere, cinematic, 16:9
```

**Mascelli 原理**：俯拍=弱小感；《五个C》第一章

---

### 4. 慌乱逃亡 / 追击

**镜头方案**：
- 景别：中近景（人物）+ 交替全景（环境/追捕者）
- 角度：手持倾斜（Dutch Angle，失衡感）
- 运镜：手持跟拍 + 快速摇镜（回头看）
- 布光：single practical source (flickering flashlight/ fire), underlighting from below, harsh shadows, high contrast, unstable light source
- 构图：引导线（道路/走廊指向逃亡方向）
- 色彩：高对比，冷暖混合（慌乱感）

**Seedience 提示词（已在前面修正）**：
```
mid shot, handheld chase, Dutch angle, shoulder level tracking shot, 
flickering flashlight from below, underlighting, 
cold blue environment #4A5876 60% mixed warm character light #F2C166 20%, 
high contrast, fast camera movement, cinematic, 16:9
```

**peekatthis.com 原理**：手持=纪实慌乱感；障碍法创造自然节奏

---

### 5. 冷酷决定 / 内心转折

**镜头方案**：
- 景别：近景 / 特写（聚焦面部表情）
- 角度：平视（客观、冷静）
- 运镜：固定（完全静止，让情绪沉淀）
- 布光：Butterfly lighting (paramount lighting, key from above front 45°) OR split lighting (half face bright half shadow), cold color temperature 5000K+, low saturation
- 构图：中心构图（焦点唯一）
- 色彩：冷色、低饱和

**Seudence 提示词（修正版）**：
```
close-up, eye level, static camera locked off, 
Butterfly lighting (key from above front 45°), 
split lighting half face shadow, 
cold desaturated color #4A5876, calm but tense, 
cinematic, 16:9
```

**Mascelli 原理**：固定镜头=冷静观察者；《五个C》第一章

---

### 6. 悬念 / 不安 / 未知

**镜头方案**：
- 景别：特写（局部）或不规则构图（不展示全貌）
- 角度：倾斜角度（Dutch Angle）
- 运镜：缓慢摇镜（扫描环境）或完全静止（让恐惧积累）
- 布光：high contrast, deep shadows, rim light only (ghost light), underlighting from below for unnatural feel
- 构图：框架构图（通过门缝/窥视孔）
- 色彩：冷色、绿调（不安感）

**Seedience 提示词（修正版）**：
```
extreme close-up of [object/detail], Dutch angle, static camera, 
high contrast lighting deep shadows, rim light only (ghost light), 
underlighting from below, cold green tint #2E1A47, 
suspenseful atmosphere, cinematic, 16:9
```

**《五个C》原理**：荷兰角=失衡感、不安；不完全揭示=悬念

---

### 7. 战斗冲击 / 动作戏

**镜头方案**：
- 景别：中景（完整动作）+ 快速特写交替
- 角度：广角 + 低角度（夸张冲击力）
- 运镜：手持 + 快速摇镜
- 布光：strobe lighting effect OR pulsating light (rhythm), high contrast, harsh shadows, xenon/LED burst effect
- 构图：满构图（压迫感）
- 色彩：高对比，红青对比（冲突感）

**Seedience 提示词（修正版）**：
```
medium shot, wide angle lens 24mm, low angle, 
handheld shaky, fast camera movement, 
strobe lighting effect (1-2 flashes per second), 
red and cyan color contrast #FF0000 vs #00FFFF, 
high contrast, action scene, cinematic, 16:9
```

**artincontext.org 原理**：广角=张力；手持+快速剪辑=动作感

---

### 8. 回忆 / 温柔 / 美好

**镜头方案**：
- 景别：中景 / 全景（展示完整环境）
- 角度：平视或轻微仰拍（温暖、希望）
- 运镜：缓慢推镜 或 固定（温柔、不紧迫）
- 布光：soft key light from window (large source, soft shadows), soft fill light (low contrast), warm color temperature 3200K, optional rim light for separation
- 构图：三分法（自然、舒适）
- 色彩：暖色（橙/金）、高饱和

**Seedience 提示词（修正版）**：
```
medium shot, eye level, slow dolly in, 
soft key light from window left, large light source soft shadows, 
soft fill light from opposite side, warm tungsten 3200K, 
golden hour color grading, warm orange and teal, 
nostalgic atmosphere, cinematic, 16:9
```

**Landau 原理**：暖光=安全、温馨、回忆；《Lighting for Cinematography》

---

### 9. 能力觉醒 / 使用

**镜头方案**：
- 景别：近景 → 特写（手部/眼睛变化）
- 角度：平视 或 微仰（力量感）
- 运镜：缓慢推镜 + 轻微升镜（神性/超越感）
- 布光：bioluminescent rim lighting pulsating, low angle key light (ability source), warm gold #F2C166 vs cold blue #4A5876 color separation, backlit heroic silhouette
- 构图：对称构图（仪式感、神性）
- 色彩：能力光色与环境色形成互补色对比

**Seedience 提示词（已在前面修正）**：
```
close-up, slow dolly in, slight crane up, 
bioluminescent rim lighting pulsating on skin, 
low angle key light from ability source, 
warm golden #F2C166 vs cold blue #4A5876 color contrast, 
symmetrical composition, powerful, cinematic, 16:9
```

**Katz 原理**：升降镜头=宏大、超越；《电影镜头设计》第十八章

---

### 10. 真相揭示 / 转折

**镜头方案**：
- 景别：从特写 → 拉到全景（揭示环境/真相）
- 角度：平视
- 运镜：缓慢拉镜（揭示感）
- 布光：lighting shift: from underexposed to overexposed (OR vice versa), color temperature shift 3200K→5600K (OR vice versa), sudden light change = revelation
- 构图：引导线（指向被揭示的真相）
- 色彩：突然变化（如从冷到暖，区分时空/真相）

**Seedience 提示词（修正版）**：
```
close-up on face, then slow pull back to wide shot revealing [truth], 
lighting shift: from underexposed dark to bright overexposed (OR vice versa), 
color temperature shift from cold 5600K to warm 3200K, 
revelation moment, cinematic, 16:9
```

**Mascelli 原理**：拉镜=揭示环境；《五个C》第一章

---

## 二、叙事功能 × 镜头选择

> 来源：《五个C》+ Katz《电影镜头设计》

| 叙事功能 | 推荐镜头 | 原因 | 对应书籍章节 |
|-----------|-----------|------|----------------|
| 建立空间关系 | 全景 + 缓慢摇镜/移镜 | 让观众理解"在哪里" | Katz 第六章 |
| 传递关键信息 | 特写（看向信息）或插入镜头 | 引导观众注意 | 《五个C》第四章 |
| 表达角色内心 | 特写（面部）或极特写（眼睛） | 捕捉微表情 | 《五个C》第四章 |
| 展示动作/战斗 | 中景（完整动作）+ 快速剪辑 | 动作清晰+节奏感 | artincontext.org |
| 制造悬念 | 不展示全貌（局部/影子/声音） | 观众想象 > 直接展示 | 《五个C》第一章 |
| 情绪高潮 | 近景/特写 + 固定或缓慢推镜 | 聚焦角色反应 | Katz 第七章 |
| 时空跳跃 | 色彩变化 + 景别变化 | 视觉信号告知"变了" | 《五个C》第二章 |
| 平行剪辑 | A场景特写 → B场景特写（交替） | 制造紧张（如追击戏） | 《五个C》第三章 |

---

## 三、运镜节奏与情绪

> 来源：综合各书实战经验

| 情绪节奏 | 运镜方式 | 剪辑节奏 | 参考来源 |
|-----------|-----------|-----------|-----------|
| 平静、沉思 | 固定或极缓慢推/拉 | 长镜头（5秒+） | Katz 第七章 |
| 对话、信息 | 固定，偶尔微推 | 中长镜头（3-5秒） | 《五个C》第九章 |
| 紧张、不安 | 手持轻微晃动 | 中短镜头（2-3秒） | peekatthis.com |
| 动作、战斗 | 手持 + 快速摇镜 | 短镜头（0.5-2秒） | artincontext.org |
| 恐惧、悬念 | 缓慢推镜（压迫感）或完全静止 | 长镜头（让恐惧积累） | 《五个C》第一章 |
| 觉醒、高潮 | 缓慢推镜 + 升镜 | 长镜头（让时刻沉淀） | Katz 第十八章 |

---

## 四、科幻末日题材 — 三套实战模板

> 以追逐、威胁揭示、能力觉醒三类高频段落为例，模板可直接套用到同类型叙事。

### 模板A：怪物追击戏

```
【镜头1：发现威胁】
- 景别：中近景（主角面部反应）
- 角度：平视
- 运镜：固定 → 缓慢摇镜（看向画外）
- 布光：Rembrandt lighting, key light from upper left 45°, soft fill from opposite side, slightly underexposed for tension
- 色彩：冷灰蓝 #4A5876 占80%，混凝土灰 #8E8E8E 20%
- 时长：8秒
- 提示词：`medium close-up, eye level, static then pan to off-screen, Rembrandt lighting key from upper left 45°, soft fill, slightly underexposed, cold gray-blue #4A5876 dominant, post-apocalyptic interior, cinematic, 16:9`

【镜头2：怪物揭示（不直接展示全貌）】
- 景别：特写（怪物局部：爪子/影子/眼睛）
- 角度：低角度
- 运镜：缓慢推镜
- 布光：underlighting, key light from below, harsh top light from above creating deep eye sockets, high contrast chiaroscuro
- 色彩：冷蓝 #4A5876 70%，暗紫 #2E1A47 20%，混凝土灰 10%
- 时长：10秒
- 提示词：`extreme close-up of [monster part], low angle, slow dolly in, underlighting key from below, harsh top light, high contrast chiaroscuro, cold blue #4A5876 70%, horror atmosphere, cinematic, 16:9`

【镜头3：逃跑】
- 景别：中近景（主角跑）+ 交替低角度（怪物追）
- 角度：手持倾斜（Dutch angle）
- 运镜：手持跟拍 + 快速摇镜（回头看）
- 布光：single practical source (flickering flashlight), underlighting from flashlight below, harsh shadows, high contrast
- 色彩：冷蓝环境 #4A5876 60%，暖 flashlight 光 #F2C166 20%，暗紫阴影 #2E1A47 20%
- 时长：12秒
- 提示词：`mid shot, handheld chase, Dutch angle, shoulder level tracking shot, flickering flashlight from below, underlighting, cold blue environment #4A5876 60%, high contrast, fast camera movement, cinematic, 16:9`

【镜头4：怪物逼近（压迫感最强）】
- 景别：特写（主角恐惧面部）→ 极远景（揭示怪物规模）
- 角度：低角度（怪物视角）
- 运镜：快速推镜（压迫感）
- 布光：underlighting from below (monster POV), harsh top light on victim, split lighting half face bright half shadow
- 色彩：冷蓝 #4A5876 80%，暗紫 #2E1A47 20%（阴影）
- 时长：15秒（Seedance上限）
- 提示词：`low angle extreme close-up, fast dolly in, underlighting from below, split lighting half face shadow, cold blue #4A5876 80% dominant, harsh contrast, terrifying atmosphere, cinematic, 16:9`
```

---

### 模板B：能力觉醒戏

```
【镜头1：质疑/困惑】
- 景别：近景（角色面部）
- 角度：平视，微侧脸（quarter angle）
- 运镜：固定 → 极缓慢推镜（最后2秒）
- 布光：Rembrandt lighting, key light from upper left 45°, soft fill from opposite side, slightly underexposed for gloomy mood
- 构图：三分法，眼睛在上方交点
- 色彩：全场统一色板 - 冷灰蓝 #4A5876 80%，暖金 #F2C166 5%（仅手部微光），混凝土灰 #8E8E8E 15%
- 时长：10秒
- 提示词：`close-up young man face, eye level quarter angle, static then very slow dolly push in last 2 seconds, Rembrandt lighting key from upper left 45°, soft fill, slightly underexposed, color palette cold gray-blue #4A5876 80% dominant, cinematic, 16:9`

【镜头2：身体开始变化】
- 景别：极特写（手部）→ 眼睛（两个角度）
- 角度：手部=俯拍；眼睛=平视微仰
- 运镜：缓慢推镜，配合光芒"出现"节奏
- 布光：Rembrandt lighting key from upper left remains, underlighting from below starts appearing (ability glow source), rim light from behind left intensifies
- 构图：满构图，手部/眼睛占画面70%
- 色彩：冷灰蓝 #4A5876 65%，暖金光 #F2C166 升至15%，暗紫 #2E1A47 首次出现5%（光芒边缘）
- 时长：12秒
- 提示词：`extreme close-up of human hand trembling then faint golden bioluminescent glow appears from palm, slow dolly in, Rembrandt lighting key from upper left, underlighting from below (glow source), rim light from behind intensifying, color palette: cold gray-blue #4A5876 65%, warm golden #F2C166 15%, dark purple #2E1A47 edge 5%, cinematic, 16:9`

【镜头3：能力完全觉醒】
- 景别：中景，对称构图
- 角度：平视 → 低角度仰拍（镜头内抬升）
- 运镜：缓慢推镜 + 升镜（crane up），Katz式"告别的镜头"
- 布光：low angle key light (ability source), strong rim lighting from behind both sides, backlit heroic silhouette, warm gold vs cold blue color separation
- 构图：对称构图，人物居中，Mercado式力量感
- 色彩：暖金光 #F2C166 飙升至50%，冷灰蓝压至30%，暗紫 #2E1A47 升至20%（全身边缘光）
- 时长：15秒（Seedance上限）
- 提示词：`medium shot young man centered symmetrical composition, low angle looking up, slow dolly in and crane up, low angle key light from ability source, strong rim lighting from behind both sides, backlit heroic silhouette, color palette: warm golden #F2C166 50% dominant, cold gray-blue #4A5876 30%, dark purple #2E1A47 rim 20%, cinematic, 16:9`

【镜头4：能力展示（爽点交付）】
- 景别：中景（展示上半身+手部动作）
- 角度：微仰拍
- 运镜：摄像机配合能力发射方向缓慢拉镜（pull back）
- 布光：bioluminescent rim lighting pulsating, backlit with warm gold color separation, key light from ability direction, warm golden glow dominant in frame
- 构图：动态对角线构图，力量方向从左下到右上
- 色彩：暖金光 #F2C166 60%，暗紫 #2E1A47 30%（能量边缘），冷灰蓝仅10%（背景）
- 时长：10秒
- 提示词：`medium shot, character thrusting hand forward releasing energy, camera slowly pulling back matching energy direction, bioluminescent rim lighting pulsating, backlit warm golden color separation, low angle key light from ability, color palette: warm golden #F2C166 60%, dark purple #2E1A47 30%, cinematic, 16:9`
```

---

### 模板C：幸存者对话戏

```
【主机位：建立空间关系】
- 景别：中景（两人同框）
- 角度：平视
- 运镜：固定 或 极缓慢摇镜
- 布光：Rembrandt lighting, key light from upper left 45°, soft fill from opposite side, rim light from behind to separate from dark background, low fill for high contrast (post-apocalyptic feel)
- 色彩：暖（火光）#F2C166 40%，冷（室外光）#4A5876 40%，混凝土灰 #8E8E8E 20%
- 时长：12秒
- 提示词：`medium two-shot, eye level, static, Rembrandt lighting key from upper left 45°, soft fill, rim light from behind, warm firelight #F2C166 40% versus cold outdoor #4A5876 40%, high contrast, post-apocalyptic interior, cinematic, 16:9`

【反打A：角色A】
- 景别：中近景（过肩拍角色A）
- 角度：平视
- 运镜：固定 或 情绪高潮时微推
- 布光：key light from same direction as master shot (upper left 45°), warm tungsten 3200K if A is recalling memories, cold fluorescent 5000K if A is warning
- 色彩：保持与主机位一致（暖40% / 冷40%）
- 时长：8秒
- 提示词：`medium close-up over shoulder, eye level, Rembrandt lighting key from upper left 45°, warm tungsten 3200K, color palette consistent with master shot, cinematic, 16:9`

【反打B：角色B】
- 景别：中近景（过肩拍角色B）
- 角度：平视
- 运镜：固定
- 布光：matching lighting direction with shot A (key from upper left 45°), consistent color temperature, rim light from behind right
- 色彩：与A完全一致（避免剪辑时色彩跳跃）
- 时长：8秒
- 提示词：`medium close-up over shoulder reverse, matching lighting direction with shot A, key from upper left 45°, consistent color temperature, rim light from behind right, cinematic, 16:9`

【切入：关键道具/反应】
- 景别：特写（道具）或 中近景（反应）
- 角度：依内容定
- 运镜：固定 或 缓慢推镜（强调重要性）
- 布光：practical light source (fire/oil lamp) illuminating the object, warm 3200K, high contrast
- 色彩：暖光主导（强调道具重要性）
- 时长：5秒
- 提示词：`close-up on [prop], slow push in, practical light source (fire) illuminating object, warm 3200K dominant, emphasizes importance, cinematic, 16:9`
```

---

## 五、Seedience 2.0 提示词编写规范

> 基于 `seedance-20` Skill 的规范补充

### 5.1 提示词结构（推荐顺序）

```
[主体描述] + [景别] + [角度] + [运镜] + [布光关键词] + [色彩关键词] + [情绪/氛围词] + cinematic + [画幅]
```

**示例**：
```
"a survivor walking through post-apocalyptic ruins, medium shot, eye level, slow tracking shot, golden hour backlight, desaturated muted earth tones, lonely atmosphere, cinematic, 16:9"
```

### 5.2 必须写进提示词的要素（AI不会自动连贯）

1. **色彩描述**：每个镜头的提示词必须包含色彩关键词
2. **布光描述**：至少写一个布光关键词（如 `rim lighting`、`underlighting`）
3. **运镜描述**：明确写出运镜方式（如 `slow dolly in`、`handheld tracking`）
4. **画幅**：指定 `16:9`（标准）或 `2.39:1`（电影感宽屏）

### 5.3 多镜头组一场戏的注意事项

- 明确标注镜头编号（01、02、03…）
- 每个镜头单独写提示词（不要合并）
- 相邻镜头的色彩/布光描述保持一致（连贯性）
- 如总时长 > 15秒，按镜头编号分段标注

---

## 六、本书引用来源

1. **《电影摄影的五个C》**（Mascelli）— 情绪×角度/运镜的核心映射关系
2. **《电影镜头设计》**（Katz）— 叙事功能×镜头选择、运镜节奏
3. **《电影布光》**（Landau）— 情绪×布光方案
4. **peekatthis.com《Blocking and Staging for Film》** — 运镜节奏与情绪的实践对应
5. **artincontext.org《Film Techniques》** — 镜头语言与视觉风格的系统性梳理
