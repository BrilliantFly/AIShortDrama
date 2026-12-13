# AutoSkills 完整目录

 > 生成：2026-12-05；计数更新：2026-12-13（awesome-prompts + Humanizer-zh/lieflat 参考件 + 词汇检索表/动作库/工具链评估/去AI味接线表 + auto_retry 测试，按实际文件数刷新） ｜ 根：`探索/漫剧全流程工作流/AutoSkills/` ｜ 一切引用相对本包根（规则见 `节点契约/00-契约规范.md`「引用与路径纪律」及 `工作流总手册.md` 第十五节）

| 一级目录 | 文件 | 子目录 | 职责 |
|---|---:|---:|---|
| `SKILLS/` | 299 | 42 | 实现层：17 节点 SKILL + references + 门禁脚本（含 ASR/字幕门、真实转写回放、静帧硬门、H7/H8 防线、调度图门、轴线连续性门、台词估时门、提示词红线门、首尾帧边界门、特效归属门、细纲契约门、去AI味表达层门） |
| `implementations/` | 3 | 4 | 扩展层：可热切换运镜实现三套 |
| `tools/` | 2 | 0 | 调度层：orchestrator.py + vendor_manifest.py（副本指纹） |
| `vendor/` | 1594 | 402 | 外部副本收纳层：门禁/引用/参考SKILLS 三类原件副本 + MANIFEST.json + SOURCE_MAP.json + 网络下载参考 SKILL 19 项 |
| `节点契约/` | 6 | 0 | 规范层：契约、派生源与首帧内容审查清单 |
| （根目录文件） | 4 | — | SKILL.md / registry.json / 工作流总手册.md / AutoSkills完整目录.md |

## vendor/ 外部副本分类

| 子目录 | 文件 | 内容 |
|---|---:|---|
| `vendor/参考SKILLS/` | 1437 | 见该目录 README 或上级说明 |
| `vendor/引用/` | 76 | 见该目录 README 或上级说明 |
| `vendor/门禁/` | 69 | 见该目录 README 或上级说明 |

## 树形清单

```text
AutoSkills/
├─ AutoSkills完整目录.md
├─ SKILL.md
├─ registry.json
├─ 工作流总手册.md
├─ SKILLS/
│   ├─ 00-项目路由/
│   │   ├─ references/
│   │   │   ├─ form-cards/
│   │   │   │   ├─ Q版表达.md
│   │   │   │   ├─ 二维动态漫.md
│   │   │   │   ├─ 国漫二次元.md
│   │   │   │   ├─ 实拍.md
│   │   │   │   ├─ 水墨笔触.md
│   │   │   │   └─ 风格化三维.md
│   │   │   ├─ contract-and-ownership.md
│   │   │   ├─ creator-documents.md
│   │   │   ├─ creator-workflow.md
│   │   │   ├─ knowhow-index.md
│   │   │   ├─ look-development.md
│   │   │   ├─ production-form-profiles.md
│   │   │   ├─ reference-roles.md
│   │   │   └─ runtime-preflight.md
│   │   └─ SKILL.md
│   ├─ 01-原著分析/
│   │   ├─ references/
│   │   │   ├─ adaptation-triage.md
│   │   │   ├─ adaptation-value.md
│   │   │   ├─ aggregation-and-entities.md
│   │   │   ├─ chapter-extraction.md
│   │   │   ├─ module-action.md
│   │   │   ├─ module-horror.md
│   │   │   └─ stage-contract.md
│   │   └─ SKILL.md
│   ├─ 02-开发分集/
│   │   ├─ references/
│   │   │   ├─ genre-cards/
│   │   │   │   ├─ 亲子隐秘.md
│   │   │   │   ├─ 仙侠修真.md
│   │   │   │   ├─ 动作任务.md
│   │   │   │   ├─ 古装权谋.md
│   │   │   │   ├─ 复仇打脸.md
│   │   │   │   ├─ 家庭关系.md
│   │   │   │   ├─ 悬疑规则.md
│   │   │   │   ├─ 生活流.md
│   │   │   │   ├─ 破镜重圆.md
│   │   │   │   ├─ 系统流.md
│   │   │   │   ├─ 职场喜剧.md
│   │   │   │   ├─ 豪门婚恋.md
│   │   │   │   ├─ 身份错位.md
│   │   │   │   ├─ 逆袭.md
│   │   │   │   └─ 重生穿越.md
│   │   │   ├─ adaptation-craft.md
│   │   │   ├─ creative-reference-intake.md
│   │   │   ├─ director-brief-craft.md
│   │   │   ├─ episode-design.md
│   │   │   ├─ film-style-visual-reference.md
│   │   │   ├─ genre-and-hook-playbook.md
│   │   │   ├─ genre-cards.md
│   │   │   ├─ mechanism-loop.md
│   │   │   ├─ module-action.md
│   │   │   ├─ module-ai-director.md
│   │   │   ├─ module-horror.md
│   │   │   ├─ multi-episode-intake.md
│   │   │   ├─ music-style-packs.md
│   │   │   ├─ premise-devices.md
│   │   │   ├─ reveal-reversal-payoff.md
│   │   │   ├─ serial-character-and-memory.md
│   │   │   ├─ stage-contract.md
│   │   │   ├─ story-craft.md
│   │   │   └─ style-packs.md
│   │   └─ SKILL.md
│   ├─ 03-剧本创作/
│   │   ├─ references/
│   │   │   ├─ density-scoring-sheet.md
│   │   │   ├─ dialogue-craft.md
│   │   │   ├─ production-format-dialect.md
│   │   │   ├─ scene-sound-dramaturgy.md
│   │   │   ├─ screenplay-format.md
│   │   │   ├─ script-craft.md
│   │   │   └─ stage-contract.md
│   │   ├─ scripts/
│   │   │   ├─ duration_estimate.py
│   │   │   └─ screenplay_index.py
│   │   └─ SKILL.md
│   ├─ 04-节奏审计/
│   │   ├─ references/
│   │   │   ├─ 02-剧情功能与镜头方案.md
│   │   │   ├─ MICRO_BEATS.md
│   │   │   └─ MINIMAX_H3_CINEMATIC_RHYTHM.md
│   │   └─ SKILL.md
│   ├─ 05-视觉资产/
│   │   ├─ references/
│   │   │   ├─ image-prompts/
│   │   │   │   ├─ asset-export-blocks.md
│   │   │   │   ├─ character-and-look.md
│   │   │   │   ├─ character-archetype-gallery.md
│   │   │   │   ├─ character-reference-board.md
│   │   │   │   ├─ common-recipe.md
│   │   │   │   ├─ edit-and-revision.md
│   │   │   │   ├─ empty-shot-recipe.md
│   │   │   │   ├─ location-plate.md
│   │   │   │   ├─ look-and-state-variant.md
│   │   │   │   ├─ lookdev-frame.md
│   │   │   │   ├─ production-sheet-recipes.md
│   │   │   │   ├─ prop-plate.md
│   │   │   │   └─ stage-contract.md
│   │   │   ├─ HELL_GRIND_ADAPTATION.md
│   │   │   ├─ asset-design-guide.md
│   │   │   ├─ asset-review-checklist.md
│   │   │   ├─ character-and-look.md
│   │   │   ├─ continuity-and-locks.md
│   │   │   ├─ continuity-delta.md
│   │   │   ├─ continuity-lock.md
│   │   │   ├─ ComfyUI工具链适配性评估_20261213.md
│   │   │   ├─ era-anchors.md
│   │   │   ├─ identity-vs-variant.md
│   │   │   ├─ location-and-view.md
│   │   │   ├─ occurrence-extraction.md
│   │   │   ├─ output-format.md
│   │   │   ├─ prop-and-state.md
│   │   │   ├─ stage-contract.md
│   │   │   └─ voice-direction.md
│   │   └─ SKILL.md
│   ├─ 06-分镜骨架/
│   │   ├─ references/
│   │   │   ├─ blocking-playbooks.md
│   │   │   ├─ comic-keyframe-lexicon.md
│   │   │   ├─ coverage-audition.md
│   │   │   ├─ index.md
│   │   │   ├─ keyframe-craft.md
│   │   │   ├─ long-shot-beats.md
│   │   │   ├─ manual-to-storyboard.md
│   │   │   ├─ maxdirector-blocking-faq.md
│   │   │   ├─ ng-storyboard-export.md
│   │   │   ├─ ng-storyboard-runbook.md
│   │   │   ├─ production-shot-grammar.md
│   │   │   ├─ scene-visual-plan.md
│   │   │   ├─ screenplay-to-keyframe-example.md
│   │   │   ├─ shot-craft.md
│   │   │   ├─ shot-handoff.md
│   │   │   ├─ shot-revision-identity.md
│   │   │   ├─ stage-contract.md
│   │   │   ├─ stage-gate-confirmation.md
│   │   │   ├─ storyboard-sheet-recipe.md
│   │   │   ├─ transitions-craft.md
│   │   │   └─ voicetrack-renderability.md
│   │   └─ SKILL.md
│   ├─ 07-运镜设计/
│   │   ├─ references/
│   │   │   ├─ 01-情绪与镜头的对应.md
│   │   │   ├─ 04-运镜.md
│   │   │   ├─ CAMERA_EMOTION.md
│   │   │   ├─ audience-reveal.md
│   │   │   ├─ camera-move-rewrites.md
│   │   │   └─ hollywood-camera-lexicon.md
│   │   └─ SKILL.md
│   ├─ 08-表演动作/
│   │   ├─ references/
│   │   │   ├─ MICRO_BEATS.md
│   │   │   ├─ MINIMAX_H3_ACTOR_DIALOGUE_CRAFT.md
│   │   │   ├─ MINIMAX_H3_EMOTION_PERFORMANCE.md
│   │   │   ├─ MINIMAX_H3_MICRO_EXPRESSION.md
│   │   │   ├─ action-choreography.md
│   │   │   ├─ fight-craft.md
│   │   │   ├─ fight-shot-budget.md
│   │   │   ├─ martial-action-library.md
│   │   │   └─ physical-interaction-craft.md
│   │   └─ SKILL.md
│   ├─ 09-光影构图/
│   │   ├─ references/
│   │   │   ├─ 02-剧情功能与镜头方案.md
│   │   │   ├─ 03-景别机位与朝向.md
│   │   │   ├─ 05-构图与画幅.md
│   │   │   ├─ books-map.md
│   │   │   ├─ color_emotion.md
│   │   │   ├─ composition.md
│   │   │   ├─ emotion_shot_mapping.md
│   │   │   ├─ lighting-craft.md
│   │   │   ├─ lighting.md
│   │   │   ├─ parasite-case.md
│   │   │   ├─ shot-library.md
│   │   │   ├─ templates.md
│   │   │   └─ worked-example.md
│   │   └─ SKILL.md
│   ├─ 10-声音设计/
│   │   ├─ references/
│   │   │   ├─ MINIMAX_H3_AUDIO_REFERENCE_BINDING.md
│   │   │   ├─ MINIMAX_H3_LONG_SCRIPT_UNITS.md
│   │   │   ├─ module-horror.md
│   │   │   └─ voice-layer-craft.md
│   │   └─ SKILL.md
│   ├─ 11-转场连续性/
│   │   ├─ references/
│   │   │   ├─ 06-连续性与分镜.md
│   │   │   ├─ MINIMAX_H3_CROSS_CLIP_EDIT_CONTINUITY.md
│   │   │   └─ ai_cinematography.md
│   │   └─ SKILL.md
│   ├─ 12-视频提示词/
│   │   ├─ references/
│   │   │   ├─ 07-提示词写法.md
│   │   │   ├─ MINIMAX_H3_DIRECTORIAL_NATURAL_LANGUAGE.md
│   │   │   ├─ MINIMAX_H3_SCENE_GROUNDING_AND_RUNTIME.md
│   │   │   ├─ MINIMAX_H3_TIMING_ENGINEERING.md
│   │   │   ├─ PROMPT_PATTERNS.md
│   │   │   ├─ camera-audio-continuity.md
│   │   │   ├─ delivery-profile.md
│   │   │   ├─ episode-extend-chaining.md
│   │   │   ├─ generability.md
│   │   │   ├─ minimax-h3.md
│   │   │   ├─ model-and-delivery-profiles.md
│   │   │   ├─ module-ai-director.md
│   │   │   ├─ motion-recipe.md
│   │   │   ├─ performance-action-timing.md
│   │   │   ├─ platform-safety-lexicon.md
│   │   │   ├─ production-prompt-grammar.md
│   │   │   ├─ seedance-2.0.md
│   │   │   ├─ stage-contract.md
│   │   │   ├─ target-model-profile.md
│   │   │   ├─ wan-3.0.md
│   │   │   └─ 镜头词汇检索表-awesome-prompts摘录.md
│   │   └─ SKILL.md
│   ├─ 13-媒体生产/
│   │   ├─ references/
│   │   │   ├─ providers/
│   │   │   │   ├─ gpt-image-2.md
│   │   │   │   ├─ minimax-h3-video.md
│   │   │   │   ├─ minimax-music.md
│   │   │   │   ├─ minimax-speech.md
│   │   │   │   └─ seedance.md
│   │   │   ├─ adapter-contract.md
│   │   │   ├─ builtin-providers.md
│   │   │   ├─ 动作库-动作到物理事实映射表.md
│   │   │   └─ 去AI味分环节接线表.md
│   │   ├─ SKILL.md
│   │   ├─ export_h3_timeline.py
│   │   └─ export_h3_timeline_tests.py
│   ├─ 14-剪辑成片/
│   │   ├─ references/
│   │   │   ├─ cut-craft.md
│   │   │   ├─ delivery-verify.md
│   │   │   ├─ generated-footage.md
│   │   │   ├─ pickup-and-alternate.md
│   │   │   ├─ sound-and-subtitles.md
│   │   │   ├─ stage-contract.md
│   │   │   └─ still-cuts.md
│   │   └─ SKILL.md
│   ├─ 15-审片验收/
│   │   ├─ references/
│   │   │   ├─ anti-template-repair.md
│   │   │   ├─ content-quality-rubric.md
│   │   │   ├─ generated-media.md
│   │   │   ├─ production-quality-gates.md
│   │   │   ├─ project-calibration.md
│   │   │   ├─ review-and-fixtures.md
│   │   │   ├─ review-method.md
│   │   │   ├─ rubric-assets-prompts.md
│   │   │   ├─ rubric-fight-action.md
│   │   │   ├─ rubric-source-analysis.md
│   │   │   ├─ rubric-story-script.md
│   │   │   ├─ rubric-visual-motion.md
│   │   │   └─ stage-contract.md
│   │   └─ SKILL.md
│   ├─ 16-对标拆解/
│   │   ├─ references/
│   │   │   ├─ 09-附录-从成片反推机位.md
│   │   │   ├─ breakdown-dimensions.md
│   │   │   ├─ gap-and-learning-loop.md
│   │   │   ├─ measure-and-read.md
│   │   │   ├─ reconstruct.md
│   │   │   └─ stage-contract.md
│   │   └─ SKILL.md
│   ├─ README.md
│   ├─ action_budget_tests.py
│   ├─ asr_real_replay_tests.py
│   ├─ asr_subtitles_tests.py
│   ├─ aesthetic_tests.py
│   ├─ check_action_budget.py
│   ├─ check_aesthetic.py
│   ├─ check_asr_subtitles.py
│   ├─ check_asset_plates.py（2026-12-10 补：资产板出图后机器自检门，C0，先于 C10 人工审核）
│   ├─ asset_plates_tests.py（2026-12-10 补：9 项）
│   ├─ check_axis_continuity.py
│   ├─ check_continuity_selfcheck.py（2026-12-08 补：C-to-C/S-to-S 可机检项+人工清单）
│   ├─ check_outline_contract.py（2026-12-09 补：细纲契约写前硬门 intent 三字段）
│   ├─ check_deslop_lint.py（2026-12-09 补：去AI味表达层机械套话门）
│   ├─ check_beat_grid.py（2026-12-09 补：音乐卡点/剪辑率 opt-in 门，6 ERROR+6 WARN）
│   ├─ check_blocking_plan.py
│   ├─ check_blocking_prompts.py
│   ├─ check_dialogue_voice_plan.py
│   ├─ check_env_paths.py
│   ├─ check_frame_pairing.py
│   ├─ check_lighting.py
│   ├─ check_prompt_redline.py
│   ├─ check_sound_layers.py
│   ├─ check_storyboard_frames.py
│   ├─ check_staging_coarse.py
│   ├─ check_timing_budget.py
│   ├─ check_vfx_plan.py
│   ├─ continuity_gate_tests.py（2026-12-08 补：连续性自检门回归）
│   ├─ outline_contract_tests.py（2026-12-09 补：11 项）
│   ├─ deslop_tests.py（2026-12-09 补：12 项）
│   ├─ beat_grid_tests.py（2026-12-09 补：22 项）
│   ├─ craft_gates_tests.py
│   ├─ h78_defense_tests.py
│   ├─ staging_prompt_gates_tests.py
│   ├─ vfx_gate_tests.py
│   ├─ lighting_tests.py
│   ├─ sound_layers_tests.py
│   ├─ staging_gates_tests.py
│   ├─ storyboard_frames_tests.py
│   └─ 字段契约.md
├─ implementations/
│   └─ camera/
│       ├─ director-camera/
│       │   └─ manifest.json
│       ├─ drama-camera/
│       │   └─ manifest.json
│       └─ universal-camera/
│           └─ manifest.json
├─ tools/
│   ├─ orchestrator.py
│   └─ vendor_manifest.py
├─ vendor/
│   ├─ MANIFEST.json
│   ├─ 参考SKILLS/
│   │   ├─ ai-drama-director/
│   │   │   ├─ SKILL.md
│   │   │   └─ _skillhub_meta.json
│   │   ├─ awesome-prompts/
│   │   │   ├─ Cinematography_Prompt_Engineer.txt
│   │   │   ├─ LICENSE
│   │   │   └─ video_gen_prompting.txt
│   │   ├─ chinese-novelist-skill-master/
│   │   │   ├─ .claude/
│   │   │   │   └─ settings.local.json
│   │   │   ├─ .github/
│   │   │   │   └─ FUNDING.yml
│   │   │   ├─ assets/
│   │   │   │   ├─ beginning-01.png
│   │   │   │   ├─ ending-01.png
│   │   │   │   ├─ ending-02.png
│   │   │   │   ├─ infistar-banner.png
│   │   │   │   ├─ memory-demo.png
│   │   │   │   ├─ phase1-qa.png
│   │   │   │   ├─ phase2-plan.png
│   │   │   │   ├─ phase3-writing.png
│   │   │   │   └─ phase4-done.png
│   │   │   ├─ references/
│   │   │   │   ├─ flows/
│   │   │   │   │   ├─ chapter-checklist.md
│   │   │   │   │   ├─ phase0-initialization.md
│   │   │   │   │   ├─ phase1-layer1-core.md
│   │   │   │   │   ├─ phase1-layer2-customize.md
│   │   │   │   │   ├─ phase1-layer3-title.md
│   │   │   │   │   ├─ phase2-planning.md
│   │   │   │   │   ├─ phase3-writing.md
│   │   │   │   │   ├─ phase4-validation.md
│   │   │   │   │   └─ shared-infrastructure.md
│   │   │   │   ├─ guides/
│   │   │   │   │   ├─ chapter-guide.md
│   │   │   │   │   ├─ chapter-template.md
│   │   │   │   │   ├─ character-building.md
│   │   │   │   │   ├─ character-template.md
│   │   │   │   │   ├─ content-expansion.md
│   │   │   │   │   ├─ dialogue-writing.md
│   │   │   │   │   ├─ hook-techniques.md
│   │   │   │   │   ├─ outline-template.md
│   │   │   │   │   ├─ plot-structures.md
│   │   │   │   │   └─ title-guide.md
│   │   │   │   ├─ action-duel.md
│   │   │   │   ├─ chapter-guide.md
│   │   │   │   ├─ chapter-template.md
│   │   │   │   ├─ character-building.md
│   │   │   │   ├─ character-template.md
│   │   │   │   ├─ consistency.md
│   │   │   │   ├─ content-expansion.md
│   │   │   │   ├─ density-scoring-sheet.md
│   │   │   │   ├─ dialogue-writing.md
│   │   │   │   ├─ hook-techniques.md
│   │   │   │   ├─ outline-template.md
│   │   │   │   ├─ plot-structures.md
│   │   │   │   ├─ quality-checklist.md
│   │   │   │   ├─ renderable-dialogue.md
│   │   │   │   ├─ scene-beats.md
│   │   │   │   ├─ scene-template.md
│   │   │   │   ├─ style-era-guide.md
│   │   │   │   ├─ visual-settings-mapping.md
│   │   │   │   └─ wuxia-prose.md
│   │   │   ├─ scripts/
│   │   │   │   ├─ check_chapter_wordcount.mjs
│   │   │   │   ├─ check_chapter_wordcount.py
│   │   │   │   ├─ check_dialogue_list.py
│   │   │   │   ├─ check_scene_density.py
│   │   │   │   ├─ check_text_metrics.py
│   │   │   │   └─ merge_novel_to_source.py
│   │   │   ├─ CHANGELOG.md
│   │   │   ├─ LICENSE
│   │   │   ├─ MERGE_MANIFEST.md
│   │   │   ├─ README.md
│   │   │   ├─ ROADMAP.md
│   │   │   └─ SKILL.md
│   │   ├─ Humanizer-zh/
│   │   │   ├─ LICENSE
│   │   │   └─ SKILL.md
│   │   ├─ lieflat-less-ai-tone/
│   │   │   ├─ DETECT.md
│   │   │   ├─ LICENSE
│   │   │   └─ SKILL.md
│   │   ├─ director-storyboard/
│   │   │   ├─ references/
│   │   │   │   ├─ ai_cinematography.md
│   │   │   │   ├─ cinematography.md
│   │   │   │   ├─ color_emotion.md
│   │   │   │   ├─ composition.md
│   │   │   │   ├─ emotion_shot_mapping.md
│   │   │   │   └─ lighting.md
│   │   │   ├─ LICENSE
│   │   │   ├─ README.md
│   │   │   ├─ SKILL.md
│   │   │   ├─ _skillhub_meta.json
│   │   │   └─ skill-card.md
│   │   ├─ drama-skills-main/
│   │   │   ├─ _backup_20261118_160500_cliff/
│   │   │   │   ├─ scripts/
│   │   │   │   │   └─ storyboard_lint.py
│   │   │   │   ├─ CHANGELOG.md
│   │   │   │   ├─ SKILL.md
│   │   │   │   ├─ action-choreography.md
│   │   │   │   ├─ blocking-playbooks.md
│   │   │   │   ├─ fight-shot-budget.md
│   │   │   │   └─ martial-action-library.md
│   │   │   ├─ _backup_20261118_164800_classicfilm/
│   │   │   │   ├─ scripts/
│   │   │   │   │   └─ storyboard_lint.py
│   │   │   │   ├─ CHANGELOG.md
│   │   │   │   ├─ SKILL.md
│   │   │   │   ├─ blocking-playbooks.md
│   │   │   │   ├─ common-recipe.md
│   │   │   │   ├─ empty-shot-recipe.md
│   │   │   │   ├─ fight-shot-budget.md
│   │   │   │   ├─ minimax-h3.md
│   │   │   │   └─ shot-handoff.md
│   │   │   ├─ _backup_20261118_170500_lseries/
│   │   │   │   ├─ CHANGELOG.md
│   │   │   │   ├─ SKILL.md
│   │   │   │   ├─ blocking-playbooks.md
│   │   │   │   ├─ empty-shot-recipe.md
│   │   │   │   ├─ minimax-h3.md
│   │   │   │   ├─ storyboard_lint.py
│   │   │   │   └─ transitions-craft.md
│   │   │   └─ drama-skills-main/
│   │   │       ├─ .agents/
│   │   │       │   └─ notes/
│   │   │       │       ├─ implemented/
│   │   │       │       │   ├─ architecture/
│   │   │       │       │   │   ├─ 2026-07-16-rule-tiers-and-script-boundary.md
│   │   │       │       │   │   ├─ 2026-07-26-self-contained-skills.md
│   │   │       │       │   │   ├─ 2026-08-22-creator-first-five-documents.md
│   │   │       │       │   │   ├─ 2026-09-26-payoff-first-adaptation-and-rhythm-profile.md
│   │   │       │       │   │   └─ 2026-11-14-align-cross-script-markdown-parsers-and-contract-tests.md
│   │   │       │       │   ├─ bug-fix/
│   │   │       │       │   │   ├─ 2026-09-28-mixed-cut-audio-format.md
│   │   │       │       │   │   ├─ 2026-09-28-model-scoped-reaction-default.md
│   │   │       │       │   │   ├─ 2026-10-15-current-guide-contracts.md
│   │   │       │       │   │   ├─ 2026-10-15-polish-drama-assets.md
│   │   │       │       │   │   ├─ 2026-10-15-polish-drama-core.md
│   │   │       │       │   │   ├─ 2026-10-15-polish-drama-develop.md
│   │   │       │       │   │   ├─ 2026-10-15-polish-drama-edit.md
│   │   │       │       │   │   ├─ 2026-10-15-polish-drama-image-prompts.md
│   │   │       │       │   │   ├─ 2026-10-15-polish-drama-knowhow.md
│   │   │       │       │   │   ├─ 2026-10-15-polish-drama-novel-analyze.md
│   │   │       │       │   │   ├─ 2026-10-15-polish-drama-produce.md
│   │   │       │       │   │   ├─ 2026-10-15-polish-drama-review.md
│   │   │       │       │   │   ├─ 2026-10-15-polish-drama-storyboard.md
│   │   │       │       │   │   ├─ 2026-10-15-polish-drama-video-prompts.md
│   │   │       │       │   │   ├─ 2026-10-15-polish-drama-write.md
│   │   │       │       │   │   ├─ 2026-10-20-end-on-peak-keeps-outgoing-pressure.md
│   │   │       │       │   │   ├─ 2026-10-20-timing-chain-constraints-surface-early.md
│   │   │       │       │   │   ├─ 2026-10-29-english-dialogue-timed-by-word.md
│   │   │       │       │   │   └─ 2026-11-01-qc-dead-ends.md
│   │   │       │       │   ├─ feature/
│   │   │       │       │   │   ├─ 2026-08-06-single-page-creator-dashboard.md
│   │   │       │       │   │   ├─ 2026-09-26-dashboard-progress-first-screen-copy.md
│   │   │       │       │   │   ├─ 2026-09-27-dashboard-v2-stage-views.md
│   │   │       │       │   │   ├─ 2026-09-27-edit-cut-continuity.md
│   │   │       │       │   │   ├─ 2026-09-27-edit-screen-text-overlay.md
│   │   │       │       │   │   ├─ 2026-09-28-edit-continuous-moves-and-bed.md
│   │   │       │       │   │   ├─ 2026-09-28-edit-still-cuts.md
│   │   │       │       │   │   ├─ 2026-09-28-edit-voice-across-cuts.md
│   │   │       │       │   │   ├─ 2026-09-28-reaction-contact-keyframe-framing.md
│   │   │       │       │   │   ├─ 2026-09-28-voice-delivery-and-model-choice.md
│   │   │       │       │   │   ├─ 2026-09-28-voice-reference-binding.md
│   │   │       │       │   │   ├─ 2026-10-20-partial-check-groups-in-frame-locks.md
│   │   │       │       │   │   ├─ 2026-10-20-scene-blocking-and-camera-terms.md
│   │   │       │       │   │   ├─ 2026-10-20-seedance-2-limits-shot-load.md
│   │   │       │       │   │   ├─ 2026-10-27-storyboard-craft-judgment-supplements.md
│   │   │       │       │   │   ├─ 2026-10-29-edit-reaction-overlap.md
│   │   │       │       │   │   ├─ 2026-10-29-fight-craft.md
│   │   │       │       │   │   ├─ 2026-10-29-plan-slots-by-default.md
│   │   │       │       │   │   ├─ 2026-11-01-generation-probe-findings.md
│   │   │       │       │   │   ├─ 2026-11-01-trim-keeps-earned-peak.md
│   │   │       │       │   │   ├─ 2026-11-01-verify-audio-jumps.md
│   │   │       │       │   │   ├─ 2026-11-03-benchmark-breakdown-skill.md
│   │   │       │       │   │   ├─ 2026-11-04-breakdown-private-reconstruction.md
│   │   │       │       │   │   ├─ 2026-11-06-generation-continuity-learnings.md
│   │   │       │       │   │   ├─ 2026-11-10-generation-learnings-scale-and-shared-blocks.md
│   │   │       │       │   │   ├─ 2026-11-14-group-delivery-in-produce-and-edit.md
│   │   │       │       │   │   └─ 2026-11-16-video-to-script-reverse-engineering.md
│   │   │       │       │   ├─ process/
│   │   │       │       │   │   ├─ 2026-07-21-private-knowhow-and-protected-release-gate.md
│   │   │       │       │   │   ├─ 2026-09-08-model-behavior-probes-tracked-in-repo.md
│   │   │       │       │   │   ├─ 2026-09-16-readme-for-readers-not-engines.md
│   │   │       │       │   │   ├─ 2026-09-16-readme-masthead.md
│   │   │       │       │   │   ├─ 2026-09-18-readme-real-outputs-and-faq.md
│   │   │       │       │   │   ├─ 2026-10-03-clawhub-distribution.md
│   │   │       │       │   │   ├─ 2026-10-03-source-release-contract.md
│   │   │       │       │   │   ├─ 2026-10-20-reference-examples-independent-of-benchmark.md
│   │   │       │       │   │   └─ 2026-11-14-pin-ci-ubuntu-24-04-for-py39-and-playwright.md
│   │   │       │       │   ├─ simplification/
│   │   │       │       │   │   ├─ 2026-08-18-no-hand-maintained-hashes-in-artifacts.md
│   │   │       │       │   │   ├─ 2026-10-15-retire-legacy-authoring-templates.md
│   │   │       │       │   │   ├─ 2026-10-20-retire-legacy-json-checkers.md
│   │   │       │       │   │   ├─ 2026-11-05-idiomatic-chinese-and-short-drama-examples-polish.md
│   │   │       │       │   │   ├─ 2026-11-07-prune-redundant-and-low-signal-skill-instructions.md
│   │   │       │       │   │   ├─ 2026-11-14-eliminate-ai-jargon-and-breaking-field-renames.md
│   │   │       │       │   │   └─ 2026-11-14-relax-gates-consolidate-references-and-recalibrate-rules.md
│   │   │       │       │   └─ testing/
│   │   │       │       │       ├─ 2026-08-07-tests-prove-behavior-not-prose.md
│   │   │       │       │       └─ 2026-09-26-model-probe-round.md
│   │   │       │       └─ rejected/
│   │   │       │           └─ feature/
│   │   │       │               ├─ 2026-09-26-dashboard-benchmark.md
│   │   │       │               └─ 2026-10-29-style-direction-catalog.md
│   │   │       ├─ .clawhub/
│   │   │       │   ├─ README.md
│   │   │       │   └─ publish.json
│   │   │       ├─ .github/
│   │   │       │   └─ workflows/
│   │   │       │       ├─ ci.yml
│   │   │       │       ├─ publish-clawhub.yml
│   │   │       │       ├─ release.yml
│   │   │       │       └─ validate-clawhub.yml
│   │   │       ├─ .release/
│   │   │       │   └─ policy.json
│   │   │       ├─ docs/
│   │   │       │   ├─ assets/
│   │   │       │   │   └─ dashboard-zh.png
│   │   │       │   ├─ character-consistency-across-shots.md
│   │   │       │   ├─ character-turnaround-sheet-prompts.md
│   │   │       │   ├─ comic-drama-workflow.md
│   │   │       │   ├─ open-source-ai-short-drama-tools.md
│   │   │       │   ├─ open-source-short-drama-pipeline.md
│   │   │       │   ├─ real-outputs.md
│   │   │       │   ├─ real-outputs_EN.md
│   │   │       │   ├─ seedance-prompt-writing.md
│   │   │       │   ├─ short-drama-script-format-template.md
│   │   │       │   ├─ short-drama-storyboard-script-template.md
│   │   │       │   └─ source-release.md
│   │   │       ├─ evaluations/
│   │   │       │   ├─ content-quality-cases/
│   │   │       │   │   ├─ 01-romance-missed-voice.md
│   │   │       │   │   ├─ 02-comedy-wrong-banquet.md
│   │   │       │   │   ├─ 03-workplace-credit.md
│   │   │       │   │   ├─ 04-family-night-shift.md
│   │   │       │   │   ├─ 05-suspense-empty-room.md
│   │   │       │   │   ├─ 06-revenge-public-toast.md
│   │   │       │   │   ├─ 07-rural-rain-shelter.md
│   │   │       │   │   ├─ 08-fantasy-three-breaths.md
│   │   │       │   │   ├─ 09-historical-ledger-margin.md
│   │   │       │   │   ├─ 10-sports-pair-oar.md
│   │   │       │   │   ├─ 11-slice-life-clothesline.md
│   │   │       │   │   ├─ 12-scifi-cooling-rail.md
│   │   │       │   │   ├─ 13-music-borrowed-bow.md
│   │   │       │   │   ├─ 14-folk-horror-wet-hem.md
│   │   │       │   │   ├─ 15-children-kite-alley.md
│   │   │       │   │   └─ 16-rescue-three-locks.md
│   │   │       │   ├─ 让你管账号/
│   │   │       │   │   └─ reference-run/
│   │   │       │   │       ├─ .short-drama/
│   │   │       │   │       │   └─ state.json
│   │   │       │   │       ├─ 创作者决策/
│   │   │       │   │       │   └─ decisions.jsonl
│   │   │       │   │       ├─ 剧集/
│   │   │       │   │       │   └─ EP001/
│   │   │       │   │       │       ├─ assets/
│   │   │       │   │       │       │   ├─ continuity.jsonl
│   │   │       │   │       │       │   ├─ decisions.jsonl
│   │   │       │   │       │       │   ├─ image-prompt-specs.jsonl
│   │   │       │   │       │       │   └─ occurrences.jsonl
│   │   │       │   │       │       ├─ storyboard/
│   │   │       │   │       │       │   ├─ coverage.json
│   │   │       │   │       │       │   ├─ delivery-containers.jsonl
│   │   │       │   │       │       │   ├─ keyframes.jsonl
│   │   │       │   │       │       │   ├─ motion-specs.jsonl
│   │   │       │   │       │       │   ├─ music-specs.jsonl
│   │   │       │   │       │       │   └─ shots.jsonl
│   │   │       │   │       │       ├─ beats.jsonl
│   │   │       │   │       │       ├─ episode-card.json
│   │   │       │   │       │       ├─ screenplay-index.jsonl
│   │   │       │   │       │       ├─ screenplay.md
│   │   │       │   │       │       └─ voice-record-sheet.jsonl
│   │   │       │   │       ├─ 设定集/
│   │   │       │   │       │   ├─ characters.jsonl
│   │   │       │   │       │   ├─ location-views.jsonl
│   │   │       │   │       │   ├─ locations.jsonl
│   │   │       │   │       │   ├─ looks.jsonl
│   │   │       │   │       │   ├─ prop-states.jsonl
│   │   │       │   │       │   └─ props.jsonl
│   │   │       │   │       ├─ 输入/
│   │   │       │   │       │   └─ 长篇-让你管账号，你高燃混剪炸全网.txt
│   │   │       │   │       ├─ 项目开发/
│   │   │       │   │       │   ├─ source-analysis/
│   │   │       │   │       │   │   ├─ chapters/
│   │   │       │   │       │   │   │   ├─ ch-1-extract.md
│   │   │       │   │       │   │   │   ├─ ch-10-extract.md
│   │   │       │   │       │   │   │   ├─ ch-11-extract.md
│   │   │       │   │       │   │   │   ├─ ch-12-extract.md
│   │   │       │   │       │   │   │   ├─ ch-13-extract.md
│   │   │       │   │       │   │   │   ├─ ch-14-extract.md
│   │   │       │   │       │   │   │   ├─ ch-15-extract.md
│   │   │       │   │       │   │   │   ├─ ch-16-extract.md
│   │   │       │   │       │   │   │   ├─ ch-17-extract.md
│   │   │       │   │       │   │   │   ├─ ch-18-extract.md
│   │   │       │   │       │   │   │   ├─ ch-19-extract.md
│   │   │       │   │       │   │   │   ├─ ch-2-extract.md
│   │   │       │   │       │   │   │   ├─ ch-20-extract.md
│   │   │       │   │       │   │   │   ├─ ch-3-extract.md
│   │   │       │   │       │   │   │   ├─ ch-4-extract.md
│   │   │       │   │       │   │   │   ├─ ch-5-extract.md
│   │   │       │   │       │   │   │   ├─ ch-6-extract.md
│   │   │       │   │       │   │   │   ├─ ch-7-extract.md
│   │   │       │   │       │   │   │   ├─ ch-8-extract.md
│   │   │       │   │       │   │   │   └─ ch-9-extract.md
│   │   │       │   │       │   │   ├─ _index.json
│   │   │       │   │       │   │   ├─ _progress.md
│   │   │       │   │       │   │   ├─ adaptation-value.md
│   │   │       │   │       │   │   ├─ characters.md
│   │   │       │   │       │   │   ├─ episode-candidates.jsonl
│   │   │       │   │       │   │   ├─ rhythm-and-emotion.md
│   │   │       │   │       │   │   ├─ story-units.md
│   │   │       │   │       │   │   ├─ triage.md
│   │   │       │   │       │   │   └─ world.md
│   │   │       │   │       │   ├─ adaptation-map.jsonl
│   │   │       │   │       │   ├─ creative-brief.md
│   │   │       │   │       │   ├─ episode-map.jsonl
│   │   │       │   │       │   └─ story-engine.md
│   │   │       │   │       ├─ RUN-LOG.md
│   │   │       │   │       └─ short-drama.json
│   │   │       │   ├─ README.md
│   │   │       │   ├─ content-quality-config.json
│   │   │       │   ├─ content-quality-corpus.json
│   │   │       │   ├─ content-quality-generation-prompt.md
│   │   │       │   ├─ content-quality-judge-prompt.md
│   │   │       │   ├─ content-quality-rubric.md
│   │   │       │   ├─ content_quality_gate.py
│   │   │       │   └─ model-behavior-probes.md
│   │   │       ├─ examples/
│   │   │       │   ├─ creator-first/
│   │   │       │   │   ├─ EP001/
│   │   │       │   │   │   ├─ 分镜.md
│   │   │       │   │   │   ├─ 剧本.md
│   │   │       │   │   │   ├─ 图片提示词.md
│   │   │       │   │   │   ├─ 视觉设定.md
│   │   │       │   │   │   └─ 视频提示词.md
│   │   │       │   │   └─ README.md
│   │   │       │   ├─ excerpt-chain/
│   │   │       │   │   ├─ EP001-分镜.md
│   │   │       │   │   ├─ EP001-剧本.md
│   │   │       │   │   ├─ EP001-视频提示词.md
│   │   │       │   │   ├─ EP001-资产设定.md
│   │   │       │   │   └─ README.md
│   │   │       │   ├─ golden-project/
│   │   │       │   │   ├─ 创作者决策/
│   │   │       │   │   │   ├─ golden-acceptance.jsonl
│   │   │       │   │   │   └─ golden-production-acceptance.jsonl
│   │   │       │   │   ├─ 剧集/
│   │   │       │   │   │   ├─ EP001/
│   │   │       │   │   │   │   ├─ assets/
│   │   │       │   │   │   │   │   ├─ continuity.jsonl
│   │   │       │   │   │   │   │   ├─ decisions.jsonl
│   │   │       │   │   │   │   │   ├─ image-prompt-specs.jsonl
│   │   │       │   │   │   │   │   ├─ image-prompts.md
│   │   │       │   │   │   │   │   └─ occurrences.jsonl
│   │   │       │   │   │   │   ├─ storyboard/
│   │   │       │   │   │   │   │   ├─ coverage.json
│   │   │       │   │   │   │   │   ├─ keyframe-prompts.md
│   │   │       │   │   │   │   │   ├─ keyframes.jsonl
│   │   │       │   │   │   │   │   ├─ motion-specs.jsonl
│   │   │       │   │   │   │   │   ├─ shots.jsonl
│   │   │       │   │   │   │   │   └─ video-prompts.md
│   │   │       │   │   │   │   ├─ beats.jsonl
│   │   │       │   │   │   │   ├─ episode-card.json
│   │   │       │   │   │   │   ├─ screenplay-index.jsonl
│   │   │       │   │   │   │   └─ screenplay.md
│   │   │       │   │   │   ├─ EP002/
│   │   │       │   │   │   │   ├─ assets/
│   │   │       │   │   │   │   │   ├─ continuity.jsonl
│   │   │       │   │   │   │   │   ├─ decisions.jsonl
│   │   │       │   │   │   │   │   ├─ image-prompt-specs.jsonl
│   │   │       │   │   │   │   │   ├─ image-prompts.md
│   │   │       │   │   │   │   │   └─ occurrences.jsonl
│   │   │       │   │   │   │   ├─ storyboard/
│   │   │       │   │   │   │   │   ├─ coverage.json
│   │   │       │   │   │   │   │   ├─ keyframe-prompts.md
│   │   │       │   │   │   │   │   ├─ keyframes.jsonl
│   │   │       │   │   │   │   │   ├─ motion-specs.jsonl
│   │   │       │   │   │   │   │   ├─ shots.jsonl
│   │   │       │   │   │   │   │   └─ video-prompts.md
│   │   │       │   │   │   │   ├─ beats.jsonl
│   │   │       │   │   │   │   ├─ episode-card.json
│   │   │       │   │   │   │   ├─ screenplay-index.jsonl
│   │   │       │   │   │   │   └─ screenplay.md
│   │   │       │   │   │   ├─ EP003/
│   │   │       │   │   │   │   ├─ assets/
│   │   │       │   │   │   │   │   ├─ continuity.jsonl
│   │   │       │   │   │   │   │   ├─ decisions.jsonl
│   │   │       │   │   │   │   │   ├─ image-prompt-specs.jsonl
│   │   │       │   │   │   │   │   ├─ image-prompts.md
│   │   │       │   │   │   │   │   └─ occurrences.jsonl
│   │   │       │   │   │   │   ├─ storyboard/
│   │   │       │   │   │   │   │   ├─ coverage.json
│   │   │       │   │   │   │   │   ├─ keyframe-prompts.md
│   │   │       │   │   │   │   │   ├─ keyframes.jsonl
│   │   │       │   │   │   │   │   ├─ motion-specs.jsonl
│   │   │       │   │   │   │   │   ├─ shots.jsonl
│   │   │       │   │   │   │   │   └─ video-prompts.md
│   │   │       │   │   │   │   ├─ beats.jsonl
│   │   │       │   │   │   │   ├─ episode-card.json
│   │   │       │   │   │   │   ├─ screenplay-index.jsonl
│   │   │       │   │   │   │   └─ screenplay.md
│   │   │       │   │   │   ├─ EP004/
│   │   │       │   │   │   │   ├─ assets/
│   │   │       │   │   │   │   │   ├─ continuity.jsonl
│   │   │       │   │   │   │   │   ├─ decisions.jsonl
│   │   │       │   │   │   │   │   ├─ image-prompt-specs.jsonl
│   │   │       │   │   │   │   │   ├─ image-prompts.md
│   │   │       │   │   │   │   │   └─ occurrences.jsonl
│   │   │       │   │   │   │   ├─ storyboard/
│   │   │       │   │   │   │   │   ├─ coverage.json
│   │   │       │   │   │   │   │   ├─ keyframe-prompts.md
│   │   │       │   │   │   │   │   ├─ keyframes.jsonl
│   │   │       │   │   │   │   │   ├─ motion-specs.jsonl
│   │   │       │   │   │   │   │   ├─ shots.jsonl
│   │   │       │   │   │   │   │   └─ video-prompts.md
│   │   │       │   │   │   │   ├─ beats.jsonl
│   │   │       │   │   │   │   ├─ episode-card.json
│   │   │       │   │   │   │   ├─ screenplay-index.jsonl
│   │   │       │   │   │   │   └─ screenplay.md
│   │   │       │   │   │   ├─ EP005/
│   │   │       │   │   │   │   ├─ assets/
│   │   │       │   │   │   │   │   ├─ continuity.jsonl
│   │   │       │   │   │   │   │   ├─ decisions.jsonl
│   │   │       │   │   │   │   │   ├─ image-prompt-specs.jsonl
│   │   │       │   │   │   │   │   ├─ image-prompts.md
│   │   │       │   │   │   │   │   └─ occurrences.jsonl
│   │   │       │   │   │   │   ├─ storyboard/
│   │   │       │   │   │   │   │   ├─ coverage.json
│   │   │       │   │   │   │   │   ├─ keyframe-prompts.md
│   │   │       │   │   │   │   │   ├─ keyframes.jsonl
│   │   │       │   │   │   │   │   ├─ motion-specs.jsonl
│   │   │       │   │   │   │   │   ├─ shots.jsonl
│   │   │       │   │   │   │   │   └─ video-prompts.md
│   │   │       │   │   │   │   ├─ beats.jsonl
│   │   │       │   │   │   │   ├─ episode-card.json
│   │   │       │   │   │   │   ├─ screenplay-index.jsonl
│   │   │       │   │   │   │   └─ screenplay.md
│   │   │       │   │   │   ├─ EP006/
│   │   │       │   │   │   │   ├─ assets/
│   │   │       │   │   │   │   │   ├─ continuity.jsonl
│   │   │       │   │   │   │   │   ├─ decisions.jsonl
│   │   │       │   │   │   │   │   ├─ image-prompt-specs.jsonl
│   │   │       │   │   │   │   │   ├─ image-prompts.md
│   │   │       │   │   │   │   │   └─ occurrences.jsonl
│   │   │       │   │   │   │   ├─ storyboard/
│   │   │       │   │   │   │   │   ├─ coverage.json
│   │   │       │   │   │   │   │   ├─ keyframe-prompts.md
│   │   │       │   │   │   │   │   ├─ keyframes.jsonl
│   │   │       │   │   │   │   │   ├─ motion-specs.jsonl
│   │   │       │   │   │   │   │   ├─ shots.jsonl
│   │   │       │   │   │   │   │   └─ video-prompts.md
│   │   │       │   │   │   │   ├─ beats.jsonl
│   │   │       │   │   │   │   ├─ episode-card.json
│   │   │       │   │   │   │   ├─ screenplay-index.jsonl
│   │   │       │   │   │   │   └─ screenplay.md
│   │   │       │   │   │   ├─ EP007/
│   │   │       │   │   │   │   ├─ assets/
│   │   │       │   │   │   │   │   ├─ continuity.jsonl
│   │   │       │   │   │   │   │   ├─ decisions.jsonl
│   │   │       │   │   │   │   │   ├─ image-prompt-specs.jsonl
│   │   │       │   │   │   │   │   ├─ image-prompts.md
│   │   │       │   │   │   │   │   └─ occurrences.jsonl
│   │   │       │   │   │   │   ├─ storyboard/
│   │   │       │   │   │   │   │   ├─ coverage.json
│   │   │       │   │   │   │   │   ├─ keyframe-prompts.md
│   │   │       │   │   │   │   │   ├─ keyframes.jsonl
│   │   │       │   │   │   │   │   ├─ motion-specs.jsonl
│   │   │       │   │   │   │   │   ├─ shots.jsonl
│   │   │       │   │   │   │   │   └─ video-prompts.md
│   │   │       │   │   │   │   ├─ beats.jsonl
│   │   │       │   │   │   │   ├─ episode-card.json
│   │   │       │   │   │   │   ├─ screenplay-index.jsonl
│   │   │       │   │   │   │   └─ screenplay.md
│   │   │       │   │   │   └─ EP008/
│   │   │       │   │   │       ├─ assets/
│   │   │       │   │   │       │   ├─ continuity.jsonl
│   │   │       │   │   │       │   ├─ decisions.jsonl
│   │   │       │   │   │       │   ├─ image-prompt-specs.jsonl
│   │   │       │   │   │       │   ├─ image-prompts.md
│   │   │       │   │   │       │   └─ occurrences.jsonl
│   │   │       │   │   │       ├─ storyboard/
│   │   │       │   │   │       │   ├─ coverage.json
│   │   │       │   │   │       │   ├─ keyframe-prompts.md
│   │   │       │   │   │       │   ├─ keyframes.jsonl
│   │   │       │   │   │       │   ├─ motion-specs.jsonl
│   │   │       │   │   │       │   ├─ shots.jsonl
│   │   │       │   │   │       │   └─ video-prompts.md
│   │   │       │   │   │       ├─ beats.jsonl
│   │   │       │   │   │       ├─ episode-card.json
│   │   │       │   │   │       ├─ screenplay-index.jsonl
│   │   │       │   │   │       └─ screenplay.md
│   │   │       │   │   ├─ 审查/
│   │   │       │   │   │   ├─ findings.jsonl
│   │   │       │   │   │   └─ verdict.json
│   │   │       │   │   ├─ 设定集/
│   │   │       │   │   │   ├─ characters.jsonl
│   │   │       │   │   │   ├─ location-views.jsonl
│   │   │       │   │   │   ├─ locations.jsonl
│   │   │       │   │   │   ├─ looks.jsonl
│   │   │       │   │   │   ├─ prop-states.jsonl
│   │   │       │   │   │   └─ props.jsonl
│   │   │       │   │   ├─ 输入/
│   │   │       │   │   │   └─ premise.md
│   │   │       │   │   ├─ 项目开发/
│   │   │       │   │   │   ├─ creative-brief.md
│   │   │       │   │   │   ├─ episode-map.jsonl
│   │   │       │   │   │   └─ story-engine.md
│   │   │       │   │   ├─ README.md
│   │   │       │   │   └─ short-drama.json
│   │   │       │   └─ README.md
│   │   │       ├─ maintainers/
│   │   │       │   └─ skills/
│   │   │       │       └─ short-drama-knowhow/
│   │   │       │           ├─ agents/
│   │   │       │           │   └─ openai.yaml
│   │   │       │           ├─ references/
│   │   │       │           │   ├─ blind-forward-eval.md
│   │   │       │           │   ├─ cards-and-coverage.md
│   │   │       │           │   ├─ promotion-ledger.md
│   │   │       │           │   ├─ prompt-production-learning.md
│   │   │       │           │   └─ synthesis-and-promotion.md
│   │   │       │           └─ SKILL.md
│   │   │       ├─ skills/
│   │   │       │   ├─ short-drama/
│   │   │       │   │   ├─ agents/
│   │   │       │   │   │   └─ openai.yaml
│   │   │       │   │   ├─ assets/
│   │   │       │   │   │   ├─ dashboard/
│   │   │       │   │   │   │   ├─ app.js
│   │   │       │   │   │   │   ├─ index.html
│   │   │       │   │   │   │   ├─ styles.css
│   │   │       │   │   │   │   └─ tokens.css
│   │   │       │   │   │   ├─ project-template/
│   │   │       │   │   │   │   └─ short-drama.json
│   │   │       │   │   │   ├─ creator-decision.example.jsonl
│   │   │       │   │   │   ├─ production-observation.example.jsonl
│   │   │       │   │   │   └─ reference-observation.example.jsonl
│   │   │       │   │   ├─ references/
│   │   │       │   │   │   ├─ form-cards/
│   │   │       │   │   │   │   ├─ Q版表达.md
│   │   │       │   │   │   │   ├─ 二维动态漫.md
│   │   │       │   │   │   │   ├─ 国漫二次元.md
│   │   │       │   │   │   │   ├─ 实拍.md
│   │   │       │   │   │   │   ├─ 水墨笔触.md
│   │   │       │   │   │   │   └─ 风格化三维.md
│   │   │       │   │   │   ├─ audience-reveal.md
│   │   │       │   │   │   ├─ contract-and-ownership.md
│   │   │       │   │   │   ├─ creator-documents.md
│   │   │       │   │   │   ├─ creator-workflow.md
│   │   │       │   │   │   ├─ knowhow-index.md
│   │   │       │   │   │   ├─ look-development.md
│   │   │       │   │   │   ├─ pickup-and-alternate.md
│   │   │       │   │   │   ├─ production-form-profiles.md
│   │   │       │   │   │   ├─ reference-roles.md
│   │   │       │   │   │   └─ runtime-preflight.md
│   │   │       │   │   ├─ scripts/
│   │   │       │   │   │   ├─ creator_markdown_check.py
│   │   │       │   │   │   ├─ creator_views.py
│   │   │       │   │   │   ├─ dashboard_server.py
│   │   │       │   │   │   ├─ project_tool.py
│   │   │       │   │   │   └─ selftest.py
│   │   │       │   │   └─ SKILL.md
│   │   │       │   ├─ short-drama-assets/
│   │   │       │   │   ├─ agents/
│   │   │       │   │   │   └─ openai.yaml
│   │   │       │   │   ├─ references/
│   │   │       │   │   │   ├─ _备份/
│   │   │       │   │   │   │   ├─ 文件备份/
│   │   │       │   │   │   │   │   └─ character-and-look.md.bak-exec-20261202
│   │   │       │   │   │   │   └─ README.md
│   │   │       │   │   │   ├─ asset-design-guide.md
│   │   │       │   │   │   ├─ asset-review-checklist.md
│   │   │       │   │   │   ├─ character-and-look.md
│   │   │       │   │   │   ├─ continuity-and-locks.md
│   │   │       │   │   │   ├─ continuity-delta.md
│   │   │       │   │   │   ├─ continuity-lock.md
│   │   │       │   │   │   ├─ era-anchors.md
│   │   │       │   │   │   ├─ identity-vs-variant.md
│   │   │       │   │   │   ├─ location-and-view.md
│   │   │       │   │   │   ├─ occurrence-extraction.md
│   │   │       │   │   │   ├─ prop-and-state.md
│   │   │       │   │   │   ├─ stage-contract.md
│   │   │       │   │   │   └─ voice-direction.md
│   │   │       │   │   └─ SKILL.md
│   │   │       │   ├─ short-drama-breakdown/
│   │   │       │   │   ├─ agents/
│   │   │       │   │   │   └─ openai.yaml
│   │   │       │   │   ├─ references/
│   │   │       │   │   │   ├─ breakdown-dimensions.md
│   │   │       │   │   │   ├─ gap-and-learning-loop.md
│   │   │       │   │   │   ├─ measure-and-read.md
│   │   │       │   │   │   ├─ reconstruct.md
│   │   │       │   │   │   └─ stage-contract.md
│   │   │       │   │   ├─ scripts/
│   │   │       │   │   │   ├─ breakdown_tool.py
│   │   │       │   │   │   └─ selftest.py
│   │   │       │   │   └─ SKILL.md
│   │   │       │   ├─ short-drama-develop/
│   │   │       │   │   ├─ agents/
│   │   │       │   │   │   └─ openai.yaml
│   │   │       │   │   ├─ assets/
│   │   │       │   │   │   ├─ adaptation-map.example.jsonl
│   │   │       │   │   │   ├─ creative-brief.md
│   │   │       │   │   │   ├─ episode-map.jsonl
│   │   │       │   │   │   └─ story-engine.md
│   │   │       │   │   ├─ references/
│   │   │       │   │   │   ├─ genre-cards/
│   │   │       │   │   │   │   ├─ 亲子隐秘.md
│   │   │       │   │   │   │   ├─ 仙侠修真.md
│   │   │       │   │   │   │   ├─ 动作任务.md
│   │   │       │   │   │   │   ├─ 古装权谋.md
│   │   │       │   │   │   │   ├─ 复仇打脸.md
│   │   │       │   │   │   │   ├─ 家庭关系.md
│   │   │       │   │   │   │   ├─ 悬疑规则.md
│   │   │       │   │   │   │   ├─ 生活流.md
│   │   │       │   │   │   │   ├─ 破镜重圆.md
│   │   │       │   │   │   │   ├─ 系统流.md
│   │   │       │   │   │   │   ├─ 职场喜剧.md
│   │   │       │   │   │   │   ├─ 豪门婚恋.md
│   │   │       │   │   │   │   ├─ 身份错位.md
│   │   │       │   │   │   │   ├─ 逆袭.md
│   │   │       │   │   │   │   └─ 重生穿越.md
│   │   │       │   │   │   ├─ adaptation-craft.md
│   │   │       │   │   │   ├─ creative-reference-intake.md
│   │   │       │   │   │   ├─ director-brief-craft.md
│   │   │       │   │   │   ├─ episode-design.md
│   │   │       │   │   │   ├─ film-style-visual-reference.md
│   │   │       │   │   │   ├─ genre-and-hook-playbook.md
│   │   │       │   │   │   ├─ genre-cards.md
│   │   │       │   │   │   ├─ mechanism-loop.md
│   │   │       │   │   │   ├─ multi-episode-intake.md
│   │   │       │   │   │   ├─ music-style-packs.md
│   │   │       │   │   │   ├─ premise-devices.md
│   │   │       │   │   │   ├─ reveal-reversal-payoff.md
│   │   │       │   │   │   ├─ serial-character-and-memory.md
│   │   │       │   │   │   ├─ stage-contract.md
│   │   │       │   │   │   ├─ story-craft.md
│   │   │       │   │   │   └─ style-packs.md
│   │   │       │   │   ├─ scripts/
│   │   │       │   │   │   ├─ episode_intake.py
│   │   │       │   │   │   └─ selftest.py
│   │   │       │   │   └─ SKILL.md
│   │   │       │   ├─ short-drama-edit/
│   │   │       │   │   ├─ agents/
│   │   │       │   │   │   └─ openai.yaml
│   │   │       │   │   ├─ assets/
│   │   │       │   │   │   ├─ remotion/
│   │   │       │   │   │   │   ├─ src/
│   │   │       │   │   │   │   │   ├─ screen/
│   │   │       │   │   │   │   │   │   ├─ Caption.tsx
│   │   │       │   │   │   │   │   │   ├─ Card.tsx
│   │   │       │   │   │   │   │   │   ├─ CornerChip.tsx
│   │   │       │   │   │   │   │   │   ├─ ScreenText.tsx
│   │   │       │   │   │   │   │   │   ├─ SystemPanel.tsx
│   │   │       │   │   │   │   │   │   ├─ TaskPanel.tsx
│   │   │       │   │   │   │   │   │   ├─ chrome.tsx
│   │   │       │   │   │   │   │   │   └─ tokens.ts
│   │   │       │   │   │   │   │   ├─ Overlay.tsx
│   │   │       │   │   │   │   │   ├─ Root.tsx
│   │   │       │   │   │   │   │   ├─ Subtitles.tsx
│   │   │       │   │   │   │   │   ├─ font.ts
│   │   │       │   │   │   │   │   ├─ index.ts
│   │   │       │   │   │   │   │   ├─ rules.mjs
│   │   │       │   │   │   │   │   └─ schema.ts
│   │   │       │   │   │   │   ├─ README.md
│   │   │       │   │   │   │   ├─ package.json
│   │   │       │   │   │   │   ├─ remotion.config.ts
│   │   │       │   │   │   │   └─ tsconfig.json
│   │   │       │   │   │   └─ 剪辑单.md
│   │   │       │   │   ├─ references/
│   │   │       │   │   │   ├─ cut-craft.md
│   │   │       │   │   │   ├─ delivery-verify.md
│   │   │       │   │   │   ├─ editing-guide.md
│   │   │       │   │   │   ├─ generated-footage.md
│   │   │       │   │   │   ├─ sound-and-subtitles.md
│   │   │       │   │   │   ├─ stage-contract.md
│   │   │       │   │   │   └─ still-cuts.md
│   │   │       │   │   ├─ scripts/
│   │   │       │   │   │   ├─ edit_tool.py
│   │   │       │   │   │   └─ selftest.py
│   │   │       │   │   └─ SKILL.md
│   │   │       │   ├─ short-drama-image-prompts/
│   │   │       │   │   ├─ agents/
│   │   │       │   │   │   └─ openai.yaml
│   │   │       │   │   ├─ references/
│   │   │       │   │   │   ├─ _备份/
│   │   │       │   │   │   │   ├─ 文件备份/
│   │   │       │   │   │   │   │   ├─ character-and-look.md.bak-exec-20261202
│   │   │       │   │   │   │   │   ├─ location-plate.md.bak-exec-20261202
│   │   │       │   │   │   │   │   └─ location-plate.md.bak-w2-20261202
│   │   │       │   │   │   │   └─ README.md
│   │   │       │   │   │   ├─ asset-export-blocks.md
│   │   │       │   │   │   ├─ character-and-look.md
│   │   │       │   │   │   ├─ character-archetype-gallery.md
│   │   │       │   │   │   ├─ character-reference-board.md
│   │   │       │   │   │   ├─ common-recipe.md
│   │   │       │   │   │   ├─ edit-and-revision.md
│   │   │       │   │   │   ├─ empty-shot-recipe.md
│   │   │       │   │   │   ├─ location-plate.md
│   │   │       │   │   │   ├─ look-and-state-variant.md
│   │   │       │   │   │   ├─ lookdev-frame.md
│   │   │       │   │   │   ├─ production-sheet-recipes.md
│   │   │       │   │   │   ├─ prop-plate.md
│   │   │       │   │   │   ├─ review-and-fixtures.md
│   │   │       │   │   │   ├─ sheet-prompt-guide.md
│   │   │       │   │   │   ├─ stage-contract.md
│   │   │       │   │   │   └─ variants-and-edits.md
│   │   │       │   │   └─ SKILL.md
│   │   │       │   ├─ short-drama-novel-analyze/
│   │   │       │   │   ├─ agents/
│   │   │       │   │   │   └─ openai.yaml
│   │   │       │   │   ├─ assets/
│   │   │       │   │   │   └─ episode-candidate.example.jsonl
│   │   │       │   │   ├─ references/
│   │   │       │   │   │   ├─ adaptation-triage.md
│   │   │       │   │   │   ├─ adaptation-value.md
│   │   │       │   │   │   ├─ aggregation-and-entities.md
│   │   │       │   │   │   ├─ chapter-extraction.md
│   │   │       │   │   │   └─ stage-contract.md
│   │   │       │   │   ├─ scripts/
│   │   │       │   │   │   ├─ novel_index.py
│   │   │       │   │   │   └─ selftest.py
│   │   │       │   │   └─ SKILL.md
│   │   │       │   ├─ short-drama-produce/
│   │   │       │   │   ├─ agents/
│   │   │       │   │   │   └─ openai.yaml
│   │   │       │   │   ├─ references/
│   │   │       │   │   │   ├─ providers/
│   │   │       │   │   │   │   ├─ gpt-image-2.md
│   │   │       │   │   │   │   ├─ minimax-h3-video.md
│   │   │       │   │   │   │   ├─ minimax-music.md
│   │   │       │   │   │   │   ├─ minimax-speech.md
│   │   │       │   │   │   │   └─ seedance.md
│   │   │       │   │   │   ├─ adapter-contract.md
│   │   │       │   │   │   └─ builtin-providers.md
│   │   │       │   │   ├─ scripts/
│   │   │       │   │   │   ├─ fixture_adapter.py
│   │   │       │   │   │   ├─ production_tool.py
│   │   │       │   │   │   ├─ provider_adapters.py
│   │   │       │   │   │   └─ selftest.py
│   │   │       │   │   └─ SKILL.md
│   │   │       │   ├─ short-drama-review/
│   │   │       │   │   ├─ agents/
│   │   │       │   │   │   └─ openai.yaml
│   │   │       │   │   ├─ references/
│   │   │       │   │   │   ├─ anti-template-repair.md
│   │   │       │   │   │   ├─ generated-media.md
│   │   │       │   │   │   ├─ production-quality-gates.md
│   │   │       │   │   │   ├─ project-calibration.md
│   │   │       │   │   │   ├─ review-method.md
│   │   │       │   │   │   ├─ rubric-assets-prompts.md
│   │   │       │   │   │   ├─ rubric-fight-action.md
│   │   │       │   │   │   ├─ rubric-source-analysis.md
│   │   │       │   │   │   ├─ rubric-story-script.md
│   │   │       │   │   │   ├─ rubric-visual-motion.md
│   │   │       │   │   │   └─ stage-contract.md
│   │   │       │   │   └─ SKILL.md
│   │   │       │   ├─ short-drama-storyboard/
│   │   │       │   │   ├─ agents/
│   │   │       │   │   │   └─ openai.yaml
│   │   │       │   │   ├─ references/
│   │   │       │   │   │   ├─ action-choreography.md
│   │   │       │   │   │   ├─ blocking-playbooks.md
│   │   │       │   │   │   ├─ camera-move-rewrites.md
│   │   │       │   │   │   ├─ comic-keyframe-lexicon.md
│   │   │       │   │   │   ├─ coverage-audition.md
│   │   │       │   │   │   ├─ fight-craft.md
│   │   │       │   │   │   ├─ fight-shot-budget.md
│   │   │       │   │   │   ├─ index.md
│   │   │       │   │   │   ├─ keyframe-craft.md
│   │   │       │   │   │   ├─ lighting-craft.md
│   │   │       │   │   │   ├─ long-shot-beats.md
│   │   │       │   │   │   ├─ manual-to-storyboard.md
│   │   │       │   │   │   ├─ martial-action-library.md
│   │   │       │   │   │   ├─ maxdirector-blocking-faq.md
│   │   │       │   │   │   ├─ ng-storyboard-export.md
│   │   │       │   │   │   ├─ ng-storyboard-runbook.md
│   │   │       │   │   │   ├─ pending-ledger.md
│   │   │       │   │   │   ├─ physical-interaction-craft.md
│   │   │       │   │   │   ├─ production-shot-grammar.md
│   │   │       │   │   │   ├─ review-and-fixtures.md
│   │   │       │   │   │   ├─ scene-visual-plan.md
│   │   │       │   │   │   ├─ screenplay-to-keyframe-example.md
│   │   │       │   │   │   ├─ shot-craft.md
│   │   │       │   │   │   ├─ shot-handoff.md
│   │   │       │   │   │   ├─ shot-revision-identity.md
│   │   │       │   │   │   ├─ stage-contract.md
│   │   │       │   │   │   ├─ stage-gate-confirmation.md
│   │   │       │   │   │   ├─ storyboard-sheet-recipe.md
│   │   │       │   │   │   ├─ transitions-craft.md
│   │   │       │   │   │   ├─ voice-layer-craft.md
│   │   │       │   │   │   └─ voicetrack-renderability.md
│   │   │       │   │   ├─ scripts/
│   │   │       │   │   │   ├─ output_evidence_check.py
│   │   │       │   │   │   ├─ storyboard_lint.py
│   │   │       │   │   │   └─ storyboard_to_ng.py
│   │   │       │   │   └─ SKILL.md
│   │   │       │   ├─ short-drama-video-prompts/
│   │   │       │   │   ├─ agents/
│   │   │       │   │   │   └─ openai.yaml
│   │   │       │   │   ├─ references/
│   │   │       │   │   │   ├─ camera-audio-continuity.md
│   │   │       │   │   │   ├─ delivery-profile.md
│   │   │       │   │   │   ├─ episode-extend-chaining.md
│   │   │       │   │   │   ├─ generability.md
│   │   │       │   │   │   ├─ minimax-h3.md
│   │   │       │   │   │   ├─ model-and-delivery-profiles.md
│   │   │       │   │   │   ├─ motion-recipe.md
│   │   │       │   │   │   ├─ performance-action-timing.md
│   │   │       │   │   │   ├─ platform-safety-lexicon.md
│   │   │       │   │   │   ├─ production-prompt-grammar.md
│   │   │       │   │   │   ├─ review-and-fixtures.md
│   │   │       │   │   │   ├─ seedance-2.0.md
│   │   │       │   │   │   ├─ seedance-2.5.md
│   │   │       │   │   │   ├─ stage-contract.md
│   │   │       │   │   │   ├─ target-model-profile.md
│   │   │       │   │   │   ├─ video-prompt-guide.md
│   │   │       │   │   │   └─ wan-3.0.md
│   │   │       │   │   └─ SKILL.md
│   │   │       │   └─ short-drama-write/
│   │   │       │       ├─ agents/
│   │   │       │       │   └─ openai.yaml
│   │   │       │       ├─ assets/
│   │   │       │       │   └─ screenplay.md
│   │   │       │       ├─ references/
│   │   │       │       │   ├─ dialogue-craft.md
│   │   │       │       │   ├─ production-format-dialect.md
│   │   │       │       │   ├─ scene-handoff-capsule.md
│   │   │       │       │   ├─ scene-sound-dramaturgy.md
│   │   │       │       │   ├─ screenplay-format.md
│   │   │       │       │   ├─ script-craft.md
│   │   │       │       │   ├─ stage-contract.md
│   │   │       │       │   └─ substitutable-realization.md
│   │   │       │       ├─ scripts/
│   │   │       │       │   ├─ duration_estimate.py
│   │   │       │       │   ├─ screenplay_index.py
│   │   │       │       │   └─ selftest.py
│   │   │       │       └─ SKILL.md
│   │   │       ├─ tests/
│   │   │       │   ├─ fixtures/
│   │   │       │   │   └─ authoring-records/
│   │   │       │   │       ├─ beats.jsonl
│   │   │       │   │       ├─ coverage-template.json
│   │   │       │   │       ├─ creator-decision.example.jsonl
│   │   │       │   │       ├─ delivery-container.jsonl
│   │   │       │   │       ├─ episode-card-standalone.json
│   │   │       │   │       ├─ episode-card.json
│   │   │       │   │       ├─ image-prompt-spec.jsonl
│   │   │       │   │       ├─ keyframe-template.jsonl
│   │   │       │   │       ├─ location-view.example.jsonl
│   │   │       │   │       ├─ motion-spec.jsonl
│   │   │       │   │       ├─ prop-state.example.jsonl
│   │   │       │   │       └─ shot-template.jsonl
│   │   │       │   ├─ legacy/
│   │   │       │   │   ├─ short-drama-assets/
│   │   │       │   │   │   ├─ examples/
│   │   │       │   │   │   │   └─ minimal/
│   │   │       │   │   │   │       ├─ characters.jsonl
│   │   │       │   │   │   │       └─ looks.jsonl
│   │   │       │   │   │   └─ scripts/
│   │   │       │   │   │       └─ asset_check.py
│   │   │       │   │   ├─ short-drama-image-prompts/
│   │   │       │   │   │   ├─ examples/
│   │   │       │   │   │   │   └─ minimal-image-prompt-specs.jsonl
│   │   │       │   │   │   └─ scripts/
│   │   │       │   │   │       └─ image_prompt_check.py
│   │   │       │   │   ├─ short-drama-review/
│   │   │       │   │   │   ├─ examples/
│   │   │       │   │   │   │   ├─ minimal-findings.jsonl
│   │   │       │   │   │   │   └─ minimal-verdict.json
│   │   │       │   │   │   └─ scripts/
│   │   │       │   │   │       └─ review_check.py
│   │   │       │   │   ├─ short-drama-storyboard/
│   │   │       │   │   │   └─ scripts/
│   │   │       │   │   │       └─ storyboard_check.py
│   │   │       │   │   ├─ short-drama-video-prompts/
│   │   │       │   │   │   ├─ examples/
│   │   │       │   │   │   │   └─ minimal-music-specs.jsonl
│   │   │       │   │   │   └─ scripts/
│   │   │       │   │   │       ├─ container_check.py
│   │   │       │   │   │       ├─ motion_timing_check.py
│   │   │       │   │   │       └─ music_spec_check.py
│   │   │       │   │   └─ short-drama-write/
│   │   │       │   │       └─ scripts/
│   │   │       │   │           └─ voice_sheet_check.py
│   │   │       │   ├─ __init__.py
│   │   │       │   ├─ private_release_gate.py
│   │   │       │   ├─ test_breakdown_tool.py
│   │   │       │   ├─ test_confirmed_production.py
│   │   │       │   ├─ test_content_quality_gate.py
│   │   │       │   ├─ test_creator_first_golden.py
│   │   │       │   ├─ test_creator_markdown_partial_and_groups.py
│   │   │       │   ├─ test_creator_storyboard_gates.py
│   │   │       │   ├─ test_cross_parser_parity.py
│   │   │       │   ├─ test_dashboard_browser.py
│   │   │       │   ├─ test_dashboard_server.py
│   │   │       │   ├─ test_edit_cut_continuity.py
│   │   │       │   ├─ test_edit_measurements.py
│   │   │       │   ├─ test_edit_screen_text.py
│   │   │       │   ├─ test_episode_intake.py
│   │   │       │   ├─ test_fight_marker_gates.py
│   │   │       │   ├─ test_golden_project.py
│   │   │       │   ├─ test_guards_bite.py
│   │   │       │   ├─ test_installation_resolution.py
│   │   │       │   ├─ test_motion_timing_check.py
│   │   │       │   ├─ test_novel_index.py
│   │   │       │   ├─ test_output_language.py
│   │   │       │   ├─ test_private_release_gate.py
│   │   │       │   ├─ test_provider_adapters.py
│   │   │       │   ├─ test_reference_integrity.py
│   │   │       │   ├─ test_screenplay_index.py
│   │   │       │   ├─ test_shipping_boundaries.py
│   │   │       │   ├─ test_simple_lifecycle.py
│   │   │       │   ├─ test_standalone_skill_tooling.py
│   │   │       │   ├─ test_structural_validators.py
│   │   │       │   ├─ test_suite_anatomy.py
│   │   │       │   ├─ test_upstream_traceability.py
│   │   │       │   ├─ test_voice_direction.py
│   │   │       │   ├─ test_voice_reference_binding.py
│   │   │       │   └─ test_workflow_evaluation.py
│   │   │       ├─ tools/
│   │   │       │   └─ compact_refs.py
│   │   │       ├─ .gitattributes
│   │   │       ├─ .gitignore
│   │   │       ├─ AGENTS.md
│   │   │       ├─ CHANGELOG.md
│   │   │       ├─ CLAUDE.md
│   │   │       ├─ CONTRIBUTING.md
│   │   │       ├─ DESIGN.md
│   │   │       ├─ LICENSE
│   │   │       ├─ MERGE_MANIFEST.md
│   │   │       ├─ README.md
│   │   │       ├─ README_EN.md
│   │   │       ├─ THIRD_PARTY_NOTICES.md
│   │   │       └─ VERSION
│   │   ├─ film-storyboard-generator/
│   │   │   ├─ references/
│   │   │   │   ├─ module-action.md
│   │   │   │   ├─ module-ai-director.md
│   │   │   │   ├─ module-horror.md
│   │   │   │   └─ output-format.md
│   │   │   ├─ scripts/
│   │   │   │   └─ validate_storyboard.py
│   │   │   ├─ SKILL.md
│   │   │   └─ _skillhub_meta.json
│   │   ├─ professional-storyboard/
│   │   │   ├─ references/
│   │   │   │   ├─ books-map.md
│   │   │   │   ├─ parasite-case.md
│   │   │   │   ├─ shot-library.md
│   │   │   │   ├─ templates.md
│   │   │   │   └─ worked-example.md
│   │   │   ├─ SKILL.md
│   │   │   ├─ _skillhub_meta.json
│   │   │   └─ skill.yaml
│   │   ├─ tudou-shotlist-builder/
│   │   │   ├─ evals/
│   │   │   │   └─ evals.json
│   │   │   ├─ reference/
│   │   │   │   ├─ CAMERA_EMOTION.md
│   │   │   │   ├─ HELL_GRIND_ADAPTATION.md
│   │   │   │   ├─ MICRO_BEATS.md
│   │   │   │   ├─ MINIMAX_H3_ACTOR_DIALOGUE_CRAFT.md
│   │   │   │   ├─ MINIMAX_H3_AUDIO_REFERENCE_BINDING.md
│   │   │   │   ├─ MINIMAX_H3_BASE_EN.md
│   │   │   │   ├─ MINIMAX_H3_CINEMATIC_RHYTHM.md
│   │   │   │   ├─ MINIMAX_H3_CROSS_CLIP_EDIT_CONTINUITY.md
│   │   │   │   ├─ MINIMAX_H3_DIRECTORIAL_NATURAL_LANGUAGE.md
│   │   │   │   ├─ MINIMAX_H3_DUAL_PROMPT_CONTRACT.md
│   │   │   │   ├─ MINIMAX_H3_EMOTION_PERFORMANCE.md
│   │   │   │   ├─ MINIMAX_H3_FULL_REFERENCE_EN.md
│   │   │   │   ├─ MINIMAX_H3_LONG_SCRIPT_UNITS.md
│   │   │   │   ├─ MINIMAX_H3_MICRO_EXPRESSION.md
│   │   │   │   ├─ MINIMAX_H3_PLATFORM_LIMITS.md
│   │   │   │   ├─ MINIMAX_H3_ROUTING.md
│   │   │   │   ├─ MINIMAX_H3_SCENE_GROUNDING_AND_RUNTIME.md
│   │   │   │   ├─ MINIMAX_H3_SOURCE_COVERAGE.md
│   │   │   │   ├─ MINIMAX_H3_TIMING_ENGINEERING.md
│   │   │   │   ├─ PLAN_TYPES.md
│   │   │   │   ├─ PROMPT_DENSITY.md
│   │   │   │   ├─ PROMPT_PATTERNS.md
│   │   │   │   ├─ SPATIAL_BLOCKING.md
│   │   │   │   ├─ STORYBOARD_NINE_GRID.md
│   │   │   │   └─ STYLE_BLOCK.md
│   │   │   ├─ scripts/
│   │   │   │   ├─ h3_boundary_contact_sheet.py
│   │   │   │   ├─ h3_prompt_lint.py
│   │   │   │   ├─ h3_regression_tests.py
│   │   │   │   ├─ h3_unit_lint.py
│   │   │   │   ├─ h3_upload_order_lint.py
│   │   │   │   ├─ h3_upload_order_tests.py
│   │   │   │   ├─ storyboard_html_preview_lint.py
│   │   │   │   ├─ storyboard_html_preview_tests.py
│   │   │   │   ├─ storyboard_manifest_lint.py
│   │   │   │   ├─ storyboard_manifest_tests.py
│   │   │   │   └─ storyboard_preview_smoke.py
│   │   │   ├─ templates/
│   │   │   │   ├─ H3_PRODUCTION_LAYOUT.md
│   │   │   │   ├─ HTML_TEMPLATE.md
│   │   │   │   └─ STORYBOARD_PREVIEW.md
│   │   │   └─ SKILL.md
│   │   ├─ universal-film-storyboarding/
│   │   │   ├─ SKILL.md
│   │   │   ├─ _skill_meta_file.json
│   │   │   └─ _skillhub_meta.json
│   │   ├─ 导演运镜与机位构图/
│   │   │   ├─ _备份/
│   │   │   │   ├─ 文件备份/
│   │   │   │   │   └─ SKILL.md.bak-20261125-2208-shottype
│   │   │   │   └─ README.md
│   │   │   ├─ references/
│   │   │   │   ├─ 01-情绪与镜头的对应.md
│   │   │   │   ├─ 02-剧情功能与镜头方案.md
│   │   │   │   ├─ 03-景别机位与朝向.md
│   │   │   │   ├─ 04-运镜.md
│   │   │   │   ├─ 05-构图与画幅.md
│   │   │   │   ├─ 06-连续性与分镜.md
│   │   │   │   ├─ 07-提示词写法.md
│   │   │   │   ├─ 08-术语对照与索引.md
│   │   │   │   ├─ 09-附录-从成片反推机位.md
│   │   │   │   └─ 10-一分钟机位口播模板.md
│   │   │   ├─ 相关skills/
│   │   │   │   ├─ ai-drama-director/
│   │   │   │   │   ├─ SKILL.md
│   │   │   │   │   └─ _skillhub_meta.json
│   │   │   │   ├─ director-storyboard/
│   │   │   │   │   ├─ references/
│   │   │   │   │   │   ├─ ai_cinematography.md
│   │   │   │   │   │   ├─ cinematography.md
│   │   │   │   │   │   ├─ color_emotion.md
│   │   │   │   │   │   ├─ composition.md
│   │   │   │   │   │   ├─ emotion_shot_mapping.md
│   │   │   │   │   │   └─ lighting.md
│   │   │   │   │   ├─ LICENSE
│   │   │   │   │   ├─ README.md
│   │   │   │   │   ├─ SKILL.md
│   │   │   │   │   ├─ _skillhub_meta.json
│   │   │   │   │   └─ skill-card.md
│   │   │   │   ├─ film-storyboard-generator/
│   │   │   │   │   ├─ references/
│   │   │   │   │   │   ├─ module-action.md
│   │   │   │   │   │   ├─ module-ai-director.md
│   │   │   │   │   │   ├─ module-horror.md
│   │   │   │   │   │   └─ output-format.md
│   │   │   │   │   ├─ scripts/
│   │   │   │   │   │   └─ validate_storyboard.py
│   │   │   │   │   ├─ SKILL.md
│   │   │   │   │   └─ _skillhub_meta.json
│   │   │   │   ├─ professional-storyboard/
│   │   │   │   │   ├─ references/
│   │   │   │   │   │   ├─ books-map.md
│   │   │   │   │   │   ├─ parasite-case.md
│   │   │   │   │   │   ├─ shot-library.md
│   │   │   │   │   │   ├─ templates.md
│   │   │   │   │   │   └─ worked-example.md
│   │   │   │   │   ├─ SKILL.md
│   │   │   │   │   ├─ _skillhub_meta.json
│   │   │   │   │   └─ skill.yaml
│   │   │   │   ├─ universal-film-storyboarding/
│   │   │   │   │   ├─ SKILL.md
│   │   │   │   │   ├─ _skill_meta_file.json
│   │   │   │   │   └─ _skillhub_meta.json
│   │   │   │   └─ Skills清单.md
│   │   │   ├─ SKILL.md
│   │   │   └─ 安装说明.txt
│   │   ├─ 导演运镜 · 机位 · 构图SKILL 系.pdf
│   │   ├─ director-staging/（网络下载 2026-12-05，多角色调度方法论，源见 网络下载来源说明.md）
│   │   │   ├─ SKILL.md
│   │   │   └─ assets/
│   │   ├─ drama-director-staging/（网络下载，短剧 H3 口径 blocking）
│   │   │   ├─ SKILL.md
│   │   │   ├─ references/
│   │   │   └─ scripts/
│   │   ├─ super-director/（网络下载整仓，13 技能含调度图圣经与杜琪峰站位美学）
│   │   │   ├─ README.md
│   │   │   ├─ LICENSE.md
│   │   │   ├─ dist/
│   │   │   ├─ skills/
│   │   │   └─ tools/
│   │   ├─ seedance-2.5-scene-director/（网络下载，连续摄影机调度提示词）
│   │   │   ├─ SKILL.md
│   │   │   └─ references/
│   │   ├─ seedance-director/（网络下载，分镜提示词 + 180 度轴线守恒）
│   │   │   ├─ SKILL.md
│   │   │   └─ references/
│   │   ├─ seedance-vfx/（网络下载，2026-12-07 补：AI 视频特效七字段契约/一镜一主特效/四级层级）
│   │   │   ├─ SKILL.md（v6.7 canonical 4668457e）
│   │   │   ├─ 历史版_v3.7_SKILL.md（镜像 lailoo 仓库）
│   │   │   └─ directors-read.md（上游引用依赖）
│   │   ├─ oh-story-claudecode/（网络下载，2026-12-08 补：网文流派路由/平台节奏/新增物三级/三层去 AI 味，MIT）
│   │   │   └─ 14 个 skill + LICENSE（301 文件，只读参考，不安装）
│   │   ├─ wangwenwrite-skill/（网络下载，2026-12-08 补：黄金三章改编判据/反 AI 三问，Apache-2.0）
│   │   │   └─ SKILL.md + LICENSE
│   │   ├─ fanqie-short-story/（网络下载，2026-12-08 补：短篇标题评分/字数口径/8 赛道，GPL-3.0）
│   │   │   └─ SKILL.md + references/ + assets/ + scripts/ + LICENSE
│   │   ├─ martial-arts-director/（网络下载，2026-12-08 补：武指七原则/每招配镜头，Apache-2.0）
│   │   │   └─ SKILL.md + README + LICENSE + references/（媒体 assets 未拷，7 文件）
│   │   ├─ jinyong-style/（网络下载，2026-12-08 补：中期金庸体指纹，MIT；只登记不吸收文风仿写）
│   │   │   └─ SKILL.md + README + examples/ + LICENSE
│   │   ├─ combat-choreography/（网络下载，2026-12-08 补：生物力学/连招链/锁武器，MIT）
│   │   │   └─ combat-choreography.md + LICENSE
│   │   ├─ xuanhuan-combat-director/（网络下载，2026-12-08 补：三轮攻守/收尾三协议；仓库无 LICENSE 声明）
│   │   │   └─ SKILL.md + README + references/（8 份）+ scripts/
│   │   ├─ fight-prompt-director/（网络下载，2026-12-08 补：通用动作设计表/七类骨架，MIT）
│   │   │   └─ SKILL.md + README + LICENSE + references/（3 份）
│   │   ├─ cultivation-designer/（网络下载，2026-12-08 补：力量体系六维表，MIT）
│   │   │   └─ SKILL.md + LICENSE
│   │   ├─ screenwriting-skills/（网络下载，2026-12-09 补：27 skill 编剧理论集，MIT；引文版权不在 MIT 范围）
│   │   │   └─ skills/（27 目录，SKILL.md + reference*.md）+ LICENSE + NOTICE + README_ZH.md
│   │   ├─ cut-on-the-one/（网络下载，2026-12-09 补：音乐卡点剪辑网格，MIT）
│   │   │   └─ SKILL.md + SKILL.zh-CN.md + README + LICENSE + scripts/grid.py + examples/（3）
│   │   ├─ sfx-skill/（网络下载，2026-12-09 补：音效分层设计方法论，MIT；未拷运行时/音效库）
│   │   │   └─ skills/sound-effects/（SKILL.md + references/7 + examples/2）+ LICENSE + README.zh-CN.md
│   │   ├─ 深读裁决清单_20261209.md（本包自有第⑤步裁决留痕，非外部原件）
│   │   └─ 网络下载来源说明.md
│   ├─ 引用/
│   │   ├─ 交付工具/
│   │   │   ├─ delivery_qc.py
│   │   │   ├─ mix_background.py
│   │   │   └─ prepare_two_versions.py
│   │   ├─ 实跑脚本/
│   │   │   ├─ fl2v/
│   │   │   │   ├─ 后期与质检/
│   │   │   │   │   ├─ README.md
│   │   │   │   │   ├─ audio_tighten.py
│   │   │   │   │   ├─ burn_subtitles.py
│   │   │   │   │   ├─ concat_xfade.py
│   │   │   │   │   ├─ contact_sheet.py
│   │   │   │   │   ├─ qc_gate.py
│   │   │   │   │   └─ transition_ab.py
│   │   │   │   ├─ 连续出图器/
│   │   │   │   │   ├─ 工作流输出/
│   │   │   │   │   │   ├─ main-S001-A.json
│   │   │   │   │   │   ├─ main-S002-A.json
│   │   │   │   │   │   ├─ main-S003-A.json
│   │   │   │   │   │   ├─ main-S004-A.json
│   │   │   │   │   │   ├─ main-S005-A.json
│   │   │   │   │   │   ├─ main-S006-A.json
│   │   │   │   │   │   ├─ main-S007-A.json
│   │   │   │   │   │   ├─ main-S008-A.json
│   │   │   │   │   │   ├─ main-S009-A.json
│   │   │   │   │   │   ├─ main-S010-A.json
│   │   │   │   │   │   ├─ main-S011-A.json
│   │   │   │   │   │   ├─ main-S012-A.json
│   │   │   │   │   │   ├─ main-S013-A.json
│   │   │   │   │   │   ├─ main-S014-A.json
│   │   │   │   │   │   ├─ main-S015-A.json
│   │   │   │   │   │   ├─ routeB-S001-B.json
│   │   │   │   │   │   ├─ routeB-S002-B.json
│   │   │   │   │   │   ├─ routeB-S003-B.json
│   │   │   │   │   │   └─ routeB-S005-B.json
│   │   │   │   │   ├─ 分镜师强化草案_办公室.md
│   │   │   │   │   ├─ 分镜表_办公室.csv
│   │   │   │   │   ├─ 连续出图器.py
│   │   │   │   │   ├─ 锁脸阶段.py
│   │   │   │   │   └─ 项目配置_办公室.json
│   │   │   │   ├─ 配音流水线/
│   │   │   │   │   ├─ IndexTTS2-情感配音工作台.json
│   │   │   │   │   ├─ README.md
│   │   │   │   │   ├─ voice_map.json
│   │   │   │   │   ├─ voice_pipeline.py
│   │   │   │   │   └─ voice_sheet.example.csv
│   │   │   │   ├─ blocking.py
│   │   │   │   ├─ blocking_baseplate.py
│   │   │   │   ├─ blocking_from_storyboard.py
│   │   │   │   ├─ check_storyboard_frames.py
│   │   │   │   └─ focus_landing.py
│   │   │   └─ r2v/
│   │   │       ├─ 后期与质检/
│   │   │       │   ├─ _备份/
│   │   │       │   │   ├─ 文件备份/
│   │   │       │   │   │   └─ README.md.bak-20261125-2020-pathref
│   │   │       │   │   └─ README.md
│   │   │       │   ├─ README.md
│   │   │       │   ├─ audio_tighten.py
│   │   │       │   ├─ burn_subtitles.py
│   │   │       │   ├─ concat_xfade.py
│   │   │       │   ├─ contact_sheet.py
│   │   │       │   ├─ qc_gate.py
│   │   │       │   └─ transition_ab.py
│   │   │       ├─ csv_to_timeline.py
│   │   │       ├─ blocking.py
│   │   │       ├─ blocking_baseplate.py
│   │   │       ├─ blocking_from_storyboard.py
│   │   │       ├─ paths.py
│   │   │       ├─ pipeline_common.py
│   │   │       ├─ prepare_project.py
│   │   │       ├─ probe_refs.py
│   │   │       └─ render_submit.py
│   │   ├─ 方案文档/
│   │   │   ├─ fl2v/
│   │   │   │   ├─ AI漫剧全流程分析过程复盘与后续参考.md
│   │   │   │   ├─ H3-vibe-生产线操作手册.md
│   │   │   │   ├─ N5-ComfyUI实现卡.md
│   │   │   │   ├─ N5-逐镜漫画格操作卡.md
│   │   │   │   ├─ README.md
│   │   │   │   ├─ 全流程审核报告.md
│   │   │   │   └─ 未说出口EP001_制作全档案与踩坑经验手册.md
│   │   │   └─ r2v/
│   │   │       ├─ AI漫剧全流程分析过程复盘与后续参考.md
│   │   │       ├─ H3-vibe-生产线操作手册.md
│   │   │       ├─ N5-ComfyUI实现卡.md
│   │   │       ├─ N5-逐镜漫画格操作卡.md
│   │   │       └─ README.md
│   │   └─ README.md
│   └─ 门禁/
│       ├─ fl2v/
│       │   ├─ _备份/
│       │   │   ├─ 文件备份/
│       │   │   │   ├─ check_n2_film_fields.py.bak-20261201-merge-filmfields
│       │   │   │   └─ run_quality_chain.py.bak-20261201-filmfields
│       │   │   └─ README.md
│       │   ├─ README.md
│       │   ├─ camera_craft_tests.py
│       │   ├─ check_blocking.py
│       │   ├─ check_camera_craft.py
│       │   ├─ check_camera_landing.py
│       │   ├─ check_castset_slot.py
│       │   ├─ check_delivery_media.py
│       │   ├─ check_fl2v_timeline.py
│       │   ├─ check_n2_film_fields.py
│       │   ├─ check_n2_skills.py
│       │   ├─ check_prompt_content.py
│       │   ├─ check_review_report.py
│       │   ├─ check_segment_length.py
│       │   ├─ csv_to_timeline.py
│       │   ├─ h3_boundary_contact_sheet.py
│       │   ├─ h3_prompt_lint.py
│       │   ├─ h3_regression_tests.py
│       │   ├─ h3_unit_lint.py
│       │   ├─ h3_upload_order_lint.py
│       │   ├─ h3_upload_order_tests.py
│       │   ├─ md_to_h3_lint.py
│       │   ├─ run_quality_chain.py
│       │   ├─ storyboard_html_preview_lint.py
│       │   ├─ storyboard_html_preview_tests.py
│       │   ├─ storyboard_manifest_lint.py
│       │   ├─ storyboard_manifest_tests.py
│       │   ├─ storyboard_preview_smoke.py
│       │   ├─ test_blocking_gates.py
│       │   └─ test_fl2v_gates.py
│       ├─ r2v/
│       │   ├─ _备份/
│       │   │   ├─ 文件备份/
│       │   │   │   ├─ README.md.bak-20261125-1304-perfectvideo
│       │   │   │   ├─ README.md.bak-20261125-2020-pathref
│       │   │   │   ├─ README.md.bak-20261129-r2vsemantic
│       │   │   │   ├─ check_prompt_content.py.bak-20261129-r2vsemantic
│       │   │   │   ├─ check_segment_length.py.bak-20261129-purgefl2v
│       │   │   │   ├─ check_segment_length.py.bak-20261129-r2vallrules
│       │   │   │   └─ run_quality_chain.py.bak-20261129-r2vallrules
│       │   │   └─ README.md
│       │   ├─ README.md
│       │   ├─ check_blocking.py
│       │   ├─ check_camera_craft.py
│       │   ├─ check_camera_landing.py
│       │   ├─ check_castset_slot.py
│       │   ├─ check_delivery_media.py
│       │   ├─ check_n2_film_fields.py
│       │   ├─ check_n2_skills.py
│       │   ├─ check_prompt_content.py
│       │   ├─ check_review_report.py
│       │   ├─ check_segment_length.py
│       │   ├─ check_shot_size_ladder.py
│       │   ├─ csv_to_timeline.py
│       │   ├─ h3_boundary_contact_sheet.py
│       │   ├─ h3_prompt_lint.py
│       │   ├─ h3_regression_tests.py
│       │   ├─ h3_unit_lint.py
│       │   ├─ h3_upload_order_lint.py
│       │   ├─ h3_upload_order_tests.py
│       │   ├─ md_to_h3_lint.py
│       │   ├─ run_quality_chain.py
│       │   ├─ shot_size_ladder_tests.py
│       │   ├─ storyboard_html_preview_lint.py
│       │   ├─ storyboard_html_preview_tests.py
│       │   ├─ storyboard_manifest_lint.py
│       │   ├─ storyboard_manifest_tests.py
│       │   ├─ storyboard_preview_smoke.py
│       │   └─ test_blocking_gates.py
│       └─ README.md
└─ 节点契约/
    ├─ 00-契约规范.md
    ├─ 04-叙事节奏.md
    ├─ 05-表演动作.md
    ├─ 06-提示词.md
    ├─ 07-声音设计.md
    └─ 首帧内容审查清单.md
```

> `__pycache__` 为运行时缓存，未列入；`_备份/` 为原版快照内附历史备份，保持原样。
