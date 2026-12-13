#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_start_frames_api auto_retry_failed 测试（失败自动重试兜底，2026-12-13）。

覆盖：
  1. 全部成功 → 不触发重试，done/total 正确
  2. 1 镜失败 → 重试 1 轮命中：seed 偏移 +1000×轮次、wf 深拷贝原样、retry_attempt 登记
  3. 两轮重试（第 1 轮仍败、第 2 轮命中）：seed 偏移 +2000
  4. 重试轮数耗尽仍败 → done 计数如实、退出判定交 main
  5. 台账历史条目不参与重试判定（只看本轮 jobs 键）
  6. --auto-retry 0 等价：main 层不调 auto_retry（此处测 retries=0 直接跳过）
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import gen_start_frames_api as g  # noqa: E402

PASS = 0
FAIL = 0


def ok(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  ok  {name}")
    else:
        FAIL += 1
        print(f"  FAIL {name} {detail}")


def make_job(sid, seed):
    return {"wf": {"8": {"class_type": "KSampler", "inputs": {"seed": seed}},
                   "10": {"class_type": "SaveImage", "inputs": {}}},
            "frame": f"{sid}.png", "seed": seed, "people": 1, "prefix": f"p/{sid}"}


def run_case(calls):
    """monkeypatch submit_and_track：calls 为每轮返回的 entries 更新函数列表。"""
    state = {"round": 0, "seen_jobs": []}

    def fake_submit(job_list, host=None, log_path=None, log=print):
        idx = min(state["round"], len(calls) - 1)
        state["round"] += 1
        state["seen_jobs"].append(dict(job_list))
        return calls[idx](job_list)
    return fake_submit, state


def main():
    log = lambda *a, **k: None  # noqa: E731

    print("== auto_retry_failed ==")

    # 1. 全部成功不触发重试
    orig = g.submit_and_track
    calls = round, state = None, None  # noqa
    fake, state = run_case([lambda jobs: ({k: {**v, "done": True} for k, v in jobs.items()}, 2, 2)])
    g.submit_and_track = fake
    jobs = {"S001": make_job("S001", 43501), "S002": make_job("S002", 43502)}
    entries = {k: {**v, "done": True} for k, v in jobs.items()}
    _, done, total = g.auto_retry_failed(jobs, entries, "http://x", None, retries=2, log=log)
    ok("全成功不重试", state["round"] == 0 and done == 2 and total == 2)
    g.submit_and_track = orig

    # 2. 1 镜失败，重试 1 轮命中（seed +1000、wf 原样、retry_attempt=1）
    def round1(jobs_sub):
        assert set(jobs_sub) == {"S002"}, f"重试只含失败镜，实际 {set(jobs_sub)}"
        return {"S002": {**jobs_sub["S002"], "done": True}}, 1, 1
    fake, state = run_case([round1])
    g.submit_and_track = fake
    jobs = {"S001": make_job("S001", 43501), "S002": make_job("S002", 43502)}
    entries = {"S001": {**jobs["S001"], "done": True},
               "S002": {**jobs["S002"], "done": False, "error": "boom"}}
    _, done, total = g.auto_retry_failed(jobs, entries, "http://x", None, retries=2, log=log)
    rj = state["seen_jobs"][0]["S002"]
    ok("失败镜触发 1 轮重试且 S001 状态保留", state["round"] == 1 and done == 2 and total == 2)
    ok("重试 seed=原 seed+1000×轮次", rj["wf"]["8"]["inputs"]["seed"] == 43502 + 1000,
       str(rj["wf"]["8"]["inputs"]["seed"]))
    ok("重试 wf 深拷贝含 SaveImage", rj["wf"]["10"]["class_type"] == "SaveImage")
    ok("retry_attempt 登记", rj.get("retry_attempt") == 1)
    g.submit_and_track = orig

    # 3. 第 1 轮仍败、第 2 轮命中（seed +2000）
    def r1(jobs_sub):
        return {"S002": {**jobs_sub["S002"], "done": False}}, 0, 1
    def r2(jobs_sub):
        return {"S002": {**jobs_sub["S002"], "done": True}}, 1, 1
    fake, state = run_case([r1, r2])
    g.submit_and_track = fake
    jobs = {"S002": make_job("S002", 43502)}
    entries = {"S002": {**jobs["S002"], "done": False}}
    _, done, total = g.auto_retry_failed(jobs, entries, "http://x", None, retries=2, log=log)
    ok("两轮重试后命中", done == 1 and total == 1)
    ok("第 2 轮 seed=+2000",
       state["seen_jobs"][1]["S002"]["wf"]["8"]["inputs"]["seed"] == 43502 + 2000)
    g.submit_and_track = orig

    # 4. 轮数耗尽仍败
    fake, state = run_case([r1, r1])
    g.submit_and_track = fake
    entries = {"S002": {**jobs["S002"], "done": False}}
    _, done, total = g.auto_retry_failed(jobs, entries, "http://x", None, retries=2, log=log)
    ok("耗尽仍败如实计数", state["round"] == 2 and done == 0 and total == 1)
    g.submit_and_track = orig

    # 5. 台账历史条目不参与本轮判定
    calls_hist = [lambda jobs_sub: ({k: {**v, "done": True} for k, v in jobs_sub.items()}, 1, 1)]
    fake, state = run_case(calls_hist)
    g.submit_and_track = fake
    jobs = {"S003": make_job("S003", 43503)}
    entries = {"S001": {"done": False, "error": "旧台账失败条目"},
               "S003": {**jobs["S003"], "done": True}}
    _, done, total = g.auto_retry_failed(jobs, entries, "http://x", None, retries=2, log=log)
    ok("历史失败条目不计入本轮重试", state["round"] == 0 and done == 1 and total == 1)
    g.submit_and_track = orig

    # 6. retries=0 直接跳过
    fake, state = run_case([r1])
    g.submit_and_track = fake
    job6 = make_job("S002", 43502)
    entries = {"S002": {**job6, "done": False}}
    _, done, total = g.auto_retry_failed({"S002": job6}, entries, "http://x", None, retries=0, log=log)
    ok("retries=0 不重试", state["round"] == 0 and done == 0 and total == 1)
    g.submit_and_track = orig

    print(f"\n结果：PASS {PASS} / FAIL {FAIL}")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
