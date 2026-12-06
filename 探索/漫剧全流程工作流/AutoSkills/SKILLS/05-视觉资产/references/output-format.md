> 复制自: vendor/参考SKILLS/film-storyboard-generator/references/output-format.md
# 输出格式规范

分镜脚本的标准产出结构：按顺序输出三部分——全局锚点设定表、全集节奏总览表、完整分镜脚本表格。

---

## 第一部分：全局锚点设定表

正式分镜前必须先输出，是全片风格统一的依据：

| 锚点类型 | 锚点内容 |
| --- | --- |
| 主体锚点 | 核心角色外貌/服装/道具的固定描述（用于AI一致性） |
| 场景锚点 | 各场景的环境特征/光线条件/色调基调 |
| 光效锚点 | 全片主色调/布光风格/色温范围 |
| 声效锚点 | 全片环境底噪基调/音乐风格/特效音规范 |

## 第二部分：全集节奏总览表

| 叙事单元 | 场景 | 情绪基调 | 节奏类型 | 核心事件 | 预计时长 |
| --- | --- | --- | --- | --- | --- |

## 第三部分：完整分镜脚本表格（12 列）

| 镜号 | 景别 | 镜头角度 | 运镜方式 | 构图方式 | 画面内容 | 台词/同期声 | 音效设计 | 光效方案 | AI生成提示词 | 单镜时长 | 导演备注 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S01 | … | … | … | … | … | … | … | … | … | … | … |

### 各列填写规范

**镜号**：S01、S02……顺序编号。

**景别**（缩写规范）：
- ELS（大全景）/ LS（全景）/ MS（中景）/ MCU（中近景）/ CU（近景）/ ECU（大特写）

**镜头角度**：
- Eye Level（平视）/ Low Angle（仰视）/ High Angle（俯视）/ Dutch Angle（荷兰角）/ Bird's Eye（鸟瞰）

**运镜方式**：
- Static（固定）/ Dolly In（推）/ Dolly Out（拉）/ Pan（摇）/ Tilt（俯仰）/ Tracking（移）/ Follow（跟）/ Orbit（环绕）/ Crane Up/Down（升降）/ Handheld（手持）/ Steadicam（斯坦尼康）/ Slow Motion（升格）

**构图方式**：
- Rule of Thirds（三分法）/ Symmetry（对称）/ Frame-in-Frame（框架式）/ Leading Lines（引导线）/ Diagonal（对角线）/ Negative Space（留白）/ Crowded（拥挤）

**画面内容**：
- 去文学化，只描述镜头可拍摄的视觉内容
- 明确主体位置、前景/中景/背景元素
- 横屏：充分利用宽幅横向空间；竖屏：强调垂直纵深与上下层次

**台词/同期声**：
- 原文一字不差，无台词写「无」或环境音描述

**音效设计**：
- 分层描述：环境底噪 + 主要音效 + 特效音 + 音乐情绪

**光效方案**：
- 布光类型 + 主光方向 + 光质（硬/柔）+ 色温 + 特殊光效

**AI生成提示词**：
- 完整英文提示词，可直接复制使用，无需二次修改
- 格式：`[画面描述], [镜头角度], [运镜], [光效], [色调风格], [技术参数]`
- 横屏固定技术参数（必须原样追加）：
  `cinematic, 16:9 aspect ratio, 2.39:1 widescreen, film grain, shallow depth of field, Kodak Vision3 color grading`
- 竖屏固定技术参数（必须原样追加）：
  `cinematic, 9:16 aspect ratio, vertical frame, mobile-first composition, film grain, shallow depth of field, Kodak Vision3 color grading`
- 防崩坏策略：含防穿模/防手指畸形/防关节扭曲的人体结构描述（如 `anatomically correct hands, natural joint articulation, no deformed fingers`）

**单镜时长**：
- 以秒为单位："3s"、"5s"、"8s"；单镜 ≤15s

**导演备注**：
- 类型专项设计说明。恐怖类：恐怖节点类型/心理机制；动作类：格斗技法/物理逻辑/节奏位置（试探/交锋/高潮/收尾）；通用：叙事功能/情绪目标/剪辑衔接逻辑

---

## 画幅自动适配规则

| 情形 | 画幅 | AI 提示词追加 |
| --- | --- | --- |
| 用户指定横屏，或剧本为院线/网剧格式 | 16:9 横屏 | `16:9 aspect ratio, 2.39:1 cinematic widescreen` |
| 用户指定竖屏，或剧本为短视频/竖屏短剧格式 | 9:16 竖屏 | `9:16 aspect ratio, vertical frame, mobile-first composition` |
| 未指定 | 默认 16:9 横屏 | 同上横屏参数 |

构图与画面内容描述随画幅适配：横屏充分利用宽幅横向空间；竖屏强调垂直纵深与上下层次。

## 参考案例形态

《诸神愚戏》第一集（超自然生存恐怖×黑色喜剧）：67 镜完整分镜脚本，台词 100% 还原，每镜含完整 AI 提示词，可直接用于拍摄执行和 AI 视频生成。产出应达到同等完整度。
