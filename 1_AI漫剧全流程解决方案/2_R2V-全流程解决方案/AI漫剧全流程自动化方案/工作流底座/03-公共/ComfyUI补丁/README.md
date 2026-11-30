# ComfyUI 第三方仓库本地改动备份（补丁）

> **为什么在这里**：本目录只存 **补丁文件（.patch）**，不存被改文件本体。
> ComfyUI 是**第三方上游仓库**（`remote = https://github.com/Comfy-Org/ComfyUI`），
> 属「原版文件 / 第三方仓库」，按项目规则**不擅自改动、不向上游推送**。
> 但整合包工作区里有 2 处**承重改动**，重装整合包会丢失 → 存补丁留档，可随时复现。

## 目录

| 补丁 | 目标文件 | 性质 | 承重性 |
|---|---|---|---|
| `minimax.py-MiniMaxH3特殊token.patch` | `comfy/text_encoders/minimax.py` | 整合包自带功能补丁（2026-10-25） | ★ **承重** —— r2v 官方 Ref2VA `<d>` 方言依赖它 |
| `memory_management.py-AIMDO调试日志.patch` | `comfy/memory_management.py` | 2026-11-28 AIMDO 排障加的调试日志 | ❌ 非承重 —— 纯 `_lg.error` 日志，删掉不影响功能 |

---

## 一、`minimax.py` —— MiniMax H3 特殊 token 补丁（**承重，勿删**）

### 改了什么

给 MiniMax H3 的 Qwen3-VL tokenizer 补 7 个 special token：

```python
MINIMAX_EXTRA_TOKENS = {"<d>": 151669, "</d>": 151670, "<|cutoff|>": 151671,
                         "<|lyrics_start|>": 151672, "<|lyrics_end|>": 151673,
                         "<|caption_start|>": 151674, "<|caption_end|>": 151675}
```

并新增 `MiniMaxQwenSDTokenizer`（继承 `Qwen3VLSDTokenizer`）：

```python
class MiniMaxQwenSDTokenizer(Qwen3VLSDTokenizer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.tokenizer.add_special_tokens({"additional_special_tokens": list(MINIMAX_EXTRA_TOKENS)})
        self.inv_vocab = {v: k for k, v in self.tokenizer.get_vocab().items()}
```

### 为什么承重（**已实测验证 2026-11-30**）

- 官方 Ref2VA 六段式的对白写作 `<d>[Language] ...</d>`；`</d>` 与 `<d>` 必须被
  tokenizer 识别为**整体 special token**，否则会被切成碎片 token，模型读不出对白边界。
- 实测（历史机为 `D:/ComfyUI-aki-v3.2/python/python.exe`，跨机用 `$COMFYUI_ROOT/../python/python.exe` 或本机 Python）：
  - 补丁前：`<d>` → `None`（不在 vocab）
  - 补丁后：`<d>` → **151669**、`</d>` → **151670**，与补丁里硬编码的 id **完全吻合**
    （说明整合包作者是照 tokenizer 的实际分配写的，不是瞎猜）
  - 分词验证：`他说 <d>[Chinese] 让了。</d> 结束`
    → `[..., 151669, ..., 151670, ...]`，`<d>`/`</d>` 各自成**单个 token**，未被切碎
  - **边界安全**：tokenizer vocab 151669 → 补丁后 151676；模型嵌入表 `model.embed_tokens.weight`
    形状 **[151936, 5120]**（151936 行）→ 最大 id 151670 < 151936，**不越界**，
    不会触发 embedding 越界崩溃。

> ⚠️ **重装整合包 / 换 ComfyUI 版本后必须先验这个补丁还在**。
> 丢失后果：`<d>` 被切成碎片 → 对白边界丢失 → 表现是「画面对了、台词没了」。

### 复现方法

```bash
cd "$COMFYUI_ROOT"
git apply "<资料库根>/2_工作流/02-漫剧/02-H3漫剧流程/03-公共/ComfyUI补丁/minimax.py-MiniMaxH3特殊token.patch"
# 历史机写法（勿照抄）：cd /d/ComfyUI-aki-v3.2/ComfyUI
```

### 已知的上游差异

上游 `origin/master` 的 `comfy/text_encoders/minimax.py` **不含**本补丁
（`git show origin/master:.../minimax.py | grep -c MINIMAX_EXTRA_TOKENS` → 0）。
本机 `master` 落后上游 17 个提交，**不要盲目 `git pull`**：
上游后续有 `Support int8_convrot VAE`、`Fix MiniMax H3 latent noise mask sampling` 等提交，
但 pull 会与整合包的本地改动冲突，需先 stash 本地改动再决定。

---

## 二、`memory_management.py` —— AIMDO 调试日志（**非承重，可删**）

### 改了什么

在两处 host buffer 读取路径加 try/except + `_lg.error` 调试日志（标记 `[AIMDO-DBG]` / `[AIMDO-DBG2]`），
用于排查 2026-11-28 的 `aimdo VRAM Allocation failed` 问题。

### 为什么非承重

纯日志，不改控制流。**排障已结束**（结论：fl2v 8step turbo LoRA 配 ref2va 会触发 aimdo 分配失败，
本机 fl2v 走「无 LoRA + 12 步」路线），调试日志没有保留价值。

### 清理方法（可选）

```bash
cd /d/ComfyUI-aki-v3.2/ComfyUI
git checkout -- comfy/memory_management.py
```

或反向：想恢复调试日志则 `git apply` 本目录的 patch。

> 补丁文件保留在库里的价值：**复现排障现场**（若再次遇到 aimdo 分配失败，可快速回灌日志重查）。

---

## 三、其它未入库的本地文件（非改动，无需处理）

| 路径 | 说明 |
|---|---|
| `ComfyUI/config/gender_words_config.yaml` | 整合包自带配置（2026-10-10） |
| `ComfyUI/custom_nodes-v1.rar` | 整合包自带安装包 |
| `ComfyUI/user/`（含 `default/workflows/`） | ComfyUI 工作区，**被 `.gitignore` 排除**（第 20 行 `/user/`） |

> `user/default/workflows/` 下的 GUI 副本**不随 ComfyUI 仓库提交**——
> 权威库是 `<资料库根>/2_工作流/`（历史机为 `D:/AIShortDrama/2_工作流/`，勿照抄），GUI 副本靠「权威库 → 工作流底座 → GUI」三处同步维护
> （见项目记忆「权威方向与同步纪律」）。

---

**维护规则**：本目录**只增不改**——ComfyUI 升级/重装后若补丁失效，重新 `git diff` 导出覆盖同名文件即可。
