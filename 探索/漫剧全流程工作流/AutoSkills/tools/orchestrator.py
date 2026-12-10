#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""漫剧全流程工作流 · 节点调度器

核心能力：
  --list              列出全部节点、当前实现、候选实现
  --plan              生成执行计划（含每节点产物落点、门禁）
  --use N07 xxx        切换节点实现（只改 registry.json 的 active 字段）
  --resolve N07        解析某节点当前生效产物路径（供下游读取）
  --workspace <项目根> 初始化产物隔离目录骨架
  --validate          校验注册表 + 包内路径纪律：实现存在、门禁存在、active 合法、无包外路径
  --path-lint          只跑内容层路径纪律检查（盘符/包外根/占位符根路径）
  --gate <阶段>        调用现役质量链跑门禁
  --gate-route r2v     配合 --gate 选用 r2v 质量链（默认 fl2v）

设计纪律（见 SKILL.md）：
  槽位固定、实现可换、产物隔离、门禁自动验。
  切换实现只改 active 一个字段，不碰节点结构、不碰下游读取逻辑。
"""
import json
import re
import sys
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
FLOW = HERE.parent
REG = FLOW / "registry.json"


def load_reg():
    return json.loads(REG.read_text(encoding="utf-8"))


def repo_root(reg, override=None):
    if override:
        return Path(override)
    # 从工作流目录向上找含 .git 的根
    for p in FLOW.parents:
        if (p / ".git").exists():
            return p
    return FLOW.parents[1]


def resolve_gate(gate, reg, root):
    """解析 gate_root: / r2v_gate_root: / drama_root: / skill_root: 前缀为绝对路径。

    skill_root 指向工作流自带的门禁目录（SKILLS/），gate_root / r2v_gate_root 指向
    AutoSkills 内自包含的门禁副本（vendor/门禁/fl2v、vendor/门禁/r2v），drama_root 指向 AutoSkills
    内化依赖副本（vendor/依赖/drama-skills）。**全部相对 AutoSkills 根（FLOW）解析**。
    """
    if ":" in gate:
        key, rel = gate.split(":", 1)
        base = {"gate_root": reg.get("gate_root"),
                "r2v_gate_root": reg.get("r2v_gate_root"),
                "skill_root": reg.get("skill_root"),
                "drama_root": reg.get("drama_root")}.get(key)
        if not base:
            return None
        return FLOW / base / rel
    return FLOW / gate


def node_gates_all(node):
    """节点全部声明门禁（gates + gates_by_route 展开），供校验与展示。"""
    return list(node.get("gates") or []) + [g for rl in (node.get("gates_by_route") or {}).values() for g in rl]


def impl_dir(node, impl_id):
    """实现的本地实现目录（可选）；返回相对 FLOW 的路径或 None。"""
    cand = node["candidates"].get(impl_id, {})
    rel = cand.get("impl")
    return (FLOW / rel) if rel else None


def workspace_root(root, reg):
    return root / reg["workspace"]["root"]


def artifact_dir(root, reg, node_id, impl_id, create=False):
    # 目录名用「N07-运镜设计」形式，与节点契约文档一致
    node = next((n for n in reg["nodes"] if n["id"] == node_id), None)
    label = f"{node_id}-{node['name']}" if node else node_id
    d = workspace_root(root, reg) / label / impl_id
    if create:
        d.mkdir(parents=True, exist_ok=True)
    return d


def active_map(root, reg):
    """读取 _active.json；不存在则以 registry 的 active 为准。"""
    ap = workspace_root(root, reg) / "_active.json"
    if ap.exists():
        return json.loads(ap.read_text(encoding="utf-8"))
    return {n["id"]: n["active"] for n in reg["nodes"]}


def cmd_list(reg, root):
    print(f"漫剧全流程工作流 v{reg['version']}  ·  原则：{reg['principle']}\n")
    for n in reg["nodes"]:
        act = n["active"]
        mark = "★" if n.get("swap") else "-"
        print(f"[{mark}] {n['id']} {n['name']}  ({n['layer']} / {n['phase']})")
        print(f"     当前: {act}")
        others = [k for k in n["candidates"] if k != act]
        if others:
            print(f"     候选: {', '.join(others)}  ← --use {n['id']} <候选名> 切换")
        if n["gates"]:
            print(f"     门禁: {', '.join(n['gates'])}")
        for route, gl in (n.get("gates_by_route") or {}).items():
            print(f"     门禁({route} 路线): {', '.join(gl)}")
        if n.get("notes"):
            print(f"     备注: {n['notes']}")
    print(f"\n产物隔离: {reg['workspace']['pattern']}")


# ---- 内容层路径纪律 lint -------------------------------------------------
# 只扫「执行入口文件」：注册表、入口 SKILL、节点契约、各节点 SKILL、本包脚本。
# vendor/ 与 SKILLS/**/references/ 是原版资料副本，其内部历史路径属于资料原文，不参与 lint。
BANNED_ROOTS = ("1_AI漫剧全流程解决方案/", "2_R2V-全流程解决方案/", "2_工作流/", "5_漫剧/", "6_剪辑/", "未说出口/分镜/")
DRIVE_RE = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/]")
PLACEHOLDER_ROOT_RE = re.compile(r"<[A-Za-z0-9_.]*[0-9][A-Za-z0-9_.]*>/")
EXPLAIN_RE = re.compile(r"禁止|不得|禁用|勿|示例|举例|例：|已改|仅留痕|误写|BANNED_ROOTS")


def lint_scope():
    files = [FLOW / "registry.json", FLOW / "SKILL.md",
             FLOW / "工作流总手册.md", FLOW / "AutoSkills完整目录.md"]
    files += sorted((FLOW / "节点契约").glob("*.md"))
    files += sorted((FLOW / "SKILLS").glob("*.md"))
    files += sorted((FLOW / "SKILLS").glob("*/SKILL.md"))
    files += sorted((FLOW / "SKILLS").glob("*.py"))
    files += sorted((FLOW / "tools").glob("*.py"))
    return [f for f in dict.fromkeys(files) if f.exists()]


def path_lint():
    """返回包内路径纪律违规列表（内容层，存在性校验之外）。"""
    issues = []
    for f in lint_scope():
        for lineno, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if EXPLAIN_RE.search(line):
                continue
            kinds = []
            if DRIVE_RE.search(line):
                kinds.append("盘符绝对路径")
            hit_root = next((b for b in BANNED_ROOTS if b in line), None)
            if hit_root:
                kinds.append(f"包外根路径 {hit_root}")
            if PLACEHOLDER_ROOT_RE.search(line):
                kinds.append("占位符根路径")
            if kinds:
                issues.append(f"{f.relative_to(FLOW)}:{lineno} [{'; '.join(kinds)}] {line.strip()[:120]}")
    return issues


def vendor_drift_warnings():
    """读 vendor/MANIFEST.json + SOURCE_MAP.json，报副本与源端漂移（警告，不阻断）。"""
    try:
        sys.path.insert(0, str(HERE))
        import vendor_manifest
        missing, changed, added = vendor_manifest.drift()
        out = [f"vendor 副本缺失：{r}" for r in missing]
        out += [f"vendor 副本指纹变更：{r}（合法更新后跑 python tools/vendor_manifest.py --refresh）" for r in changed]
        out += [f"vendor 新增副本未登记：{r}" for r in added]
        src_changed, src_missing, src_unmapped, _, _ = vendor_manifest.source_drift()
        out += [f"vendor 源端已改：{r}（核查后决定是否 --refresh）" for r in src_changed]
        out += [f"vendor 源端缺失：{r}" for r in src_missing]
        out += [f"vendor 无源端映射：{r}（补 SOURCE_MAP.json）" for r in src_unmapped]
        return out
    except Exception as exc:
        return [f"vendor 指纹/源端清单不可用：{exc}"]


def cmd_validate(reg, root):
    errs = []
    warns = []
    for n in reg["nodes"]:
        act = n["active"]
        if act not in n["candidates"]:
            errs.append(f"{n['id']} active={act} 不在候选清单")
        for iid, cand in n["candidates"].items():
            src = cand.get("source")
            if src:
                if Path(src).is_absolute():
                    p = Path(src)
                else:
                    # 先按相对工作流目录解析，再按相对仓库根解析
                    p = FLOW / src
                    if not p.exists():
                        p = root / src
                if not p.exists():
                    warns.append(f"{n['id']}/{iid} source 不存在: {src}")
            il = cand.get("impl")
            if il and not (FLOW / il).exists():
                warns.append(f"{n['id']}/{iid} impl 目录不存在: {il}")
        for g in node_gates_all(n):
            gp = resolve_gate(g, reg, root)
            if gp is None or not gp.exists():
                errs.append(f"{n['id']} 门禁脚本不存在: {g} -> {gp}")
    for issue in path_lint():
        errs.append(f"路径纪律: {issue}")
    warns.extend(vendor_drift_warnings())
    print(f"校验：{len(reg['nodes'])} 节点，错误 {len(errs)}，警告 {len(warns)}")
    for e in errs:
        print("  [错误]", e)
    for w in warns:
        print("  [警告]", w)
    return 1 if errs else 0


def cmd_plan(reg, root, ws=None):
    amap = active_map(root, reg) if ws else {n["id"]: n["active"] for n in reg["nodes"]}
    print("执行计划（按 phase 顺序，产物按实现隔离）\n")
    order = {"meta": 0, "pre": 1, "create": 2, "prompt": 3,
             "produce": 4, "edit": 5, "review": 6}
    nodes = sorted(reg["nodes"], key=lambda n: (order.get(n["phase"], 9), n["id"]))
    for n in nodes:
        impl = amap.get(n["id"], n["active"])
        cand = n["candidates"].get(impl, {})
        src = cand.get("source", "?")
        print(f"{n['id']} {n['name']}  ← {impl}")
        print(f"   方法: {src}")
        if ws:
            print(f"   产物: {artifact_dir(root, reg, n['id'], impl)}/")
        print(f"   输出: {', '.join(n['outputs'])}")
        if n["gates"]:
            print(f"   门禁: {', '.join(n['gates'])}")
        for route, gl in (n.get("gates_by_route") or {}).items():
            print(f"   门禁({route} 路线): {', '.join(gl)}")
    print("\n说明：--plan 只生成计划；实际执行由 agent 按 SKILL.md 编排表逐节点加载方法文件。")


def cmd_use(reg, node_id, impl_id, root, ws=None):
    node = next((n for n in reg["nodes"] if n["id"].upper() == node_id.upper()), None)
    if not node:
        print(f"节点不存在: {node_id}"); return 1
    if impl_id not in node["candidates"]:
        print(f"{node['id']} 无候选 {impl_id}；可选: {', '.join(node['candidates'])}"); return 1
    old = node["active"]
    node["active"] = impl_id
    REG.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{node['id']} {node['name']}: {old} → {impl_id}")
    # 同步工作区 active 指针（若已初始化）
    if ws:
        ap = workspace_root(root, reg) / "_active.json"
        amap = active_map(root, reg)
        amap[node["id"]] = impl_id
        ap.write_text(json.dumps(amap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        d = artifact_dir(root, reg, node["id"], impl_id, create=True)
        print(f"产物目录就绪: {d}")
    print("下游按 active 指针读取，无需改动。切换完成。")
    return 0


def cmd_resolve(reg, node_id, root):
    node = next((n for n in reg["nodes"] if n["id"].upper() == node_id.upper()), None)
    if not node:
        print(f"节点不存在: {node_id}"); return 1
    impl = active_map(root, reg).get(node["id"], node["active"])
    d = artifact_dir(root, reg, node["id"], impl)
    print(str(d))


def cmd_workspace(reg, root):
    ws = workspace_root(root, reg)
    ws.mkdir(parents=True, exist_ok=True)
    amap = {n["id"]: n["active"] for n in reg["nodes"]}
    ap = ws / "_active.json"
    if not ap.exists():
        ap.write_text(json.dumps(amap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for n in reg["nodes"]:
        for iid in n["candidates"]:
            artifact_dir(root, reg, n["id"], iid, create=True)
    print(f"产物隔离骨架已建立: {ws}")
    print(f"  {len(reg['nodes'])} 节点 × 各自候选实现，各自独立目录")
    print(f"  active 指针: {ap}")


def cmd_gate(reg, root, stage, route="fl2v"):
    import subprocess
    key = "gate_root" if route == "fl2v" else "r2v_gate_root"
    qc = resolve_gate(f"{key}:run_quality_chain.py", reg, root)
    if not qc or not qc.exists():
        print(f"质量链脚本不存在（route={route}）"); return 1
    if route == "r2v" and stage in ("frames", "assemble"):
        print(f"r2v 质量链无 {stage} 阶段：静帧由 N05 门、装配由 N10 csv_to_timeline --check-only 承担")
        return 2
    cmd = [sys.executable, str(qc), "--stage", stage]
    print("执行:", " ".join(cmd))
    return subprocess.run(cmd, cwd=str(root)).returncode


def main():
    ap = argparse.ArgumentParser(description="漫剧全流程工作流节点调度器")
    ap.add_argument("--list", action="store_true", help="列出节点与实现")
    ap.add_argument("--plan", action="store_true", help="生成执行计划")
    ap.add_argument("--validate", action="store_true", help="校验注册表 + 路径纪律")
    ap.add_argument("--path-lint", action="store_true", help="只跑内容层路径纪律检查")
    ap.add_argument("--use", nargs=2, metavar=("节点", "实现"), help="切换节点实现")
    ap.add_argument("--resolve", metavar="节点", help="解析节点当前生效产物路径")
    ap.add_argument("--workspace", metavar="项目根", help="产物隔离的项目根；可单独用=初始化骨架，或与其他命令联用指定落点")
    ap.add_argument("--gate", metavar="阶段", help="跑质量链门禁(n2/csv/frames/assemble/delivery/all)")
    ap.add_argument("--gate-route", choices=("fl2v", "r2v"), default="fl2v", help="质量链路线，默认 fl2v")
    ap.add_argument("--root", help="仓库根（默认自动探测）")
    args = ap.parse_args()

    reg = load_reg()
    repo = repo_root(reg, args.root)
    # 产物落点：--workspace 指定的项目根，默认仓库根
    root = Path(args.workspace) if args.workspace else repo
    ws_init_only = args.workspace and not (args.list or args.validate or args.plan
                                           or args.use or args.resolve or args.gate
                                           or args.gate_route != "fl2v")
    ws = workspace_root(root, reg).exists()

    if args.list:
        return cmd_list(reg, repo)
    if args.path_lint:
        issues = path_lint()
        print(f"路径纪律：{len(issues)} 处违规")
        for i in issues:
            print("  [违规]", i)
        return 1 if issues else 0
    if args.validate:
        return cmd_validate(reg, repo)
    if args.plan:
        return cmd_plan(reg, root, ws)
    if args.use:
        return cmd_use(reg, args.use[0], args.use[1], root, ws)
    if args.resolve:
        return cmd_resolve(reg, args.resolve, root)
    if ws_init_only:
        return cmd_workspace(reg, root)
    if args.gate:
        return cmd_gate(reg, repo, args.gate, args.gate_route)

    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
