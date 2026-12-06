# 引用副本目录（AutoSkills 自包含引用层）

> 位于 `vendor/引用/`。`vendor/` 是 AutoSkills 的外部副本收纳层，集中放置门禁、引用、参考 skill 三类原件副本；其内部结构与中文目录名保持不变。

本目录及其同级的 `vendor/参考SKILLS/`、`vendor/门禁/` 共同构成 AutoSkills 的全部外部引用副本。**所有文件均相对 AutoSkills 根引用，禁止绝对路径与包外路径**（规则见 `../../节点契约/00-契约规范.md`“引用与路径纪律”）。

| 目录 | 内容 | 源（仅留痕，不构成引用） | 分类原则 |
|---|---|---|---|
| `方案文档/fl2v/`、`方案文档/r2v/` | H3-vibe 生产线操作手册、N5 双卡、EP001 全档案、复盘、README、审核报告 | `1_AI漫剧全流程解决方案/{1_FL2V,2_R2V}-全流程解决方案/` | 按路线分；只收被本包引用的文档 |
| `实跑脚本/fl2v/` | 站位四件套、连续出图器、配音流水线、后期与质检、check_storyboard_frames | fl2v `AI漫剧全流程自动化方案/` + `D:/剧本及分镜/未说出口/分镜/out/` | 按用途子目录分；脚本原件不改 |
| `实跑脚本/r2v/` | csv_to_timeline、paths、pipeline_common、prepare_project、probe_refs、render_submit、后期与质检 | r2v `AI漫剧全流程自动化方案/` | 同上 |
| `交付工具/` | delivery_qc、mix_background、prepare_two_versions | `6_剪辑/tools/` | 剪辑/交付层工具 |

同级 `vendor/门禁/fl2v/`、`vendor/门禁/r2v/` 为两路线 h3_lint 全量副本（含质量链与装配器）；`vendor/参考SKILLS/` 为参考 skill 原件副本。目录内文件为**原版快照**，其内容中的历史路径叙述属于资料原文；本包自身引用一律走相对路径。
