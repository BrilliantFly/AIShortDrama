#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vendor 外部副本指纹清单：记录每一份原版快照的 sha256，检测源端/副本漂移。

纪律：本工具**只读 vendor 原件**，--refresh 只重写清单文件，不改任何副本内容。

用法：
  python tools/vendor_manifest.py --refresh       # 首次生成 / 合法更新副本后重建
  python tools/vendor_manifest.py --check         # 校验包内副本：缺失/改动/新增
  python tools/vendor_manifest.py --source-check  # 比对源端：源端被改/缺失/无映射
源端根默认取本包上三级，跨机可设 AISD_ROOT；路径均相对，不写盘符。
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
FLOW = HERE.parent
VENDOR = FLOW / "vendor"
MANIFEST = VENDOR / "MANIFEST.json"
SOURCE_MAP = VENDOR / "SOURCE_MAP.json"

CATEGORY_ROOTS = {
    "门禁": "两路线 h3_lint 与质量链原件副本",
    "引用": "方案文档 / 实跑脚本 / 交付工具原件副本",
    "参考SKILLS": "外部参考（可选，不纳入巡检；依赖已内化至 vendor/依赖）",
}


# v2（2026-12-10）：参考SKILLS 降级为「可选外部参考」——所需内容已内化到
# vendor/依赖/（候选实现 + storyboard_lint 三件套 + 审计底稿）。
# 外部参考目录可以整体移走/删除而不再产生巡检警告；不纳入指纹登记与漂移检查。
OPTIONAL_EXTERNAL = ("参考SKILLS",)


def iter_vendor_files():
    for p in sorted(VENDOR.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts or p == MANIFEST:
            continue
        if any(part in OPTIONAL_EXTERNAL for part in p.relative_to(VENDOR).parts):
            continue
        yield p


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def classify(rel):
    parts = Path(rel).parts
    category = parts[1] if len(parts) > 1 else "其他"
    route = None
    if category == "门禁" and len(parts) > 2:
        route = parts[2] if parts[2] in ("fl2v", "r2v") else "shared"
    elif category == "引用" and len(parts) > 3 and parts[2] in ("方案文档", "实跑脚本"):
        route = parts[3] if parts[3] in ("fl2v", "r2v") else "shared"
    return category, route


def refresh():
    files = {}
    for p in iter_vendor_files():
        rel = p.relative_to(FLOW).as_posix()
        category, route = classify(rel)
        files[rel] = {"sha256": sha256(p), "bytes": p.stat().st_size,
                      "category": category, "route": route}
    data = {"schema": "1.0", "generated": date.today().isoformat(),
            "note": "vendor 为原版快照；清单只记指纹，不改副本。副本合法更新后须重跑 --refresh。",
            "category_roots": CATEGORY_ROOTS, "files": files}
    MANIFEST.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"指纹清单已写入：{MANIFEST.relative_to(FLOW)}（{len(files)} 份副本）")
    return 0


def load():
    if not MANIFEST.exists():
        return None
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def drift():
    """返回 (missing, changed, added) 三个相对路径列表。"""
    data = load()
    if data is None:
        return [], [], ["<MANIFEST.json 不存在>"]
    recorded = data.get("files", {})
    current = {p.relative_to(FLOW).as_posix(): p for p in iter_vendor_files()}
    missing = sorted(set(recorded) - set(current))
    added = sorted(set(current) - set(recorded))
    changed = sorted(rel for rel in set(recorded) & set(current)
                     if recorded[rel]["sha256"] != sha256(current[rel]))
    return missing, changed, added


def check():
    missing, changed, added = drift()
    for rel in missing:
        print(f"  [缺失] {rel}")
    for rel in changed:
        print(f"  [改动] {rel}")
    for rel in added:
        print(f"  [新增未登记] {rel}")
    total = len(missing) + len(changed) + len(added)
    registered = len((load() or {}).get("files", {}))
    print(f"vendor 指纹：{registered} 份登记，漂移 {total} 处")
    return 1 if total else 0


def source_root(smap):
    env = smap.get("base_env", "AISD_ROOT")
    val = os.environ.get(env)
    if val:
        return Path(val).expanduser().resolve()
    return (FLOW / smap.get("base_default", "../../..")).resolve()


def source_path_for(rel, smap):
    """按 overrides -> roots 最长前缀匹配给副本找源端路径；无映射返回 None。"""
    overrides = smap.get("overrides", {})
    if rel in overrides:
        return overrides[rel]
    best = None
    for rule in smap.get("roots", []):
        prefix = rule["vendor"]
        if rel.startswith(prefix) and (best is None or len(prefix) > len(best[0])):
            best = (prefix, rule["source"] + rel[len(prefix):])
    return best[1] if best else None


def source_drift():
    """返回 (changed, missing, unmapped, expected_diff, skipped) 五组相对路径列表。"""
    smap = json.loads(SOURCE_MAP.read_text(encoding="utf-8"))
    data = load() or {}
    root = source_root(smap)
    no_source = set(smap.get("no_source", []))
    # 以 / 结尾的条目按目录前缀豁免（网络下载参考 SKILL 等整目录无源端的情况）
    no_dirs = tuple(x for x in no_source if x.endswith("/"))
    expected = set(smap.get("expected_diff", []))
    changed, missing, unmapped, seen_expected, skipped = [], [], [], [], []
    for rel in sorted(data.get("files", {})):
        if rel in no_source or rel.startswith(no_dirs):
            skipped.append(rel)
            continue
        src_rel = source_path_for(rel, smap)
        if src_rel is None:
            unmapped.append(rel)
            continue
        sp = root / src_rel
        if not sp.exists():
            missing.append(rel)
            continue
        if sha256(sp) != data["files"][rel]["sha256"]:
            (seen_expected if rel in expected else changed).append(rel)
    return changed, missing, unmapped, seen_expected, skipped


def source_check():
    changed, missing, unmapped, seen_expected, skipped = source_drift()
    for rel in changed:
        print(f"  [源端已改] {rel}")
    for rel in missing:
        print(f"  [源端缺失] {rel}")
    for rel in unmapped:
        print(f"  [无源端映射] {rel}")
    for rel in seen_expected:
        print(f"  [已知变换] {rel}（包内有意改造，见 SOURCE_MAP.expected_diff_note）")
    total = len(changed) + len(missing) + len(unmapped)
    print(f"源端漂移：异常 {total}（源端已改 {len(changed)} / 缺失 {len(missing)} / "
          f"无映射 {len(unmapped)}）；已知变换 {len(seen_expected)}，"
          f"合法例外 {len(skipped)}")
    if not json.loads(SOURCE_MAP.read_text(encoding="utf-8")).get("base_env") in os.environ:
        print(f"提示：源端根按默认相对路径解析为 {source_root(json.loads(SOURCE_MAP.read_text(encoding='utf-8')))}；"
              f"跨机请设环境变量")
    return 1 if total else 0


def main():
    ap = argparse.ArgumentParser(description="vendor 副本指纹清单")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--refresh", action="store_true", help="重建清单（不改 vendor 原件）")
    g.add_argument("--check", action="store_true", help="校验缺失/改动/新增")
    g.add_argument("--source-check", action="store_true", help="比对源端是否漂移")
    a = ap.parse_args()
    if a.refresh:
        return refresh()
    if a.source_check:
        return source_check()
    return check()


if __name__ == "__main__":
    sys.exit(main())
