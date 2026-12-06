> 复制自: vendor/参考SKILLS/director-storyboard/references/ai_cinematography.md
# AI 视频生成导演知识参考
# 来源：Seedance 2.0 官方提示词指南（seedance.tv）、Runway Gen-3 Camera Control 指南（filmart.ai）、Runway Gen-4 多镜头一致性研究（runwayml.com）

---

## 一、AI 视频模型的镜头语言理解能力

> 来源：综合 Seedance 2.0 官方指南 + Runway 官方文档 + 实测经验

### 1.1 AI 理解得好的导演术语

| 术语类别 | AI 理解好的关键词 | 说明 |
|-----------|-------------------|------|
| **景别** | `close-up`, `medium shot`, `wide shot`, `extreme close-up`, `full shot` | 直接使用标准术语，不要创造新词 |
| **角度** | `low angle`, `high angle`, `eye level`, `dutch angle`, `bird's eye view`, `worm's eye view` | 角度词必须明确，不要写"稍微仰拍" |
| **运镜** | `dolly in`, `dolly out`, `pan left`, `pan right`, `tilt up`, `tilt down`, `tracking shot`, `handheld`, `static`, `crane up`, `crane down` | Runway 支持 6 种方向控制（见第三节） |
| **布光法** | `Rembrandt lighting`, `split lighting`, `rim lighting`, `underlighting`, `top-down lighting`, `backlit`, `silhouette` | 命名布光法比描述光质更有效 |
| **构图** | `rule of thirds`, `centered composition`, `symmetrical`, `leading lines`, `negative space`, `frame within frame` | 构图术语直接可用 |
| **画幅** | `16:9`, `9:16`, `21:9`, `4:3`, `cinematic aspect ratio` | 必须明确写，AI 不会自动推断 |

### 1.2 AI 理解得差的导演术语（需转换写法）

| 人工导演术语 | 问题 | AI 能理解的替代写法 |
|-------------|------|-------------------|
| "冷光""暖光" | 太模糊 | `tungsten 3200K`, `daylight 5600K`, `cool blue tone`, `warm golden glow` |
| "推进""拉远" | 可能被理解为变焦而非物理移动 | `dolly in`（物理推镜）, `push in`（缓慢推镜）, `pull back`（拉镜） |
| "手持感""轻微晃动" | 强度不明确 | `handheld with slight shake`, `shaky camera, documentary style, intensity: mild` |
| "电影感" | 太泛，无具体指引 | 写具体：`cinematic lighting, shallow depth of field, film grain, color graded` |
| "节奏紧凑" | AI 不理解抽象节奏 | 写具体：`fast cuts between close-up and wide shot` 或控制生成时长 |
| "情绪张力" | 太抽象 | 写具体：`high contrast lighting, dutch angle, close-up on sweating face` |

### 1.3 各 AI 视频模型的能力差异

| 模型 | 镜头控制 | 一致性 | 时长上限 | 特殊能力 |
|------|---------|--------|----------|-----------|
| **Seedance 2.0** | 文本提示词描述 | 需手动控制（参考图/首帧） | 15秒 | 首尾帧模式、多模态参考 |
| **Runway Gen-3 Alpha** | 文本+Camera Control 面板（6轴） | 中等（单镜头强，跨镜头需参考图） | 10秒 | Camera Control 精确控制 |
| **Runway Gen-4** | 文本+Camera Control | **强**（世界一致性、角色一致性） | 10秒 | 单张参考图锁定角色/场景 |
| **Kling 2.0/3.0** | 文本提示词 | 中等（Pro 模式支持一致性） | 2分钟 | 最长时长，适合长镜头 |
| **Luma Dream Machine** | 文本+下拉菜单选择运镜 | 中等 | 5秒 | 运镜菜单最直观 |

---

## 二、AI 视频提示词公式（导演知识版）

> 来源：Seedance 2.0 官方提示词指南（seedance.tv）

### 2.1 标准公式（7部分）

```
[镜头类型/画幅] + [主体描述] + [主要动作] + [相机运动] + [场景/背景] + [光照/风格] + [质量控制/负面约束]
```

**每部分的导演知识说明**：

| 部分 | 导演对应概念 | 写法示例 | 常见错误 |
|-------|-------------|---------|----------|
| 镜头类型/画幅 | 景别 + 画幅 | `close-up, 16:9` | 不写画幅，AI 默认 16:9 |
| 主体描述 | 角色/物体设定 | `young man in tattered gray jacket` | 描述太模糊："一个男人" |
| 主要动作 | 叙事动作 | `looking at glowing hands with confusion` | 只写状态不写动作 |
| 相机运动 | 运镜 | `slow dolly in, then static` | 一次写多个运镜，互相冲突 |
| 场景/背景 | 环境设定 | `post-apocalyptic concrete room, overcast daylight` | 不写环境，AI 生成泛化背景 |
| 光照/风格 | 布光 + 色彩 + 质感 | `Rembrandt lighting, cool gray color palette, cinematic grain` | 只写"电影感" |
| 质量控制/负面约束 | 导演的"不要什么" | `no text overlay, no face distortion, stable product shape` | 不写约束，AI 自由发挥出错 |

### 2.2 按场景类型的公式变体

#### 产品/电商视频
```
[画幅] + [产品+材质+颜色] + [一个相机运动] + [影棚/环境光] + [商业风格] + [保持X稳定, 无文字, 无扭曲]
```
> 关键：**必须写"保持X稳定"**，AI 视频最大的问题是生成中产品变形。

#### 人物叙事短片
```
[景别] + [角色描述+服装+表情] + [具体动作] + [相机运动] + [环境+时间] + [布光法+色彩] + [一致性约束]
```
> 关键：**角色描述要在每个镜头里重复**，AI 不会自动记住上一个镜头的角色长相。

#### 对话戏
```
[中景/过肩] + [两人描述] + [谁在说话/谁在听] + [固定或微推] + [环境光] + [布光法] + [视线空间充足]
```
> 关键：**对话戏不要用多个运镜**，固定或微推最有效。AI 处理对话戏时，运镜过多会导致面部扭曲。

#### 动作/打斗戏
```
[中景/近景] + [角色动作描述] + [handheld] + [快速剪辑暗示] + [环境] + [高反差布光] + [无突变, 动作连贯]
```
> 关键：**写 `handheld with shake` 而不是 `action shot`**，后者太模糊。

---

## 三、Runway Camera Control 六轴运镜系统

> 来源：Runway Gen-3 Alpha Turbo Camera Control 官方指南（filmart.ai）

### 3.1 六轴说明

| 轴 | 控制方向 | 提示词写法 | 强度值 |
|----|---------|-------------|---------|
| **Horizontal** | 左右横移（X轴） | `camera moves right`, `camera pans left` | -10（快速左移）~ +10（快速右移） |
| **Vertical** | 上下移动（Y轴） | `camera rises up`, `camera moves down` | -10 ~ +10 |
| **Pan** | 水平旋转（左右摇） | `camera pans left across the room` | -10（快速左摇）~ +10（快速右摇） |
| **Tilt** | 垂直旋转（上下摇） | `camera tilts up to reveal the ceiling` | -10 ~ +10 |
| **Zoom** | 变焦（非物理推镜） | `camera zooms in on the face` | -10（快速拉远）~ +10（快速推近） |
| **Roll** | 镜头旋转（倾斜） | `camera rolls to the right, dutch angle` | -10 ~ +10 |

> **重要区别**：Runway 的 Zoom 是**变焦**（镜头变化，空间压缩感），不是 Dolly（物理移动，空间感）。如果要物理推镜，用 Horizontal+Vertical 配合移动，或写文本提示词 `dolly in`。

### 3.2 强度值使用建议

| 强度值 | 效果 | 适用场景 |
|---------|------|----------|
| **-10 ~ -5** | 快速运动 | 动作戏、逃亡、恐慌 |
| **-4 ~ -1** | 中速运动 | 常规叙事 |
| **0** | 静止 | 固定镜头 |
| **+1 ~ +4** | 中速运动 | 常规叙事 |
| **+5 ~ +10** | 快速运动 | 动作戏、揭示 |

> **最佳实践**：一次只用一个轴的运动。同时用多个轴 → AI 混乱，输出不可控。

### 3.3 文本提示词与 Camera Control 的配合

Runway 官方建议：**Camera Control 负责"怎么动"，文本提示词负责"动的时候看到什么"**。

| 只有 Camera Control（无文本提示词） | 有 Camera Control + 文本提示词 |
|-----------------------------------|--------------------------------|
| 相机按指定方向运动，但背景是泛化的（AI 自己填充） | 相机按指定方向运动，背景是文本描述的特定场景 |
| 示例：Zoom out（高强度）→ 从特写拉到全景，但背景是"某条街"而不是"主角站的那条街" | 示例：Zoom out（高强度）+ "reveal a bustling street market with spice stalls" → 从特写拉到集市全景 |

**文本提示词结构（配合 Camera Control）**：
```
[环境描述] + [主体动作] + [光影/氛围]
```
示例：
```
The camera zooms out, revealing a bustling street market with spice stalls and hanging fabrics, warm sunset light, crowded and lively atmosphere
```

---

## 四、多镜头一致性控制（AI 导演的核心难题）

> 来源：Runway Gen-4 官方研究博客 + Seedance 2.0 官方指南

### 4.1 问题本质

传统导演拍多镜头：同一个角色，不同角度拍，剪在一起 → 观众认得出是同一个角色。
AI 视频生成：每个镜头独立生成 → **每个镜头的角色长得不一样**。

### 4.2 各平台的一致性解决方案

#### Runway Gen-4：世界一致性（World Consistency）

- **角色一致性**：上传 1 张参考图 → Gen-4 在所有生成的镜头里保持角色外观一致
- **场景一致性**：上传 1 张场景参考图 → 不同角度/时间的同一场景保持一致
- **物体一致性**：上传物体参考图 → 物体在多个镜头里保持一致
- **不需要微调/训练**：纯推理时参考，零样本学习

使用方法：
```
1. 在 Runway Gen-4 界面上传参考图（角色/场景/物体）
2. 写提示词描述你想要的镜头角度/动作
3. Gen-4 自动将参考图的外观应用到生成的视频里
```

#### Seedance 2.0：首帧模式 + 参考图模式

- **首帧模式**：上传第一帧图像 → 视频从这张图开始生成（保证起始帧一致）
- **参考图模式**：上传参考图（角色/物体）→ 视频生成时参考这张图
- **多模态参考**：可同时上传多张参考图（如：角色正面 + 角色全身 + 场景）

**Seedance 提示词结构（含参考图）**：
```
参考@图1（角色正面）, @图2（场景）
角色在场景中[动作描述], [相机运动], [光照], [风格]
```

#### Kling 2.0/3.0：Pro 模式一致性

- **角色锁定**：Pro 模式下支持跨镜头角色一致性
- **最长时长**：单条视频最长 2 分钟，适合长镜头叙事
- **局限**：一致性不如 Runway Gen-4 强

### 4.3 AI 多镜头叙事的导演工作流

> 这是 AI 时代的"分镜设计"新流程

```
传统流程：写剧本 → 画分镜 → 拍摄 → 剪辑
AI 流程：写剧本 → 设计镜头方案 → 生成参考图（角色/场景/物体）→ 逐镜头生成（用参考图锁定一致性）→ 剪辑
```

**关键差异**：
- 传统：分镜是"计划"，拍摄时还可以改
- AI：参考图是"锚点"，每个镜头生成前都要准备好对应的参考图

**AI 分镜设计原则**：
1. **主镜头优先**：先生成一个覆盖整场戏的宽镜头（作为参考），再用这个视频的帧作为后续近景的参考图
2. **减少镜头数量**：AI 连贯性有限，一场戏 3-5 个镜头比 10 个镜头更安全
3. **避免极端角度变化**：相邻镜头的角差距不要超过 45°，否则 AI 一致性崩溃
4. **色彩前置**：在所有镜头的提示词里写相同的色彩描述（见 `cinematography.md` Step 1.5）

---

## 五、AI 视频生成的导演约束与最佳实践

> 来源：Seedance 2.0 提示词最佳实践 + Runway 官方指南 + 实测经验

### 5.1 一次只改变一个变量

| 不要同时改 | 原因 | 应该这样做 |
|-------------|------|-------------|
| 运镜 + 布光 + 色彩 同时改 | AI 无法判断哪个变量导致问题 | 先固定布光和色彩，只调运镜，看效果 |
| 多个运镜同时用 | 各运镜互相干扰，输出混乱 | 一个镜头只用一种运镜（或一个方向） |
| 改提示词同时改参考图 | 无法判断是提示词问题还是参考图问题 | 先固定参考图，迭代提示词；再固定提示词，迭代参考图 |

### 5.2 质量检查清单（每个镜头生成后必查）

- [ ] 主体（角色/产品）从第一帧到最后一帧保持一致？
- [ ] 相机运动是否与提示词匹配？
- [ ] 产品形状/标志/文字是否稳定？（产品视频必查）
- [ ] 面部/手部在物理上是否可信？（不抽搐、不变形）
- [ ] 色彩是否与上一个镜头连贯？（检查色彩描述是否一致）
- [ ] 画幅是否正确？（9:16 还是 16:9）
- [ ] 是否有多余物体突然出现/消失？

### 5.3 负面约束（Negative Constraints）写法

AI 视频模型通常不支持"负面提示词"（不像 AI 绘图有 negative prompt），但可以在提示词里用**"no ..."** 结构：

| 问题 | 负面约束写法 |
|------|-------------|
| 产品变形 | `no product shape distortion, maintain product geometry` |
| 文字乱码 | `no text overlay, no garbled text, no random characters` |
| 面部扭曲 | `no face distortion, stable facial features` |
| 背景突变 | `consistent background throughout, no background change` |
| 多余物体 | `no extra objects appearing, clean background` |
| 镜头抖动过度 | `controlled camera movement, no excessive shake` |

### 5.4 时长与叙事节奏

| 模型 | 单次生成上限 | 导演建议 |
|------|-------------|-----------|
| Seedance 2.0 | 15秒 | 一场戏拆成多个 10-15 秒镜头，剪辑衔接 |
| Runway Gen-3/4 | 10秒 | 动作戏 5-8 秒，对话戏 8-10 秒 |
| Kling 2.0/3.0 | 2分钟 | 适合长镜头，但一致性随时间下降 |
| Luma Dream Machine | 5秒 | 适合 B-roll 和插入镜头 |

**剪辑节奏建议**（AI 生成素材）：
- 动作戏：镜头长度 2-5 秒，快速剪辑
- 对话戏：镜头长度 5-10 秒，少剪接
- 揭示/转折：镜头长度 10-15 秒，让观众看清

---

## 六、本书引用来源

1. **Seedance 2.0 官方提示词指南** — seedance.tv，2025。包含提示词公式、10 个场景模板、按用例的提示词模式、质量检查清单。
2. **Runway Gen-3 Alpha Turbo Camera Control 官方指南** — filmart.ai，2024。详解 6 轴运镜系统、强度值控制、文本提示词与 Camera Control 的配合。
3. **Runway Gen-4 官方研究博客** — runwayml.com，2025。世界一致性、角色一致性、场景一致性、零样本参考图锁定。
4. **综合实测经验** — AI 视频生成实践中的导演知识总结。
