#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""统一回归入口：python run_suite.py --suite smoke|loop1|loop2|loop3|loop4|sales|full

设计要点
--------
1. 七种套件各自是一个明确的 pytest 参数集合，不用 marker 表达式猜。
2. xdist 并发默认 4 个 worker，每个 worker 独立 run_id（见 tests/conftest.py）。
3. 链式冒烟固定在单个 worker 上串行：xdist_group 无法在命令行按组串行，
   所以 smoke 套件里只要含 chain 用例就退化为 -n0，用 --forked 之外的方式
   保证顺序——这是刻意的取舍，写进 README 的时间预算一节。
4. 打印计时与每个 worker 的 run_id 去重计数，供 verify 断言。
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
WORKERS_DEFAULT = 4


# 套件 -> 额外 pytest 参数。'chain' 表示含链式冒烟、需要单 worker。
SUITES = {
    "smoke": [],          # 特殊：分两段跑，见 SMOKE_CHAIN / SMOKE_REST
    "loop1": ["-m", "loop1"],
    "loop2": ["-m", "loop2"],
    "loop3": ["-m", "loop3"],
    "loop4": ["-m", "loop4"],
    "sales": ["-m", "sales"],
    "full": [],
}

# smoke 分两段跑：
#   ① 链式冒烟必须串行（单 worker、不打乱），否则跨步骤状态会乱；
#   ② 其余（契约基线 + 每条闭环的 1 条关键用例）可以并发。
# 表达式排除 chain，避免第二段把第一段又跑一遍。
SMOKE_CHAIN = ["tests/smoke"]
# pytest -m 不支持带参数的 marker 语法，所以契约用例单独打 contract 标记，
# 用 plain 名字做表达式。chain 既无 contract 也无 key，不会被重复选中。
SMOKE_REST_EXPR = "contract or key"
SMOKE_REST = ["-m", SMOKE_REST_EXPR]


def _pytest(args, report_dir, name):
    """跑一次 pytest，返回 (rc, 输出文本)。输出同时落盘到 report/。"""
    os.makedirs(report_dir, exist_ok=True)
    log = os.path.join(report_dir, "%s.log" % name)
    # ★ 必须 -v 且清空 addopts：pytest.ini 里有 -q，xdist 下 -q 只打进度点、
    #   不打印 "N passed" 汇总行，按汇总行解析会永远得到 0（假绿）。
    cmd = [sys.executable, "-m", "pytest", "-v", "--no-header",
           "-o", "addopts=", "-p", "no:cacheprovider"] + args
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    dt = time.time() - t0
    out = (proc.stdout or "") + (proc.stderr or "")
    with open(log, "w", encoding="utf-8", newline="\n") as f:
        f.write("CMD %s\nELAPSED %.2fs\nRC %d\n\n%s"
                % (" ".join(cmd[2:]), dt, proc.returncode, out))
    return proc.returncode, out, dt


def _counts(out):
    """从 pytest 汇总行抓通过/失败数。xdist 下汇总行形如 `16 passed in 3.9s`。"""
    passed = len(re.findall(r"\bPASSED\b", out))
    failed = len(re.findall(r"\bFAILED\b", out)) - len(re.findall(r"short test summary", out))
    return passed, max(failed, 0)


def _worker_ids(report_dir):
    """统计 run_id 记录里出现过的 worker 与条数，供 AC4 断言并发确实生效。

    每个 worker 写自己的 run_ids.tsv.<worker>，避免并发 append 丢行。
    """
    seen = {}
    for fn in sorted(os.listdir(report_dir)):
        if not fn.startswith("run_ids.tsv."):
            continue
        for ln in open(os.path.join(report_dir, fn), encoding="utf-8"):
            ln = ln.strip()
            if not ln or "\t" not in ln:
                continue
            w, rid = ln.split("\t", 1)
            seen.setdefault(w, set()).add(rid)
    return seen


def _acquire_lock(report_dir):
    """report 目录独占锁：verify 与人工运行同时跑会互相清空 run_ids / durations，
    表现为「75 条用例记到 150 行」，看起来像用例跑了两遍（实测踩过一次）。
    持锁者写 pid，进程已死则视为陈旧锁自动接管。"""
    fp = os.path.join(report_dir, ".run_suite.lock")
    if os.path.exists(fp):
        try:
            pid = int(open(fp, encoding="utf-8").read().strip() or "0")
        except ValueError:
            pid = 0
        alive = False
        if pid:
            try:
                os.kill(pid, 0)
                alive = True
            except Exception:
                alive = False
        if alive:
            return None
    os.makedirs(report_dir, exist_ok=True)
    with open(fp, "w", encoding="utf-8", newline="\n") as f:
        f.write(str(os.getpid()))
    return fp


def _release(fn):
    if fn and os.path.exists(fn):
        os.remove(fn)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", required=True, choices=sorted(SUITES))
    ap.add_argument("-n", "--workers", type=int, default=WORKERS_DEFAULT)
    ap.add_argument("--report-dir", default=os.path.join(HERE, "report"))
    # ★ 默认不写 data/durations.json：那是被 SHA256SUMS 覆盖的交付数据，
    #   每次运行耗时都不同，写进去会让买家跑一遍就校验和不一致。
    #   只有显式 --record-durations 才刷新它（用于更新样例数据后重新打包）。
    ap.add_argument("--record-durations", action="store_true")
    a = ap.parse_args(argv)

    rd = os.path.abspath(a.report_dir)
    os.makedirs(rd, exist_ok=True)
    lock = _acquire_lock(rd)
    if lock is None:
        print("ABORT: report 目录正被另一个 run_suite 使用（见 .run_suite.lock）")
        return 3, 0, 0, 0.0, rd, False
    idlog = os.path.join(rd, "run_ids.tsv")
    for fn in os.listdir(rd):
        if fn.startswith("run_ids.tsv"):
            os.remove(os.path.join(rd, fn))
    os.environ["E2E_RUN_ID_LOG"] = idlog
    durlog = os.path.join(rd, "durations.tsv")
    for fn in os.listdir(rd):
        if fn.startswith("durations.tsv"):
            os.remove(os.path.join(rd, fn))
    os.environ["E2E_DURATION_LOG"] = durlog

    t_all = time.time()
    passed = failed = 0
    print("SUITE %s  workers=%d" % (a.suite, a.workers))
    if a.suite == "smoke":
        # 链式冒烟必须先单 worker 串行跑完，再并发跑其余
        rc1, out1, dt1 = _pytest(["-n", "0", "-p", "no:randomly"] + SMOKE_CHAIN, rd, "smoke_chain")
        rc2, out2, dt2 = _pytest(["-n", str(a.workers)] + SMOKE_REST, rd, "smoke_rest")
        rc = rc1 or rc2
        for o in (out1, out2):
            p_, f_ = _counts(o)
            passed += p_
            failed += f_
        print("  chain  %.2fs rc=%d" % (dt1, rc1))
        print("  rest   %.2fs rc=%d" % (dt2, rc2))
    else:
        rc, out, dt = _pytest(["-n", str(a.workers)] + SUITES[a.suite], rd, a.suite)
        passed, failed = _counts(out)
        print("  %s %.2fs rc=%d" % (a.suite, dt, rc))
    return rc, passed, failed, time.time() - t_all, rd, a.record_durations


def collect_durations(report_dir):
    """把各 worker 的耗时记录合并成 data/durations.json（{case_id: [ms, ...]}）。"""
    import json
    merged = {}
    for fn in sorted(os.listdir(report_dir)):
        if not fn.startswith("durations.tsv."):
            continue
        for ln in open(os.path.join(report_dir, fn), encoding="utf-8"):
            ln = ln.strip()
            if not ln or "\t" not in ln:
                continue
            cid, ms = ln.split("\t", 1)
            merged.setdefault(cid, []).append(round(float(ms), 3))
    dp = os.path.join(HERE, "data", "durations.json")
    with open(dp, "w", encoding="utf-8", newline="\n") as f:
        json.dump({k: merged[k][-5:] for k in sorted(merged)}, f,
                  ensure_ascii=False, indent=1)
        f.write("\n")
    return len(merged)


if __name__ == "__main__":
    rc, passed, failed, total, rdir, rec = main()
    wids = _worker_ids(rdir)
    print("PASSED %d FAILED %d ELAPSED %.2fs" % (passed, failed, total))
    print("WORKERS %d  RUN_IDS %d"
          % (len(wids), sum(len(v) for v in wids.values())))
    for w in sorted(wids):
        print("  worker %-10s run_ids=%d" % (w, len(wids[w])))
    if rec:
        n_dur = collect_durations(rdir)
        print("DURATIONS %d 个用例的耗时已写入 data/durations.json（--record-durations）" % n_dur)
    _release(os.path.join(rdir, ".run_suite.lock"))
    sys.exit(rc)
