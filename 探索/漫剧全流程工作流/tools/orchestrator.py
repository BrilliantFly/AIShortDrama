#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""漫剧全流程工作流 · 节点调度器

核心能力：
  --list              列出全部节点、当前实现、候选实现
  --plan              生成执行计划（含每节点产物落点、门禁）
  --use N07 xxx        切换节点实现（只改 registry.json 的 active 字段）
  --resolve N07        解析某节点当前生效产物路径（供下游读取）
  --workspace <项目根> 初始化产物隔离目录骨架
  --validate          校验注册表：实现存在、门禁脚本存在、active 合法
  --gate <阶段>        调用现役质量链跑门禁

设计纪律（见 SKILL.md）：
  槽位固定、实现可换、产物隔离、门禁自动验。
  切换实现只改 active 一个字段，不碰节点结构、不碰下游读取逻辑。
"""
import json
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
    """解析 gate_root: / drama_root: / skill_root: 前缀为绝对路径。

    skill_root 指向工作流自带的门禁目录（SKILLS/），gate_root 指向现役 H3 门禁，
    drama_root 指向 drama skill 脚本。三者都相对仓库根解析。
    """
    if ":" in gate:
        key, rel = gate.split(":", 1)
        base = {"gate_root": reg.get("gate_root"),
                "skill_root": reg.get("skill_root"),
                "drama_root": reg.get("drama_root")}.get(key)
        if not base:
            return None
        return root / base / rel
    return root / gate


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
    print(f"\n产物隔离: {reg['workspace']['pattern']}")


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
        for g in n["gates"]:
            gp = resolve_gate(g, reg, root)
            if gp is None or not gp.exists():
                errs.append(f"{n['id']} 门禁脚本不存在: {g} -> {gp}")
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


def cmd_gate(reg, root, stage):
    import subprocess
    qc = resolve_gate("gate_root:run_quality_chain.py", reg, root)
    if not qc or not qc.exists():
        print("质量链脚本不存在"); return 1
    cmd = [sys.executable, str(qc), "--stage", stage]
    print("执行:", " ".join(cmd))
    return subprocess.run(cmd, cwd=str(root)).returncode


def main():
    ap = argparse.ArgumentParser(description="漫剧全流程工作流节点调度器")
    ap.add_argument("--list", action="store_true", help="列出节点与实现")
    ap.add_argument("--plan", action="store_true", help="生成执行计划")
    ap.add_argument("--validate", action="store_true", help="校验注册表")
    ap.add_argument("--use", nargs=2, metavar=("节点", "实现"), help="切换节点实现")
    ap.add_argument("--resolve", metavar="节点", help="解析节点当前生效产物路径")
    ap.add_argument("--workspace", metavar="项目根", help="产物隔离的项目根；可单独用=初始化骨架，或与其他命令联用指定落点")
    ap.add_argument("--gate", metavar="阶段", help="跑质量链门禁(n2/csv/frames/assemble/delivery/all)")
    ap.add_argument("--root", help="仓库根（默认自动探测）")
    args = ap.parse_args()

    reg = load_reg()
    repo = repo_root(reg, args.root)
    # 产物落点：--workspace 指定的项目根，默认仓库根
    root = Path(args.workspace) if args.workspace else repo
    ws_init_only = args.workspace and not (args.list or args.validate or args.plan
                                           or args.use or args.resolve or args.gate)
    ws = workspace_root(root, reg).exists()

    if args.list:
        return cmd_list(reg, repo)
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
        return cmd_gate(reg, repo, args.gate)

    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
