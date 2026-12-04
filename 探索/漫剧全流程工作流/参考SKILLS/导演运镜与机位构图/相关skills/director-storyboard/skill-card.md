## Description: <br>

导演分镜表生成器。把一段剧本或一句场景描述，变成一张能直接开机拍摄的 14 列导演分镜表（镜号／时码／焦段／画面内容／人物构图／环境变化／运镜／对白／光影色调／情绪／转场／镜头功能／VFX／C-to-C）。内置好莱坞剪辑连续性自检（C-to-C 七项 + S-to-S 六项），不通过直接打回重做；内置 6 份专业参考库，覆盖摄影机语言、布光、构图、色彩情绪、情绪镜头映射与 AI 视频适配。 <br>

This skill is ready for commercial/non-commercial use. <br>

## Publisher: <br>

[在此填写你的 WorkBuddy 开放平台开发者名称] <br>

### License/Terms of Use: <br>

Commercial（商业许可）—— 购买者可自用与商业项目使用，不得转售、再分发或作为独立产品重新发布。详见包内 `LICENSE`。 <br>

## Use Case: <br>

面向短剧、短片、广告、MV、AI 视频的创作者与导演。用户提供剧本片段、场景描述或情绪要求，技能输出一张字段完整、可直接指导拍摄或喂给 AI 视频工具的分镜表，并附导演说明摘要（色彩弧线、情绪推进、关键决策、打回记录）。 <br>

典型请求：<br>
- 「帮我把这场戏设计成分镜」<br>
- 「这段剧本怎么拍？给我分镜表」<br>
- 「废墟逃亡这场，运镜和布光怎么安排」<br>
- 「分镜设计好了，帮我检查剪辑连续性会不会跳」<br>

## Known Risks and Mitigations: <br>

**Risk 1**：分镜质量取决于输入信息的完整度；信息不足时技能会主动追问，但使用者给出的场景描述过于笼统时，输出精度会下降。 <br>
**Mitigation**：按技能提示补齐核心情绪、叙事功能、场景环境、人物关系四项信息。 <br>

**Risk 2**：技能内含的电影理论参考（景别、布光、构图、色彩心理学等）整理自公开出版物与公开影像分析资料，属于方法论述与术语整理，不含原书正文。使用者若将理论内容单独摘出再出版，需自行核实授权。 <br>
**Mitigation**：本技能的授权范围是「使用方法」，不包含其中引用文献的再出版权。 <br>

**Risk 3**：输出的分镜表可能涉及真实人物、品牌或既有影视作品的构图风格。 <br>
**Mitigation**：使用者需自行确认所拍摄内容的人物授权、场地授权与品牌使用合规性。 <br>

## Reference(s): <br>

技能内置 6 份参考文档（`references/`）：<br>
- `cinematography.md` —— 景别／角度／运镜／转场完整知识库<br>
- `lighting.md` —— 布光方案／色温／情绪光／AI 布光术语速查<br>
- `composition.md` —— 构图法则／角色站位／空间关系<br>
- `color_emotion.md` —— 色彩心理学／电影调色方案／题材色彩弧光模板<br>
- `emotion_shot_mapping.md` —— 情绪→镜头完整映射／速查表／实战模板<br>
- `ai_cinematography.md` —— AI 视频生成特有的导演知识<br>

## Skill Output: <br>

**Output Type(s):** [text, markdown, table] <br>
**Output Format:** [Markdown 14 列表格 + 导演说明摘要] <br>
**Output Parameters:** [1D] <br>
**Other Properties Related to Output:** [不含可执行代码；不生成图片；不生成视频提示词] <br>

## Skill Version(s): <br>

1.0.0 <br>

## Ethical Considerations: <br>

本技能只提供导演与摄影的决策建议，不代替实际拍摄判断。使用者应在实际开机前自行评估场地、人员、器材与安全条件，并遵守所在地区关于拍摄许可、人物肖像权与内容审查的相关规定。
