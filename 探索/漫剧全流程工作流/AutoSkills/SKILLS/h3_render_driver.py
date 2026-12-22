# -*- coding: utf-8 -*-
"""H3 导演台视频渲染驱动（固化自 晚风经过跑道 render_video/split_render/run_pipeline）。

- MiniMaxH3Director 自定义节点无法走通用 gui_to_api，此处手写 API 映射（只读原卡）。
- 支持把 timeline 按 --chunks 均分拆段渲染，规避单节点执行内存累积；chunk 间可 /free。
- 断点续跑：chunk 成片已存在（>1MB）自动跳过。
- 全部 chunk 成功后 ffmpeg concat 合并（-c copy 无重编码）。

用法：
  python h3_render_driver.py --workflow <导演台GUI.json> --out-dir <产物目录> \
      --chunks 3 --cache-name <项目名> --prefix <输出前缀> [--ffmpeg <ffmpeg路径>] \
      [--host http://127.0.0.1:8188] [--dry-run] [--seed-base 42001]

经验锚点（晚风/撑伞实测）：
  - clear_vram_between_segments=False 绕开量化权重卸载 access violation（comfy_kitchen
    dispatch bug，61GB 内存权重驻留即可）；--clear-vram 显式开启才置 True。
  - chunk 间默认不调 /free（同上崩溃路径）；--free-between-chunks 才释放。
"""
import argparse
import json
import pathlib
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from comfy_api import DEFAULT_HOST, DEFAULT_ROOT, find_output, queue_prompt, wait_history, wait_ready


def build_h3_api(workflow_path, cache_name, clear_vram=False, client_tag="autoskills"):
    """读导演台 GUI JSON，构造 H3 API prompt（只读，不改原卡）。"""
    d = json.loads(pathlib.Path(workflow_path).read_text(encoding="utf-8"))
    node5 = [n for n in d["nodes"] if n["type"] == "MiniMaxH3Director"][0]
    save = [n for n in d["nodes"] if n["type"] == "SaveVideo"][0]
    w = node5["widgets_values"]
    unet = next(n for n in d["nodes"] if n["type"] == "UNETLoader")
    clip = next(n for n in d["nodes"] if n["type"] == "CLIPLoader")
    vaes = [n for n in d["nodes"] if n["type"] == "VAELoader"]
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": unet["widgets_values"][0], "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": clip["widgets_values"][0], "type": "minimax", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": vaes[0]["widgets_values"][0]}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": (vaes[1] if len(vaes) > 1 else vaes[0])["widgets_values"][0]}},
        "5": {"class_type": "MiniMaxH3Director", "inputs": {
            "task_type": w[0], "global_prompt": w[1],
            "bd_grp_sample": w[2], "cfg": w[3], "seed": w[4],
            "frame_rate": w[6], "width": w[7], "height": w[8],
            "ref_max_size": w[9], "total_frames": w[10], "timeline_data": w[11],
            "bd_grp_advanced": w[12], "steps": w[13], "sampler": w[14], "scheduler": w[15],
            "shift_video": w[16], "shift_audio": w[17],
            "bd_grp_perf": w[18], "clear_vram_between_segments": clear_vram,
            "export_source_images": w[20],
            "cache_frames_codec": "ffv1",
            "cache_name": cache_name}},
        "6": {"class_type": "CreateVideo", "inputs": {"images": ["5", 0], "audio": ["5", 1], "fps": 24.0, "bit_depth": 8}},
        "7": {"class_type": "SaveVideo", "inputs": {"video": ["6", 0], "filename_prefix": save["widgets_values"][0],
                                                    "format": save["widgets_values"][1],
                                                    "codec": save["widgets_values"][2] if len(save["widgets_values"]) > 2 else "auto"}},
    }


def split_timeline(workflow_path, n_chunks, out_dir, seed_base=42001, prefix="video/h3-chunk"):
    """把导演台 GUI JSON 的 timeline 均分 n_chunks 段，各写一个 chunk JSON。返回 [(cidx, lo, hi, path)]。"""
    d = json.loads(pathlib.Path(workflow_path).read_text(encoding="utf-8"))
    node5 = [n for n in d["nodes"] if n["type"] == "MiniMaxH3Director"][0]
    save = [n for n in d["nodes"] if n["type"] == "SaveVideo"][0]
    tl = json.loads(node5["widgets_values"][11])
    total = len(tl["segments"])
    bounds = []
    step = (total + n_chunks - 1) // n_chunks
    lo = 0
    for c in range(1, n_chunks + 1):
        hi = min(lo + step, total)
        if lo >= total:
            break
        bounds.append((c, lo, hi))
        lo = hi
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    plans = []
    for cidx, lo, hi in bounds:
        dd = json.loads(json.dumps(d, ensure_ascii=False))  # 深拷贝
        n5 = [n for n in dd["nodes"] if n["type"] == "MiniMaxH3Director"][0]
        sv = [n for n in dd["nodes"] if n["type"] == "SaveVideo"][0]
        t = json.loads(n5["widgets_values"][11])
        segs = t["segments"][lo:hi]
        start = 0
        for s in segs:
            s["start"] = start
            start += s["length"]
        t["segments"] = segs
        t["totalFrames"] = start
        n5["widgets_values"][10] = start          # total_frames
        n5["widgets_values"][11] = json.dumps(t, ensure_ascii=False)
        n5["widgets_values"][4] = seed_base + cidx  # seed 区分 chunk
        sv["widgets_values"][0] = f"{prefix}c{cidx}"
        p = out_dir / f"_chunk{cidx}.json"
        p.write_text(json.dumps(dd, ensure_ascii=False, indent=2), encoding="utf-8")
        plans.append((cidx, lo, hi, p))
    return plans


def find_ffmpeg():
    """优先 imageio_ffmpeg 自带二进制（在 ComfyUI 同级 python 环境下），其次 PATH。"""
    import glob
    py_dir = DEFAULT_ROOT.parent / "python" / "Lib" / "site-packages" / "imageio_ffmpeg" / "binaries"
    hits = sorted(glob.glob(str(py_dir / "ffmpeg-*.exe")))
    if hits:
        return hits[0]
    return "ffmpeg"


def main():
    ap = argparse.ArgumentParser(description="H3 导演台分批渲染驱动")
    ap.add_argument("--workflow", required=True, help="导演台 GUI workflow JSON")
    ap.add_argument("--out-dir", required=True, help="chunk JSON 与合并产物目录")
    ap.add_argument("--chunks", type=int, default=1, help="timeline 均分块数（1=整链一次跑）")
    ap.add_argument("--prefix", default="video/h3-fl2v", help="SaveVideo filename_prefix 基名")
    ap.add_argument("--cache-name", default="h3_render", help="H3 cache_frames cache_name（按项目区分）")
    ap.add_argument("--seed-base", type=int, default=42001)
    ap.add_argument("--host", default=DEFAULT_HOST)
    ap.add_argument("--root", default=str(DEFAULT_ROOT), help="ComfyUI 根目录（找 output/video）")
    ap.add_argument("--ffmpeg", default=None, help="ffmpeg 路径；缺省用 imageio_ffmpeg 二进制")
    ap.add_argument("--clear-vram", action="store_true", help="段间卸载权重（默认关，量化权重有崩溃路径）")
    ap.add_argument("--free-between-chunks", action="store_true", help="chunk 间调 /free（默认关）")
    ap.add_argument("--final-name", default="h3-preview-merged.mp4")
    ap.add_argument("--dry-run", action="store_true", help="只拆 chunk 写 JSON，不提交渲染")
    args = ap.parse_args()

    if args.chunks > 1:
        plans = split_timeline(args.workflow, args.chunks, args.out_dir,
                               seed_base=args.seed_base, prefix=args.prefix)
    else:
        plans = [(1, 0, None, pathlib.Path(args.workflow))]

    if args.dry_run:
        for c, lo, hi, p in plans:
            print(f"[DRY] chunk{c} segs {lo}-{(hi if hi is not None else 'end')-1} -> {p}")
        return 0

    wait_ready(args.host)
    ffmpeg = args.ffmpeg or find_ffmpeg()
    parts = []
    for cidx, lo, hi, wfp in plans:
        prefix_c = f"{args.prefix}c{cidx}"
        f = find_output(pathlib.Path(args.root) / "output", prefix_c, ext="mp4")
        if f and f.stat().st_size > 1024 * 1024:
            print(f"[CHUNK {cidx}] 已存在成片 {f.name}，跳过")
            parts.append(f)
            continue
        api = build_h3_api(wfp, args.cache_name, clear_vram=args.clear_vram)
        api["5"]["inputs"]["cache_name"] = f"{args.cache_name}_c{cidx}"
        pid = queue_prompt(api, host=args.host, client_id=f"{args.cache_name}_c{cidx}")
        print(f"[CHUNK {cidx}] queued {pid} (segs {lo}-{(hi if hi else 'end')-1})")
        st, _ = wait_history(pid, host=args.host, poll=60)
        if st != "success":
            print(f"[ABORT] chunk {cidx}: {st}")
            return 1
        f = find_output(pathlib.Path(args.root) / "output", prefix_c, ext="mp4")
        print(f"  output: {f}")
        parts.append(f)
        if args.free_between_chunks:
            from comfy_api import free_models
            free_models(args.host)
            print("  models freed")

    if len(parts) == 1:
        final = pathlib.Path(args.out_dir) / args.final_name
        import shutil
        shutil.copy2(parts[0], final)
        print("[DONE] 单 chunk，直接拷贝 ->", final)
        return 0
    lst = pathlib.Path(args.out_dir) / "_concat.txt"
    lst.write_text("\n".join(f"file '{p.as_posix()}'" for p in parts), encoding="utf-8")
    final = pathlib.Path(args.out_dir) / args.final_name
    r = subprocess.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(final)],
                       capture_output=True, text=True)
    print("[CONCAT]", "ok" if r.returncode == 0 else r.stderr[-600:])
    print("[DONE]", final)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
