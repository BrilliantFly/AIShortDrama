# -*- coding: utf-8 -*-
"""全批视频产物自检（固化自 EP002 verify_all_videos，参数化通用版）。

机器可查（不冒充画面理解）：
  1. 逐镜成品 mp4 存在（按 --manifest 或 --template 通配）
  2. 画幅/帧率（cv2 读流头，与 --width/--height/--fps 对账）
  3. 帧数符合 17k+5 合法档（读实际帧数，容差 ±1 编码舍入）
  4. 时长与帧数自洽
  5. 抽帧（首/中/尾）拼接触表总览 HTML 供人工核对（烧字/黑屏/身份漂移留人工）

依赖：ComfyUI 自带 Python（cv2/numpy/PIL）。
用法：
  python verify_all_videos.py --video-dir <output/video> --manifest <镜->文件名.json> \
      --width 576 --height 1024 --fps 24 [--contact-sheet <总览.html>] [--json <报告.json>]

manifest 格式：{"S001": "prefix-S001_00001_.mp4", ...}；或 --template "prefix-{sid}*.mp4"
自动通配。报告 FAIL-closed：任一镜缺失/画幅不符/帧数非法 → 退出码 1。
"""
import argparse
import base64
import io
import json
import pathlib
import sys

def legal_frame(n):
    """17k+5 合法档（k>=1），容差 ±1 编码舍入。仅适用单段镜视频；
    chunk 合并片（多段拼接）不在此网格，用 --skip-frame-grid 跳过。"""
    k = round((n - 5) / 17)
    return k >= 1 and abs(n - (17 * k + 5)) <= 1


def probe(path):
    import cv2
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return None
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    return {"w": w, "h": h, "fps": round(fps, 3), "frames": n,
            "dur": round(n / fps, 3) if fps else None}


def grab_frames(path, n=3):
    """取首/中/尾 n 帧，返回 [b64 png]。"""
    import cv2
    cap = cv2.VideoCapture(str(path))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    idxs = sorted(set(max(0, min(total - 1, i)) for i in
                      (0, total // 2, total - 1)))[:n]
    out = []
    for i in idxs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, frame = cap.read()
        if not ok:
            continue
        ok, buf = cv2.imencode(".png", frame)
        if ok:
            out.append(base64.b64encode(buf.tobytes()).decode("ascii"))
    cap.release()
    return out


def main():
    ap = argparse.ArgumentParser(description="全批视频产物自检")
    ap.add_argument("--video-dir", required=True)
    ap.add_argument("--manifest", help="JSON：{SHOT: 文件名}")
    ap.add_argument("--template", help="文件名模板，如 prefix-{sid}*.mp4（与 --manifest 二选一）")
    ap.add_argument("--shots", nargs="*", help="镜号列表（配合 --template；缺省取 manifest 全部）")
    ap.add_argument("--width", type=int, required=True)
    ap.add_argument("--height", type=int, required=True)
    ap.add_argument("--fps", type=float, default=24.0)
    ap.add_argument("--json", help="机器报告输出路径")
    ap.add_argument("--contact-sheet", help="抽帧接触表 HTML 输出路径（需 cv2+PIL）")
    ap.add_argument("--skip-frame-grid", action="store_true", help="跳过 17k+5 帧数档检查（chunk 合并片用）")
    args = ap.parse_args()

    vd = pathlib.Path(args.video_dir)
    if args.manifest:
        m = json.loads(pathlib.Path(args.manifest).read_text(encoding="utf-8"))
        items = list(m.items())
    elif args.template:
        sids = args.shots
        if not sids:
            print("ERROR: --template 需要 --shots 镜号列表")
            return 2
        items = []
        for sid in sids:
            hits = sorted(vd.glob(args.template.format(sid=sid)))
            items.append((sid, hits[-1].name if hits else None))
    else:
        print("ERROR: 需要 --manifest 或 --template")
        return 2

    errs, warns, report = [], [], {}
    frames_cache = {}
    for sid, fn in items:
        ent = {"file": fn}
        if not fn:
            errs.append(f"{sid}: 成片缺失")
            report[sid] = ent
            continue
        p = vd / fn
        if not p.exists() or p.stat().st_size < 100 * 1024:
            errs.append(f"{sid}: 文件缺失或 <100KB: {fn}")
            report[sid] = ent
            continue
        pr = probe(p)
        ent.update(pr or {})
        if not pr:
            errs.append(f"{sid}: 无法读流 {fn}")
        else:
            if (pr["w"], pr["h"]) != (args.width, args.height):
                errs.append(f"{sid}: 画幅 {pr['w']}x{pr['h']} != {args.width}x{args.height}")
            if abs(pr["fps"] - args.fps) > 0.5:
                warns.append(f"{sid}: fps {pr['fps']} != {args.fps}")
            if not args.skip_frame_grid and not legal_frame(pr["frames"]):
                errs.append(f"{sid}: 帧数 {pr['frames']} 不在 17k+5 合法档")
            if pr["dur"] and abs(pr["dur"] - pr["frames"] / args.fps) > 0.1:
                warns.append(f"{sid}: 时长/帧数不自洽 dur={pr['dur']}")
        frames_cache[sid] = (p, ent)
        report[sid] = ent

    if args.contact_sheet and frames_cache:
        rows = []
        for sid, (p, ent) in frames_cache.items():
            imgs = grab_frames(p)
            cells = "".join(
                f'<img src="data:image/png;base64,{b}" style="width:150px;margin:2px">'
                for b in imgs)
            rows.append(f'<div style="margin:6px 0"><b>{sid}</b> {ent.get("frames")}帧 '
                        f'{ent.get("w")}x{ent.get("h")}{cells}</div>')
        html = ("<!doctype html><meta charset='utf-8'><title>成片接触表</title>"
                "<body style='font-family:sans-serif'>" + "".join(rows) + "</body>")
        pathlib.Path(args.contact_sheet).write_text(html, encoding="utf-8")
        print(f"[CONTACT] {args.contact_sheet}（{len(frames_cache)} 镜 × 首/中/尾）")

    if args.json:
        pathlib.Path(args.json).write_text(
            json.dumps({"errors": errs, "warnings": warns, "shots": report},
                       ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[SUMMARY] {len(items)} 镜 | FAIL {len(errs)} | WARN {len(warns)}")
    for e in errs:
        print("  ERROR:", e)
    for w_ in warns:
        print("  WARN:", w_)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
