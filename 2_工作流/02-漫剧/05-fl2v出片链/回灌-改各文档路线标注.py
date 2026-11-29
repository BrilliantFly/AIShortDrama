# -*- coding: utf-8 -*-
"""把 fl2v 方案目录下各文档的路线标注从 r2v 改为 fl2v。"""
import io

D = r"D:\AIShortDrama\1_AI漫剧全流程解决方案-fl2v\AI漫剧全流程自动化方案"
n = 0

def patch(fname, pairs):
    global n
    p = D + "\\" + fname
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        if old in s:
            s = s.replace(old, new, 1)
            n += 1
        else:
            print("!! 未找到 [%s]: %s" % (fname, old[:60]))
    io.open(p, "w", encoding="utf-8").write(s)

patch("N5-ComfyUI实现卡.md", [
    ("> **路线**：`novelist → drama → 【N4 三张板 + N5 每镜帧，同一个 ComfyUI 工作流】 → L3 适配 → shotlist.csv → csv_to_timeline.py → H3 导演台 (r2v)`。",
     "> **路线**：`novelist → drama → 【N4 三张板 + N5 每镜帧，同一个 ComfyUI 工作流】 → L3 适配 → shotlist.csv → csv_to_timeline.py → H3 导演台 (fl2v · 首帧像素锁)`。"),
    ("| `minimax_h3_r2v` | 后半段 H3 参考生视频 | 最多 9 图 / 3 视频 / 3 音频参考，锁人物长相／风格／音色 |",
     "| `minimax_h3_r2v` | 后半段 H3 参考生视频（**r2v 路线专用，本 fl2v 方案不用**） | 最多 9 图 / 3 视频 / 3 音频参考，锁人物长相／风格／音色 |\n| `minimax_h3_fl2v` | **本路线**：H3 首帧像素锁生视频 | 每镜一张首帧作 latent 硬锚，身份从静帧继承，跨镜零漂移 |"),
    ("| `csv_to_timeline.py`、H3 r2v、25step、段尾 `Audio: reference` | 新增：出图侧许可证（1.1）、**全链路 H3 Community License 合规**（1.2）、显存与模型文件、插件依赖 |",
     "| `csv_to_timeline.py`、H3 fl2v、12step、台词句 `Spoken dialogue... in Mandarin Chinese` | 新增：出图侧许可证（1.1）、**全链路 H3 Community License 合规**（1.2）、显存与模型文件、插件依赖 |"),
    ("| `comfy-h3-container`（外部开源工程） | 1.3；ComfyUI + MiniMax H3 r2v + Qwen-Image-Edit-2511 + SDXL 设定表的一体化 Docker 底座，可复用模板与许可证清单，但模型分工需按 1.1 重排 |",
     "| `comfy-h3-container`（外部开源工程） | 1.3；ComfyUI + MiniMax H3 + Qwen-Image-Edit-2511 + SDXL 设定表的一体化 Docker 底座，可复用模板与许可证清单，但模型分工需按 1.1 重排 |"),
])

patch("N5-逐镜漫画格操作卡.md", [
    ("> **路线**：`novelist → drama → N4 三张板 → 【N5 本卡】 → L3 适配 → shotlist.csv → csv_to_timeline.py → H3 导演台 (r2v)`。",
     "> **路线**：`novelist → drama → N4 三张板 → 【N5 本卡】 → L3 适配 → shotlist.csv → csv_to_timeline.py → H3 导演台 (fl2v · 首帧像素锁)`。"),
])

patch("漫画前置-H3混合路线-实现方案.md", [
    ("> **路线**：`novelist + drama → [现成程序出漫画] → 适配层 → shotlist.csv → csv_to_timeline.py → H3 导演台 (r2v)`。",
     "> **路线**：`novelist + drama → [现成程序出漫画] → 适配层 → shotlist.csv → csv_to_timeline.py → H3 导演台 (fl2v · 首帧像素锁)`。"),
    ("L4  csv_to_timeline.py ──> timeline_data ──> 通用02 母版 ──> H3 Ref2VA ──> mp4",
     "L4  csv_to_timeline.py ──> timeline_data ──> fl2v 底座 ──> H3 fl2v（首帧像素锁）──> mp4"),
    ("代表：`infinite-creation`（Qwen-Image 2.1 → MiniMax H3 Ref2VA）、`AIComicBuilder`（角色四视图 → 智能分镜 → 首尾帧 → 视频插帧）。",
     "代表：`infinite-creation`（Qwen-Image 2.1 → MiniMax H3）、`AIComicBuilder`（角色四视图 → 智能分镜 → 首尾帧 → 视频插帧）。"),
    ("- **操作**：只跑到「人物圣经／风格指南 + canonical 参考图 + 逐镜帧生成」，**在图生视频（Ref2VA / 插帧）之前停住**，导出中间图片目录。",
     "- **操作**：只跑到「人物圣经／风格指南 + canonical 参考图 + 逐镜帧生成」，**在图生视频（fl2v / 插帧）之前停住**，导出中间图片目录。"),
    ("| ③ 角色表演（对白口型／表情／连续动作） | **不能**（`:72-75`、`:208`） | **正是 H3 r2v 那一层** |",
     "| ③ 角色表演（对白口型／表情／连续动作） | **不能**（`:72-75`、`:208`） | **正是 H3 fl2v 那一层** |"),
])

patch("全流程审核报告.md", [
    ("> **审核对象**：`novelist + drama +（前半段漫画，本地 ComfyUI）→ 适配 → shotlist.csv → csv_to_timeline.py → H3 导演台 (r2v)` 全链路，及其 4 份文档、1 份 CSV 模板、3 个 Python 脚本、4 份工作流副本",
     "> **审核对象**：`novelist + drama +（前半段漫画，本地 ComfyUI）→ 适配 → shotlist.csv → csv_to_timeline.py → H3 导演台 (fl2v · 首帧像素锁)` 全链路，及其 4 份文档、1 份 CSV 模板、3 个 Python 脚本、4 份工作流副本\n>\n> **注（2026-11-29）**：本报告成稿于 2026-11-19 的 r2v 设计态，**其中\"r2v 定线\"结论已被 EP001 实跑与源码核验证伪**——r2v 逐帧重画守不住脸，fl2v 首帧像素锁才是身份正解。保留本报告作为设计态审计留痕；现行定线见 `H3-vibe-生产线操作手册.md` 0.2 节。"),
    ("- **r2v 定线**：FL2VA 只有 `lock`、`<Audio N>` 只存在于 Ref2VA 六段式、drama 模式表「起始帧 + 人物/地点/道具图 → full-reference」——多重证据互证。",
     "- **r2v 定线（设计态推理，2026-11-29 已证伪）**：FL2VA 只有 `lock`、`<Audio N>` 只存在于 Ref2VA 六段式、drama 模式表「起始帧 + 人物/地点/道具图 → full-reference」——多重证据互证。**但这条推理只说明了 r2v 为什么成立，没证明 fl2v 不行**；实跑证明 fl2v 首帧像素锁才是身份正解。"),
])

print("完成：共替换", n, "处")
