# 门禁副本目录（AutoSkills 自包含门禁层）

> 位于 `vendor/门禁/`。`vendor/` 是 AutoSkills 的外部副本收纳层，集中放置门禁、引用、参考 skill 三类原件副本；其内部三个中文目录名与结构保持不变，引用一律相对 AutoSkills 根（规则见 `../../节点契约/00-契约规范.md`）。

- `fl2v/`：fl2v 路线 h3_lint 全量副本（含 run_quality_chain.py、check_fl2v_timeline.py、csv_to_timeline.py）
- `r2v/`：r2v 路线 h3_lint 全量副本（含 check_prompt_content.py 官方断言、check_shot_size_ladder.py、run_quality_chain.py、csv_to_timeline.py）

registry 的 `gate_root` / `r2v_gate_root` 分别相对 AutoSkills 根指向这两个目录；`orchestrator.py` 统一按 FLOW 解析。副本中的 `run_quality_chain.py` 已把内部路径依赖改为相对自身（`SKILLS = HERE.parents[2]/"SKILLS"`，`PLAN = HERE`），其余脚本保持原版快照不动。原版 `1_AI漫剧全流程解决方案/` 下文件一律不改。
