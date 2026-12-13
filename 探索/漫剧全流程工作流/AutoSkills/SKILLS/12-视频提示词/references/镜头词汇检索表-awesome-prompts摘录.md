# 镜头提示词词汇检索表（自有摘录）

> 来源：ai-boost/awesome-prompts（commit 5de2897，2026-12-12；源文件 `vendor/参考SKILLS/awesome-prompts/video_gen_prompting.txt` 与 `Cinematography_Prompt_Engineer.txt`，GPL-3.0，只作词汇与方法论阅读）。
> 摘录日期：2026-12-13。本表为**自有检索表**，按本包门禁口径裁剪；运行时依赖原件路径（硬纪律第 7 条）。
> 用法：N09/N12 写视频提示词、N05/N13 出首帧写景别运镜词时按类别查此表。与 F142 三层结构化（Scene→Camera→Staging）、F149 防返工六条配套。

## 〇、核心哲学（源头原文提炼）

- 把视频提示词当成「摄影师交给导演的拍摄简报」：写清 **发生什么（WHAT）/ 相机怎么动（HOW）/ 光在做什么（WHAT LIGHT DOES）/ 何时变化（WHEN）**。
- **模糊 = 随机，具体 = 可控。**
- **一镜一运镜一动作**（one camera move + one subject action per shot）——与本包 F149「方向类一律背影先验、镜头语言选择优先于措辞」同源。
- 短句更可控：模型对短片段服从度更高，8 秒动作可拆两条 4 秒再拼接。

## 一、SHOT TYPE 景别词汇（七类）

| 英文词 | 中文 | 本包对应 |
|---|---|---|
| Wide establishing shot, eye level | 大远景定场，平视 | L0 建立镜 |
| Aerial wide shot, slight downward angle | 航拍大远景，微俯 | 场景揭示 |
| Medium shot, straight on | 中景，正面 | DUO 交流镜基座 |
| Medium close-up, slight angle from behind | 中近景，身后微侧 | **背影机位**（F145，方向类首选） |
| Close-up (face / object), tight framing | 特写（脸/物），紧构图 | 桌面特写=物特写非人特写（用户裁决） |
| Extreme close-up, macro detail | 大特写/微距 | 手部/道具细节（捅肘触点） |
| Two-shot, over-the-shoulder | 双人过肩镜 | **OTS 对话镜**（F146） |

## 二、CAMERA MOVEMENT 运镜词汇（四维 + 修饰词）

| 维度 | 词汇 |
|---|---|
| 水平 Horizontal | pan left/right（摇）、truck left/right（横移） |
| 垂直 Vertical | tilt up/down（俯仰）、boom up/down（升降）、crane shot（摇臂） |
| 纵深 Depth | dolly in/out（推拉）、zoom in/out（变焦推拉） |
| 复合 Complex | tracking shot（跟拍）、whip pan（甩摇）、handheld ENG（手持）、gimbal smooth（稳定器） |
| 修饰 Modifiers | slow / fast / steady / shaky / floating / rapid |

写法纪律：一次只写一个运镜词 + 一个修饰词（如 `slow dolly in`），禁止堆叠复合运镜。

## 三、LIGHTING 光影词汇（四维）

| 维度 | 词汇 |
|---|---|
| 质量 Quality | soft diffuse（柔散）、hard directional（硬定向）、volumetric（体积光）、HDR specular |
| 光源 Source | practical window light（窗光）、neon sign（霓虹）、overhead fluorescent（顶灯荧光）、candle（烛光）、morning sun、golden hour（黄金时刻）、blue hour（蓝调时刻） |
| 方向 Direction | 45° key right（右侧主光）、rim from behind（背后轮廓光）、flat fill（平铺补光）、negative fill（负补光/吸光） |
| 调色板 Palette | 直接写具体三色：`warm amber + cream + walnut`、`cool daylight 5600K with tungsten practicals`——**写名词不写形容词**（与 F132 概念注入正向写法一致） |

## 四、强弱对照表（模糊词 → 物理事实，写词层核心工具）

| 弱（禁用形态） | 强（正确形态） |
|---|---|
| Beautiful street at night | 湿沥青路面、斑马线、霓虹倒影积在洼水里 |
| Person moves quickly | 骑手蹬三圈、在斑马线急刹、前轮打滑 |
| Cinematic look | 变形 2.0x 镜头、浅景深、体积光柱、ISO 800 颗粒 |
| Brightly lit room | 柔窗光+暖灯补、走廊冷轮廓光；色板 amber/cream/walnut |
| A car crash（事件词） | 高速轿车撞混凝土护栏：机盖受力塌陷、玻璃随惯性碎溅、车体回弹 |

> 本表与动作库同源：**动作/状态词必须落到可拍摄的物理事实**（谁·哪里·什么力·什么后果）。

## 五、物理事实句式（防穿帮）

- **因果链技术**（Sora）：解释"为什么发生"——`手肘碰到杯子 → 液体漫过杯沿 → 落桌面碎裂 → 奶液表面张力挂住木纹`。与动作库「动作→物理事实」映射同一原理。
- **物体刚性锁**：morphing（形变穿帮）→ `remains solid and rigid throughout`。
- **重量词**：漂浮感（weightless）→ 重量名词 `heavy / dense / solid / hollow`。
- **冲击具体化**：`baseball hits window creating spiderweb crack`——力+后果一句写完。

## 六、失败模式速修表（8 条）

| 现象 | 修法 | 本包挂账 |
|---|---|---|
| 跨镜风格不一致 | 建主风格参考，每次生成都带上 | 首帧像素锚（fl2v refs index0） |
| 迭代画质劣化 | 不要在工具内迭代——从放大静帧重新生成 | 二采精修卡 refine |
| 运动模糊伪影 | 降笔刷强度 / 加 `crisp motion` | — |
| 对白串台 | 每行对白显式 `[角色名]` 括号 | r2v `<d>[Language]` 标签、声音锁 |
| 参考图被无视 | 除挂参考外，正文散文里**明说**参考特征 | r2v `<Subject N>` + `shown in <Picture N>` |
| 物理穿帮 | 拆更简单子场景 + 补因果链 | F149 联想现实三问 |
| 物体形变 | `remains solid and rigid throughout` | — |
| 失重漂浮 | 重量名词 heavy/dense/hollow | — |

## 七、模型适配备注（只记与本链路相关的两条）

- **口型/对白**：单行对白 ≤5 秒；`Beat 5-8s: Close-up. 角色名 (Tone): "台词"`——与 r2v `refAudios` 按发声顺序 0 基、每段一发声者一致。
- **负面词分域**：音频负向（no background music / no mumble / no overlapping speech）与视觉负向（no text overlays / no morphing / no extra limbs）分开写；本包 Z-Image 链负向 ≤10 词口径不变。

## 八、与既有体系的覆盖关系（深读裁决）

- **已覆盖不搬**：七段通用结构（≈本包 F142 三层 + N09 装配顺序）；模型选型表（Runway/Veo/Kling/Sora 均非现役链路，MiniMax H3 不在其列）；Motion Brush / Masked Editing / Ingredients 等工具内操作（平台特定）。
- **增量已摘**：本表一~六节词汇与句式、物理事实写法、失败模式速修。
- **明确不做**：Sora/Kling/Veo/Runway 各模型专属 API 参数与模板（平台特定，非本链路）；HYBRID WORKFLOW 跨工具流水线（与本包 fl2v/r2v 路线无关）。
