# -*- coding: utf-8 -*-
"""fl2v 手册专属化：清理剩余 r2v 操作层内容 + 补 fl2v 专属章节。"""
import io

F = r"D:\AIShortDrama\1_AI漫剧全流程解决方案-fl2v\AI漫剧全流程自动化方案\H3-vibe-生产线操作手册.md"
src = io.open(F, encoding="utf-8").read()
n = 0

def rep(old, new, must=True):
    global src, n
    if old not in src:
        if must:
            print("!! 未找到:", old[:70].replace("\n", "\\n"))
        return
    src = src.replace(old, new, 1)
    n += 1

# 1. 路径总表：出片底座
rep(
"> | 出片底座（N9 默认 `--workflow`） | 上列主干方案下 `工作流底座/H3-通用02-高清主线-参考音色对白-r2v-25step-1344x768.json` |",
"> | 出片底座（N9 默认 `--workflow`） | 上列主干方案下 `工作流底座/H3-通用00-快出预览-fl2v-12step-960x544.json`（**fl2v 唯一底座**） |"
)

# 2. 术语表：六段式 → fl2v 段式
rep(
"| 六段式 | `subject_definitions` / `summary` / `retention_analysis` / `detailed_description` / `overall_soundscape` / `non_diegetic_music` + 段尾 `Audio:` |",
"| fl2v 段式（**本路线**） | 一段用户描述式 `prompt` + 台词句 `Spoken dialogue, spoken verbatim in Mandarin Chinese by <角色>: 「台词」 using voice reference <Audio N>.`；**不写六段式、不写中文锁帧句** |\n| 六段式（r2v 遗留，**本路线不用**） | `subject_definitions` / `summary` / `retention_analysis` / `detailed_description` / `overall_soundscape` / `non_diegetic_music` + 段尾 `Audio:` |"
)

# 3. N0 选底座
rep(
"2. 选底座工作流：`工作流底座/H3-通用02-高清主线-参考音色对白-r2v-25step-1344x768.json`（相对主干方案目录；绝对路径见「0. 当前实际路径总表」）（**母版／空白模板**）。",
"2. 选底座工作流：`工作流底座/H3-通用00-快出预览-fl2v-12step-960x544.json`（相对主干方案目录；绝对路径见「0. 当前实际路径总表」）（**母版／空白模板**）。"
)

# 4. N0 范例用途
rep(
"   - `H3-EP001-出片-参考音色-S004-...` 的正确用途是**格式参考范例**：对照它的六段式 prompt、4 槽位顺序、段尾 `Audio: reference`，不要拿它当底座改。",
"   - `H3-EP001-出片-参考音色-S004-...` 是 **r2v 口径的历史范例**，只作对照参考，**不要拿它当底座改**（本路线底座是 fl2v）。"
)

# 5. N2 表格：六段式 H3 方言
rep(
"| 5 | `short-drama-video-prompts` | `视频提示词.md` | `## MOTION-...`；`分镜/时长/生成方式/输入参考图/静态视觉锚点/起始帧/状态链/终点` + `### 可复制提示词`；H3 走六段式 |",
"| 5 | `short-drama-video-prompts` | `视频提示词.md` | `## MOTION-...`；`分镜/时长/生成方式/输入参考图/静态视觉锚点/起始帧/状态链/终点` + `### 可复制提示词`；H3 走 fl2v 段式 |"
)
rep(
"| 3 | N2 内 | `short-drama-video-prompts` | Skill | `分镜.md` → `视频提示词.md` | 诊断回写完成后；六段式 H3 方言 |",
"| 3 | N2 内 | `short-drama-video-prompts` | Skill | `分镜.md` → `视频提示词.md` | 诊断回写完成后；fl2v H3 方言 |"
)

# 6. N4 参考板论证
rep(
"1. **H3 的输入结构强制要求**。r2v 的 `refs` 是 4 个固定槽：`<Picture 1>` 每镜关键帧（vibe 出，每镜换）、`<Picture 2>` 角色板、`<Picture 3>` 场景板、`<Picture 4>` 服装／双人站位板。后三张是**全片固定的身份锚**，与每镜帧是两类东西，vibe 不会顺带产出。",
"1. **H3 的输入结构强制要求**。fl2v 的输入结构是「**每镜首帧一张**」：`segments[i].genImage.imageFile` 直接指向该镜静帧，模型以 latent 硬锚。角色一致性**完全由静帧承担**——所以 N4 的角色板虽不进视频阶段，却是 N5 出每镜静帧时的**上游约束**（出图时挂参考），不可省略。"
)
rep(
"3. **模型模式表倒推顺序**。`minimax-h3.md:73` 规定「起始帧 + 人物／地点／道具图同时存在 → full-reference 六段式」，`:81-84` 说明首/尾帧与参考输入互斥、整组统一走 reference。也就是说「先有板、后有帧、一起提交」是模型输入结构，不是流程偏好。",
"3. **模型模式表倒推顺序（fl2v 口径）**。fl2v 下「先有板、后有帧」的意义前移到**出图阶段**：板不是给视频模型的，是给静帧出图模型的。视频阶段只吃「每镜一张首帧」。这比 r2v 更简单，也更强——视频阶段没有语义重绘空间，身份零漂移。"
)

# 7. N5 流程图里的 r2v
rep(
"                → H3 r2v 一次提交",
"                → H3 fl2v 一次提交"
)

# 8. N5 出图引擎段里的 r2v 提及
rep(
"另有现成工程 `comfy-h3-container`（Docker + H3 r2v + 2511 修图 + SDXL 设定表，12GB 显存，自带许可证清单）可作底座",
"另有现成工程 `comfy-h3-container`（Docker + H3 + 2511 修图 + SDXL 设定表，12GB 显存，自带许可证清单）可作底座"
)

# 9. N5.6 正确顺序
rep(
"**正确顺序**：静帧几何/人数/站位 → 静帧锁脸 → 视频 timeline/global 锚 → r2v 出片。",
"**正确顺序**：静帧几何/人数/站位 → 静帧锁脸 → 视频 timeline/global 锚 → fl2v 出片。"
)

# 10. N5.9 运镜
rep(
"- **固定机位方向正确，但\"固定\"不等于\"无问题\"**：H3 r2v 横移/跟拍/环绕不可靠，节奏靠**景别阶梯**做，不靠运镜做。",
"- **固定机位方向正确，但\"固定\"不等于\"无问题\"**：H3 横移/跟拍/环绕不可靠（fl2v 同此限制），节奏靠**景别阶梯**做，不靠运镜做。"
)

# 11. N5.11 交叉引用
rep(
"> 静帧几何过门禁后才进本节。办公室 15 帧锁脸终验 15/15 通过；如果你在 r2v 出片阶段还要靠参考板救身份，先读 0.2 的 fl2v 双路线——**r2v 逐帧重画，静帧锁脸也带不进视频身份**。",
"> 静帧几何过门禁后才进本节。办公室 15 帧锁脸终验 15/15 通过。**fl2v 路线的关键红利正在于此**：静帧锁好的脸会被首帧像素锚直接继承进视频——视频阶段不再重画脸，所以**静帧锁脸是 fl2v 唯一有效的身份防线**，务必在 N5 阶段做到位。"
)

# 12. N7 表格六段式
rep(
"| `subject_definitions` … `non_diegetic_music` | `视频提示词.md` 六段式 | 拼成段 `prompt` |",
"| 段描述（fl2v 用户描述式） | `视频提示词.md` 的动态描述段 | 拼成段 `prompt`（**不拼六段式**） |"
)

# 13. 第4节映射表
rep(
"""| CSV 列 | timeline_data |
|---|---|
| `shot_id` + 序号 | `segments[].id` = `seg_001`… |
| `length_frames` | `length` / `frameCount` / `durationSec` |
| 累加 | `start` = 前段 `start + length`；`totalFrames` = 总和 |
| 六段式 6 列 + `audio_tag` | 拼成 `prompt`，段尾 `Audio: <tag>` |
| `negative_prompt` | `negativePrompt` |
| `frame_key` / `ref_role_sheet` / `ref_scene_plate` / `ref_costume_pair` | `refs[0..3]` 的 `imageFile`，`index` 固定 1..4 |
| `ref_voice` | `refAudios[0].audioFile`（index 0） |
| `seed` | `widgets_values[4]` |

`genImage` 恒为 `{"imageFile":"","fileName":""}`；`refVideos` 恒为 `[]`；`taskType` 段内为空；`global.prompt` 为空。""",
"""| CSV 列 | timeline_data（**fl2v 口径**） |
|---|---|
| `shot_id` + 序号 | `segments[].id` = `seg_001`… |
| `length_frames` | `length` / `frameCount` / `durationSec` |
| 累加 | `start` = 前段 `start + length`；`totalFrames` = 总和 |
| 段描述 + 台词 | 拼成段 `prompt`：**用户描述 + 台词句**（`Spoken dialogue, spoken verbatim in Mandarin Chinese by <角色>: 「台词」 using voice reference <Audio N>.`） |
| `negative_prompt` | `negativePrompt`（官方默认 `bad video`） |
| **`frame_key`** | **`segments[].genImage.imageFile` = 首帧静帧相对 `input/` 全路径**（如 `未说出口/frames/SHOT-EP001-005.png`）★ fl2v 的身份锚 |
| `ref_role_sheet` / `ref_scene_plate` / `ref_costume_pair` | **不进 timeline**（fl2v 无四槽 refs）；只在 N5 出图阶段作为上游参考使用 |
| `ref_voice` | `refAudios[0].audioFile`（index 0 = `<Audio 1>`）；女主用 `refAudios[1]` = `<Audio 2>` |
| `seed` | `widgets_values[4]` |

`refs` 恒为 `[]`；`refVideos` 恒为 `[]`；`taskType` 段内为空；`global.prompt` 为空。
`output` 固定：`mode=fixed` / `width=960` / `height=544` / `audioMode=generate` / `continuityEnabled=true` / `continuityOverlapFrames=9`。"""
)

# 14. 第3节契约表
rep(
"| `视频提示词.md`（MOTION-* 六段式） | **直接进 H3**（N7/N9） | 它描述的是动态与声音，不是静帧画面；vibe 只需要冻结关键帧那一段 |",
"| `视频提示词.md`（MOTION-* 段描述） | **直接进 H3**（N7/N9） | 它描述的是动态与声音，不是静帧画面；vibe 只需要冻结关键帧那一段 |"
)

# 15. 6.1 换脸条目
rep(
"- **换脸需 ReActor 环境**：ComfyUI 装 ReActor + inswapper_128 + codeformer，源脸裁切坐标按真实分辨率定（经验库 5.1）。**路线边界与两条铁律见 N5 §5.11**：inswapper 只换皮肤纹理、两段串行必劣化；r2v 出片阶段身份问题应转 fl2v 首帧像素锁（0.2 双路线）。",
"- **换脸需 ReActor 环境**：ComfyUI 装 ReActor + inswapper_128 + codeformer，源脸裁切坐标按真实分辨率定（经验库 5.1）。**路线边界与两条铁律见 N5 §5.11**：inswapper 只换皮肤纹理、两段串行必劣化。**fl2v 路线下，视频阶段换脸是错路**——身份问题应回 N5 静帧阶段解决，靠首帧像素锚继承（0.2）。"
)

# 16. 6.2 漫画链路对应
rep(
"→ 分镜脚本 → 逐镜视频（MiniMax H3 Ref2VA：参考图 + 参考音 → 带语音视频）",
"→ 分镜脚本 → 逐镜视频（MiniMax H3 fl2v：首帧 + 台词 → 带语音视频）"
)
rep(
"- **与本链路的对应**：`人物圣经／风格指南` = N3 的视觉设定；`canonical 参考图跨镜复用` = N4 的板 + `<Picture 2/3/4>` 全片固定；`MiniMax H3 Ref2VA` = N12 的 r2v 出片；",
"- **与本链路的对应**：`人物圣经／风格指南` = N3 的视觉设定；`canonical 参考图跨镜复用` = N4 的板（**在 N5 出图阶段复用，不进视频阶段**）；`MiniMax H3 fl2v` = N12 的出片；"
)
rep(
"覆盖 T2VA／I2VA／FL2VA／L2VA／Ref2VA 六段式，与本手册 0.2 的 r2v 定线同源。",
"覆盖 T2VA／I2VA／FL2VA／L2VA／Ref2VA 六种模式；本手册 0.2 的 fl2v 定线对应其中 **FL2VA**。"
)

# 17. 6.1 结论
rep(
"**给本链路的判断**：若目标是「自己可控、逐镜可审、沿用 drama 五份 Markdown + H3 r2v」，继续按本手册走；",
"**给本链路的判断**：若目标是「自己可控、逐镜可审、沿用 drama 五份 Markdown + H3 fl2v」，继续按本手册走；"
)

# 18. 6.1 表格
rep(
"| ① 出**静帧／首尾帧**再图生视频 | `infinite-creation`（Qwen-Image 2.1 → **MiniMax H3 Ref2VA**）、",
"| ① 出**静帧／首尾帧**再图生视频 | `infinite-creation`（Qwen-Image 2.1 → **MiniMax H3 fl2v**）、"
)

# 19. 附录A 证据索引
rep(
"| H3 模式表 / 六段式 / 顺序→Picture N | `skills/short-drama-video-prompts/references/minimax-h3.md:66-84,90-100,104-116,120-139` |",
"| H3 模式表 / 六段式 / 顺序→Picture N | `skills/short-drama-video-prompts/references/minimax-h3.md:66-84,90-100,104-116,120-139`（**模式表供参照，本路线取 FL2VA**） |"
)

io.open(F, "w", encoding="utf-8").write(src)
print("完成：共替换", n, "处")
