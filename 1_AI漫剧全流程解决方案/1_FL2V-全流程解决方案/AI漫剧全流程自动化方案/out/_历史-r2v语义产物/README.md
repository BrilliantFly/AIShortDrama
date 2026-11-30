# 历史 r2v 语义产物（勿用于 fl2v）

本目录 3 个 JSON 是 2026-11-21 r2v 时代的 EP001-G01 装配产物，2026-11-30 fl2v 排查时从 `out/` 根隔离至此。

## 为什么隔离

实测这 3 个文件是 **r2v 语义**，不是 fl2v：

| 字段 | 实测值 | fl2v 应为 |
|---|---|---|
| `global.taskType` | `r2v — 参考主体生视频` | `fl2v — 首尾帧生视频(First-Last Frame)` |
| 段 `taskType` | `""`（空） | 非空 fl2v 任务名 |
| `refs` | 4 槽（身份板/场景板/服装板） | 仅 index0 首帧 |
| `genImage.imageFile` | `""` | 相对 input 的首帧全路径 |
| 段 prompt | 六段式 `<Picture N>` / `subject_definitions` | 用户描述 + 段尾 `Audio:` 标签 |

若把这些文件当成 fl2v 模板复用 / 拖进 ComfyUI / 喂 `--shots-dir`，会产出**丢首帧像素锚**的视频——fl2v 的全部身份锁定失效。文件名加 `_R2V_勿用于fl2v` 后缀即为防误用警示。

## 处置

- **保留**仅为历史留痕（对照 r2v→fl2v 契约差异），不参与任何现役出片。
- 需要 fl2v 产物时，走现役链路：`csv_to_timeline.py`（自动按底座判定 fl2v 契约）或权威库 `2_工作流/02-漫剧/02-H3漫剧流程/01-fl2v/fl2v正式出片-构造与提交.py`。
- 详细排查结论见 `7_经验库/fl2v方案-官方导演台符合性排查_20261130.md` §三 H1。
