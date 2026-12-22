# -*- coding: utf-8 -*-
"""ComfyUI API 公共客户端模块（固化自 晚风经过跑道/EP002 四处重复内嵌的驱动骨架）。

所有出片驱动（出图/换脸/渲染）共用：排队、轮询、就绪等待、显存释放、GUI 卡转 API。
不改任何原版卡，GUI→API 只读转换。

用法（被其他驱动 import）：
    from comfy_api import wait_ready, gui_to_api, queue_prompt, wait_history, free_models, find_output
"""
import json
import os
import pathlib
import time
import urllib.request
from functools import lru_cache

DEFAULT_HOST = "http://127.0.0.1:8188"


@lru_cache(maxsize=1)
def resolve_comfy_root():
    """ComfyUI 安装根：环境变量 COMFYUI_ROOT > 各盘符/常见位置探测 > 相对回退。

    路径纪律（SKILL.md 纪律 12）：源码不写盘符字面量，外部目录一律用变量锚点或探测。
    探测逻辑与本包 vendor/引用/实跑脚本/r2v/paths.py 同口径（环境变量优先、逐个现存目录命中即用）。
    """
    env = os.environ.get("COMFYUI_ROOT")
    if env and pathlib.Path(env).is_dir():
        return pathlib.Path(env)
    names = ("ComfyUI", "ComfyUI-aki-v3.2/ComfyUI", "ComfyUI_windows_portable/ComfyUI")
    bases = []
    if os.name == "nt":
        import string
        bases += [pathlib.Path(f"{c}:/") for c in string.ascii_uppercase]
    bases += [pathlib.Path.home(), pathlib.Path("/opt"), pathlib.Path("/mnt")]
    for base in bases:
        for name in names:
            cand = base / name
            if cand.is_dir() and (cand / "input").is_dir():
                return cand
    return pathlib.Path("ComfyUI")  # 相对回退：跨机未配置时提示设 COMFYUI_ROOT


def default_input_root():
    """ComfyUI input 目录：COMFYUI_INPUT > COMFYUI_ROOT/input > 探测。"""
    env = os.environ.get("COMFYUI_INPUT")
    if env and pathlib.Path(env).is_dir():
        return pathlib.Path(env)
    return resolve_comfy_root() / "input"


def default_output_root():
    """ComfyUI output 目录：COMFYUI_OUTPUT > COMFYUI_ROOT/output > 探测。"""
    env = os.environ.get("COMFYUI_OUTPUT")
    if env and pathlib.Path(env).is_dir():
        return pathlib.Path(env)
    return resolve_comfy_root() / "output"


DEFAULT_ROOT = resolve_comfy_root()

# gui_to_api 不认识的节点在这里登记；出现未知节点会打印提示而非静默丢弃
_GUI_SKIP_TYPES = {"MarkdownNote", "Note", "Reroute", "PrimitiveNode"}


def wait_ready(host=DEFAULT_HOST, timeout_s=1200, poll=10, log=print):
    """轮询等待 ComfyUI / 可达；超时抛 RuntimeError。"""
    deadline = time.time() + timeout_s
    i = 0
    while time.time() < deadline:
        try:
            urllib.request.urlopen(host + "/", timeout=5)
            log("ComfyUI ready")
            return True
        except Exception:
            if i % 6 == 0:
                log(f"waiting comfyui ({i})")
            time.sleep(poll)
            i += 1
    raise RuntimeError(f"ComfyUI {timeout_s}s 内未就绪: {host}")


def gui_to_api(path):
    """GUI workflow JSON → API prompt dict（只读转换，不改原卡）。

    覆盖标准节点（UNET/CLIP/VAE Loader、CLIPTextEncode、EmptySD3LatentImage、
    KSampler、SaveImage、LoadImage 等）；自定义节点（如 MiniMaxH3Director）请走
    h3_render_driver.build_h3_api 的手写映射。
    """
    path = pathlib.Path(path)
    d = json.loads(path.read_text(encoding="utf-8"))
    links = {l[0]: (str(l[1]), l[2]) for l in d["links"]}
    api = {}
    for n in d["nodes"]:
        t = n["type"]
        if t in _GUI_SKIP_TYPES:
            continue
        w = n.get("widgets_values") or []
        ins = {}
        for inp in n.get("inputs", []):
            lid = inp.get("link")
            if lid and lid in links:
                sn, slot = links[lid]
                ins[inp["name"]] = [sn, slot]
        if t == "UNETLoader":
            ins.update(unet_name=w[0], weight_dtype=w[1])
        elif t == "ModelSamplingAuraFlow":
            ins.update(shift=w[0])
        elif t == "CLIPLoader":
            ins.update(clip_name=w[0], type=w[1], device=w[2])
        elif t == "VAELoader":
            ins.update(vae_name=w[0])
        elif t == "CLIPTextEncode":
            ins.update(text=w[0])
        elif t == "EmptySD3LatentImage":
            ins.update(width=int(w[0]), height=int(w[1]), batch_size=1)
        elif t == "KSampler":
            ins.update(seed=int(w[0]), steps=int(w[2]), cfg=float(w[3]),
                       sampler_name=w[4], scheduler=w[5], denoise=float(w[6]))
        elif t == "SaveImage":
            ins.update(filename_prefix=w[0])
        elif t == "LoadImage":
            ins.update(image=w[0])
        elif t in ("VAEDecode", "VAEEncode", "ConditioningZeroOut"):
            pass
        else:
            print("  [未知节点] ", t)
        api[str(n["id"])] = {"class_type": t, "inputs": ins}
    return api


def queue_prompt(api, host=DEFAULT_HOST, client_id="autoskills-driver", timeout=60):
    """提交 prompt，返回 prompt_id。HTTPError 原样抛出（调用方决定是否中止）。"""
    req = urllib.request.Request(
        host + "/prompt",
        data=json.dumps({"prompt": api, "client_id": client_id}).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())["prompt_id"]


def wait_history(pid, host=DEFAULT_HOST, poll=5, max_polls=600, log=print):
    """轮询 history 直到该 prompt 出结果。返回 (status_str, history_entry)。

    连续连接失败不立即判死（ComfyUI 忙时超时常见），超过 max_polls 判超时。
    """
    fails = 0
    for _ in range(max_polls):
        time.sleep(poll)
        try:
            with urllib.request.urlopen(f"{host}/history/{pid}", timeout=30) as r:
                h = json.loads(r.read())
            fails = 0
        except Exception as e:
            fails += 1
            log(f"  poll err: {e}")
            if fails >= 5:
                return "unreachable", {}
            continue
        if pid in h:
            st = h[pid]["status"]
            return st.get("status_str", "?"), h[pid]
    return "timeout", {}


def free_models(host=DEFAULT_HOST, unload_models=True, free_memory=True):
    """段间释放模型/显存。注意：量化权重卸载可能触发 comfy_kitchen access violation
    （晚风实测），大内存机器可整链不调此函数——由调用方决定。"""
    req = urllib.request.Request(
        host + "/free",
        data=json.dumps({"unload_models": unload_models, "free_memory": free_memory}).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=60)


def find_output(root, prefix, ext="png", min_size=1024):
    """在 <root>/<prefix>/ 或 <root>/video/ 里找该前缀最新一个产物。

    顺序：若 root/prefix 是目录，取目录内 <prefix>_*.ext；否则在 root/video/ 下
    找 <prefix>_*.ext（视频类）。min_size 过滤 1KB 空壳。
    """
    root = pathlib.Path(root)
    # 视频类：output/video/
    vd = root / "video"
    if vd.is_dir():
        cands = sorted(vd.glob(f"{prefix}_*.{ext}") if ext != "mp4" else vd.glob(f"{prefix}_*.mp4"),
                       key=lambda p: p.stat().st_mtime)
        if cands:
            return cands[-1]
    d = root / prefix
    if d.is_dir():
        files = sorted(d.glob(f"*_*.{ext}"), key=lambda p: p.stat().st_mtime)
        big = [f for f in files if f.stat().st_size > min_size]
        if big:
            return big[-1]
    return None


# ---------- Z-Image Turbo 文生图工作流构造（EP002/第二样本两轮验证的固化参数） ----------

ZIMAGE_DEFAULTS = {
    "unet": "z_image_turbo_int8_convrot.safetensors",
    "clip": "qwen_3_4b.safetensors",
    "vae": "ae.safetensors",
    "shift": 3.0, "steps": 8, "cfg": 1.0,
    "sampler": "res_multistep", "scheduler": "simple",
}


def build_zimage_workflow(prompt, neg, w, h, seed, prefix, **kw):
    """构造 Z-Image Turbo API prompt。参数固化自 EP002/第二样本实测（20/20 出图成功）：
    UNET int8 + qwen_3_4b lumina2 + shift 3.0 + 8step/cfg1.0/res_multistep/simple。
    neg 不超过 10 词口径见 fl2v 手册；烧字防护写在正向（cfg=1.0 负向弱，F54）。"""
    p = dict(ZIMAGE_DEFAULTS)
    p.update(kw)
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": p["unet"], "weight_dtype": "default"}},
        "2": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": p["shift"]}},
        "3": {"class_type": "CLIPLoader", "inputs": {"clip_name": p["clip"], "type": "lumina2", "device": "default"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": p["vae"]}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": prompt}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": neg}},
        "7": {"class_type": "EmptySD3LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "8": {"class_type": "KSampler", "inputs": {"model": ["2", 0], "seed": seed, "steps": p["steps"], "cfg": p["cfg"],
                                                    "sampler_name": p["sampler"], "scheduler": p["scheduler"], "denoise": 1.0,
                                                    "positive": ["5", 0], "negative": ["6", 0], "latent_image": ["7", 0]}},
        "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["4", 0]}},
        "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": prefix}},
    }


def submit_and_track(jobs, host=DEFAULT_HOST, log_path=None, poll=5, timeout_s=3600, log=print):
    """批量提交 + 轮询跟踪。jobs: {key: {"wf": api, ...meta}}；返回 entries（含 done/error）。

    log_path 给了则每次状态变化落盘（进程中断后 --status 可续查）。
    entries 结构：{key: {...meta, pid, done, error}}。
    """
    import json as _json
    entries = {}
    if log_path and pathlib.Path(log_path).exists():
        try:
            entries = _json.loads(pathlib.Path(log_path).read_text(encoding="utf-8"))
        except Exception:
            entries = {}
    submitted = []
    for key, job in jobs.items():
        wf = job["wf"]
        meta = {k: v for k, v in job.items() if k != "wf"}
        req = urllib.request.Request(host + "/prompt",
                                     data=_json.dumps({"prompt": wf}, ensure_ascii=False).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                res = _json.loads(r.read().decode())
        except Exception as e:
            log(f"  {key} 提交失败（ComfyUI 未启动？）: {e}")
            continue
        if "prompt_id" not in res:
            log(f"  {key} 提交失败: {res}")
            continue
        entries[key] = {**meta, "pid": res["prompt_id"], "done": False}
        submitted.append(key)
        log(f"  提交 {key} pid={res['prompt_id'][:8]}")
    if log_path:
        pathlib.Path(log_path).write_text(_json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    if not submitted:
        return entries, 0, 0
    pending = set(submitted)
    t0 = time.time()
    while pending and time.time() - t0 < timeout_s:
        for key in list(pending):
            pid = entries[key]["pid"]
            try:
                with urllib.request.urlopen(f"{host}/history/{pid}", timeout=15) as r:
                    h = _json.loads(r.read().decode()).get(pid, {})
            except Exception:
                continue
            st = h.get("status", {})
            if st.get("completed") or st.get("status_str") == "success":
                entries[key]["done"] = True
                pending.discard(key)
                log(f"  完成 {key}")
            elif st.get("status_str") == "error":
                entries[key]["error"] = str(st)[:300]
                pending.discard(key)
                log(f"  失败 {key}: {entries[key]['error'][:120]}")
        if pending:
            time.sleep(poll)
    if log_path:
        pathlib.Path(log_path).write_text(_json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    return entries, len(submitted) - len(pending), len(submitted)
