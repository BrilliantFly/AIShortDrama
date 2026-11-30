# 官方参考文件（MiniMax-H3 · h3-prompt-writing）

> **这是唯一权威基准**。本地 r2v 规则（手册 0.5 / 0.6）、门禁断言（`h3_lint/check_prompt_content.py` 第 6~12 条）
> 全部按这两份文件逐条对齐。**冲突时以官方为准。**

| 文件 | 大小 | 用途 | 来源 |
|---|---|---|---|
| `ref-en.txt` | 23,553 B | **Full-Reference / Ref2VA 模式**改写输出格式：六段结构、四类标签语义、summary 任务类型表、retention 标记集、detailed_description 规则、音频段规则、完整示例 | `https://raw.githubusercontent.com/MiniMax-AI/MiniMax-H3/main/skills/h3-prompt-writing/references/ref-en.txt` |
| `base-en.txt` | 15,773 B | **T2VA / I2VA / FL2VA / L2VA** 通用格式：指令行、三核心字段、镜头与切点、运镜三维度词表、说话人与对白 `<d>`、画面文字、声音段、四个案例 | `https://raw.githubusercontent.com/MiniMax-AI/MiniMax-H3/main/skills/h3-prompt-writing/references/base-en.txt` |
| `SKILL.md` | 2,623 B | 官方 skill 工作流（4 步）与输出要求：**「Preserve the exact field names, section order, labels, and timing notation from the selected guide.」** | `https://raw.githubusercontent.com/MiniMax-AI/MiniMax-H3/main/skills/h3-prompt-writing/SKILL.md` |

抓取日期：2026-11-30（上游 `main` 分支）。

> **注意**：官方仓库**没有** `ref-zh.txt` / `ref-ja.txt`（实测 HTTP 404），中文版参考不存在。
> 本地所有中文规则均为对英文原文的翻译对齐，不存在「官方中文版」可直接引用。
