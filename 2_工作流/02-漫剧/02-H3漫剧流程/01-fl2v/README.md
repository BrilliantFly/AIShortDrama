# 01-fl2v —— fl2v 路线（首帧像素锁身份）

> **路线定位**：H3 的 **FL2V（First-Last Frame）** 模式，把**分镜静帧当首帧像素级锚定**，
> 身份从静帧直接继承，跨镜零漂移。**强项是身份稳定性**，不是画质上限。
>
> **本目录 = fl2v 路线的全部资产**：1 张现役卡 + 5 个出片/后处理脚本 + 2 份历史卡备份。

---

## 一、现役卡（1 张）

| 文件 | 步数 | 分辨率 | 声音模式 | 用在什么镜头 | 单段 5s 耗时 |
|---|---|---|---|---|---|
| **H3-通用00-快出预览-fl2v-12step-960x544.json** | 12 | 960×544 | generate | **首帧锁身份**：用分镜静帧作首帧，试动作/运镜；单人短镜可直接交付。双人长段需拆短段 | 3~6 min |

**历史备份**（留档勿用）：
- `H3-通用00-...12step-960x544.json.bak-before-dialog-20261129` —— 加入对白/口型支持**之前**的版本
- `H3-通用00-...8step-960x544.json.bak-v1-LoRA失败` —— 8 步版，LoRA 路线实测失败

### 装配契约（fl2v 段必须写成这样 · 2026-11-30）

`csv_to_timeline.py`（fl2v 副本）已把**默认底座**切到本卡的通用00，并按底座 `global.taskType` 自动分流 fl2v / r2v 段契约。
手写 timeline 或改脚本时守住这三条：

| 字段 | 正确写法 | 写错的后果 |
|---|---|---|
| `segments[i].taskType` | `fl2v — 首尾帧生视频(First-Last Frame)` | 空值 → 回落 t2v／未知任务 |
| `segments[i].genImage.imageFile` | **相对 `input/` 的全路径**（如 `未说出口/frames/SHOT-EP001-001.png`） | 只写文件名 → `Generation segment image could not be loaded`（导演台 `load_reference_tensor()` 只拼 `imageFile`，不认 `subfolder`） |
| `segments[i].refs` | **只有 `index0` = 首帧**（角色板/场景板/服装板**不写**） | 身份由首帧像素继承，带身份板会诱发复制人 |

> **★ `global.prompt` 在 fl2v 路径只是 fallback**：`build_fl2v_director_plan()` 里
> `user_prompt = (shot.get("prompt") or "").strip() or fallback_prompt` ——
> 段有 prompt 时 `global.prompt` **完全不进模型**（r2v 才有 `concat_common_segment_prompt` 合并）。
> 所以**场景圣经与底座首帧像素锁引导句必须前置进每段 prompt**，
> 装配器已做（内部参数 `common_prefix`，`global.prompt` 与段前缀逐字一致）。
> 详见 `7_经验库/fl2v工作流优化经验库.md` §4.3。

---

## 二、⚠️ fl2v 分辨率与画质边界（**实测结论 · 2026-11-28《未说出口》EP001 · 最容易踩坑**）

> **一句话：fl2v 没有高清主线不是漏做，是实测互斥。**
> fl2v 首帧像素锁身份 **仅在 960×544 有效**；上 1344×768 时首帧 conditioning 失效，
> **25步/1344 与 12步/1344 均锁不住身份**（实测：齐肩短发 + 开衫漂移），
> 且 Director 输出实测**始终是 960×544**（分辨率由 `timeline.output` 控制）。

| 路线 | 分辨率 | 身份锁定机制 | 高清可行 |
|---|---|---|---|
| **fl2v**（本目录 通用00） | **锁死 960×544 / 12 步** | 首帧**像素级**锁定 | ❌ 768p 会丢身份 |
| **r2v**（`../02-r2v/` 通用02/03/04） | 1344×768 / 25 步 | 参考主体**语义**保持 | ✅ 高清主线路线 |

**推论（别再重复踩）**：
1. **要高清 → 必须走 r2v**（`../02-r2v/` 通用02 + 段尾 `Audio: reference`）。fl2v 天生不是高清路线。
2. **「正式版」≠ 高清版**：《未说出口》12 个 mp4 实测**全部 960×544**；
   「正式版」(1404 帧) 与「预览整片」(1055 帧) 的差别在**分段完整度 + 字幕 + 独立成片**，不在分辨率。
3. 若确需试 fl2v 高清，**必须先重测身份一致性**再进生产，不能直接改 `WIDTH/HEIGHT/STEPS`。
4. fl2v 的实际价值在**身份稳定性**（比 r2v 稳），不在画质上限。

---

## 三、脚本清单（5 个）

| 脚本 | 职责 | 依赖模板 |
|---|---|---|
| `fl2v正式出片-构造与提交.py` | **fl2v 正式出片**：16 段拆分 + 台词逐字 + refAudios 音色样本 + EXACTLY-N 人数约束；`--dryrun` 只构造，`--submit` 实渲 | `H3-通用00-快出预览-fl2v-12step-960x544.json` |
| `fl2v预览出片-构造与提交.py` | fl2v 预览：单镜/整片快速试动作 | 同上 |
| `修正fl2v工作流链.py` | fl2v 工作流链修补（结构/字段对齐） | — |
| `静音化处理.py` | 无台词段音轨静音化（ffmpeg 替换为静音轨） | — |
| `音色机制AB测试.py` | 音色挂载 A/B/C 对照（挂男声 / 挂女声 / 不挂参考） | — |

> 通用工具（音轨体检）与**规则回灌脚本**在 `../03-公共/`。
> r2v 路线的卡与脚本在 `../02-r2v/`。

---

## 四、参数与环境变量

| 环境变量 | 作用 | 默认 |
|---|---|---|
| `H3_PROJECT_BASE` | 项目基目录（`分镜/` 所在层） | 未设置时用当前工作目录 |
| `H3_PIPELINE_ROOT` | 方案根（含 `render_submit.py` 的目录） | 未设置时从脚本位置向上探测 |
| `H3_PROJECT_OUT` | 输出目录（仅 `音轨体检.py`） | 未设置时用 `<项目基目录>/out` |
| `COMFYUI_ROOT` | ComfyUI 安装根（input/output/GUI 定位） | 未设置时按 `paths.py` 自动探测 |
| `COMFYUI_HOST` | ComfyUI 服务地址 | `http://127.0.0.1:8188` |

换项目/换电脑只改环境变量，不用改代码（见 `<资料库根>/路径约定.md`）。

---

## 五、用法

```bat
cd "<资料库根>/2_工作流/02-漫剧/02-H3漫剧流程/01-fl2v"

REM 只构造不渲染（先看参数与段长）
python fl2v正式出片-构造与提交.py --dryrun

REM 单段试渲（007 = 第 5 镜）
python fl2v正式出片-构造与提交.py 007 --submit

REM 全片 16 段提交
python fl2v正式出片-构造与提交.py all --submit

REM 无台词段音轨静音化（合并前必做）
python 静音化处理.py
```

**依赖**：`render_submit` 模块在
`<资料库根>/1_AI漫剧全流程解决方案-fl2v/AI漫剧全流程自动化方案/render_submit.py`
（脚本头部用 `_find_pipeline_root()` 从 `__file__` 向上探测，也可用 `H3_PIPELINE_ROOT` 指定）。

---

## 六、已验证的实跑记录（2026-11-28 ~ 11-29）

| 项 | 结果 |
|---|---|
| 段数 / 总帧 | 16 段 / 1530 帧（63.75s @24fps） |
| 分辨率 | 960×544 |
| 对白段 | 挂 refAudios 音色样本（SHENYU=`<Audio 1>`、LINWAN=`<Audio 2>`）+ prompt 台词逐字 → 口型对齐 |
| 无台词段 | `generate` 模式会自由生成韩语碎词（实测「Ma의 / 那gamaitis / My goddess」）→ **改用 ffmpeg 静音化**（`mute` 模式实测触发 SaveVideo 内存 bug，不可用） |
| 人数约束 | OTS 镜（005/008）用 `EXACTLY TWO`（男主仅背影）；010 用 `ONE man hand` |
| 产出 | `fl2v_final/seg_001..016.json` + `*_result.json` → 剪辑成 `未说出口-EP001-正式版-fl2v*.mp4` |
