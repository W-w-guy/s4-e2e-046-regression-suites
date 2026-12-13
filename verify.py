#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""交付自检：四条 AC 逐条断言，每条带实测数值。

约定
----
* 每条断言行带 [ACn] 锚点，正文四元组的「实际输出原文」直接抄这里的行；
* 期望值一律是**手写字面量**（75 / 4 / 15 分钟…），不 import 被测模块，
  这样实现被改坏时断言会真的变红，而不是跟着一起变；
* 需要改动文件的反证一律在 tempfile 副本里做，交付树只读。
"""
from __future__ import annotations

import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
REPORT = os.path.join(HERE, "report")
OUT = []


def check(tag, name, cond, detail=""):
    OUT.append((tag, name, bool(cond)))
    print("[%s] %s %s %s" % ("PASS" if cond else "FAIL", tag, name, detail))
    return bool(cond)


def run_suite(suite, workers=None, cwd=None, rd=None):
    """跑 run_suite.py，返回 (rc, stdout, 耗时秒)。"""
    cmd = [PY, os.path.join(cwd or HERE, "run_suite.py"), "--suite", suite]
    if workers is not None:
        cmd += ["-n", str(workers)]
    if rd:
        cmd += ["--report-dir", rd]
    t0 = time.time()
    p = subprocess.run(cmd, cwd=cwd or HERE, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    dt = time.time() - t0
    return p.returncode, (p.stdout or "") + (p.stderr or ""), dt


def parse_pass(out):
    m = re.search(r"PASSED (\d+) FAILED (\d+)", out)
    return (int(m.group(1)), int(m.group(2))) if m else (-1, -1)


def ac1():
    """AC1：run_suite.py --suite smoke 在 15 分钟内跑完（附计时日志）。"""
    print("\n--- AC1 冒烟套件 15 分钟内跑完 ---")
    rc, out, dt = run_suite("smoke", workers=4)
    passed, failed = parse_pass(out)
    check("AC1", "smoke 退出码为 0", rc == 0, "实测 rc=%d" % rc)
    check("AC1", "smoke 通过 16 条（链式 5 + 契约 6 + 关键 5）",
          passed == 16 and failed == 0, "实测 passed=%d failed=%d" % (passed, failed))
    check("AC1", "smoke 耗时低于 900 秒（15 分钟）", dt < 900,
          "实测 elapsed=%.2fs budget=900s 占用=%.2f%%" % (dt, dt / 900 * 100))
    log = os.path.join(REPORT, "smoke_chain.log")
    has_log = os.path.exists(log)
    body = open(log, encoding="utf-8").read() if has_log else ""
    m = re.search(r"ELAPSED ([\d.]+)s", body)
    check("AC1", "计时日志落盘且含 ELAPSED 行", bool(m),
          "日志=%s 记录耗时=%ss" % ("report/smoke_chain.log" if has_log else "缺失",
                                m.group(1) if m else "无"))
    return dt


def _collect(cwd):
    """只收集不执行，返回 (rc, 输出)。"""
    cmd = [PY, "-m", "pytest", "--collect-only", "-q", "--no-header",
           "-o", "addopts=", "-p", "no:cacheprovider", "-p", "no:randomly"]
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def ac2():
    """AC2：删除任一用例的 case_id 后，收集阶段报错并指出文件与用例名。"""
    print("\n--- AC2 缺 case_id 时收集阶段报错 ---")
    tmp = tempfile.mkdtemp(prefix="e2e046_ac2_")
    dst = os.path.join(tmp, "x")
    shutil.copytree(HERE, dst, ignore=shutil.ignore_patterns(
        "__pycache__", ".pytest_cache", "report", "*.zip"))
    # 反证：不删时能正常收集（证明下面的失败不是环境本来就坏）
    ok_rc, ok_out = _collect(dst)
    check("AC2", "未删 case_id 时可正常收集", ok_rc == 0, "实测 rc=%d" % ok_rc)

    fp = os.path.join(dst, "tests", "loop3", "test_loop3.py")
    src = open(fp, encoding="utf-8").read()
    new = src.replace('@pytest.mark.case_id("UAT-LOOP3-05")\n', "", 1)
    assert new != src, "锚点未命中：找不到要删的 case_id 行"
    open(fp, "w", encoding="utf-8", newline="\n").write(new)
    rc, out = _collect(dst)
    check("AC2", "删掉 1 处 case_id 后收集失败且退出码为 4", rc == 4,
          "实测 rc=%d（pytest 收集错误固定为 4）" % rc)
    check("AC2", "报错文本指出文件路径", "tests/loop3/test_loop3.py" in out,
          "含 tests/loop3/test_loop3.py=%s" % ("tests/loop3/test_loop3.py" in out))
    check("AC2", "报错文本指出用例名", "test_loop3_05" in out,
          "含 test_loop3_05=%s" % ("test_loop3_05" in out))
    m = re.search(r"ERROR: (\d+) 个用例缺少", out)
    check("AC2", "报错计数恰为 1 个", bool(m) and m.group(1) == "1",
          "实测缺失数=%s" % (m.group(1) if m else "未匹配"))
    print("  （副本留在 %s，未删除）" % tmp)


def ac3():
    """AC3：用例清单 CSV 行数等于收集到的用例数。"""
    print("\n--- AC3 CSV 行数等于收集到的用例数 ---")
    # CSV 是 gen.py 的生成物，先重建一次保证与 data/durations.json 同步（幂等）。
    g = subprocess.run([PY, os.path.join(HERE, "tools", "gen.py")], cwd=HERE,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    check("AC3", "重建用例清单后行数仍为 75（gen 幂等）",
          g.returncode == 0 and "CASES 75" in (g.stdout or ""),
          "gen rc=%d 输出=%s" % (g.returncode,
                              (g.stdout or "").strip().splitlines()[0][:60]
                              if g.stdout.strip() else "空"))
    mp = os.path.join(HERE, "data", "cases_manifest.csv")
    rows = list(csv.DictReader(open(mp, encoding="utf-8")))
    # 独立来源①：CSV 文件本身
    n_csv = len(rows)
    # 独立来源②：pytest 现场收集
    rc, out = _collect(HERE)
    ids = re.findall(r"::(test_[A-Za-z0-9_]+)", out)
    n_collected = len(ids)
    # 独立来源③：CSV 里 case_id 去重后的数量（防重复行充数）
    n_uniq = len({r["case_id"] for r in rows})
    check("AC3", "CSV 数据行数等于 pytest 收集数 75 条",
          n_csv == 75 and n_collected == 75, "实测 CSV=%d 收集=%d" % (n_csv, n_collected))
    check("AC3", "CSV 行数等于收集数（两者直接相等）", n_csv == n_collected,
          "CSV=%d 收集=%d 差=%d" % (n_csv, n_collected, n_csv - n_collected))
    check("AC3", "case_id 无重复（去重后仍为 75）", n_uniq == n_csv,
          "去重后=%d 总行数=%d" % (n_uniq, n_csv))
    cols = list(rows[0].keys()) if rows else []
    want = ["case_id", "suite", "framework", "path", "avg_ms_recent"]
    check("AC3", "CSV 含 5 列 case_id/套件/框架/文件路径/最近平均耗时",
          cols == want, "实测列=%s 期望列=%s"
          % (",".join(str(c) for c in cols), ",".join(want)))
    # 用 .get：列缺失时这里应当是「断言失败」，不能让断言器自己 KeyError 崩掉
    # （崩了只看到 rc=1，说不清哪条规则失效，变异测试会把这种情形记成 WEAK）
    fitted = len([r for r in rows if r.get("avg_ms_recent")])
    check("AC3", "平均耗时列已填充（来自上次运行）", fitted > 0,
          "已填 %d / %d 行" % (fitted, n_csv))


def ac4():
    """AC4：4 个 worker 并发 + pytest-randomly 打乱顺序，连续 3 次通过。"""
    print("\n--- AC4 4 worker 并发 + 随机顺序连续 3 次通过 ---")
    # 先验证「默认 4 worker」：不带 -n 运行时也必须并发 4 个，
    # 否则默认值被改成 1 也不会有任何断言变红（变异 M4 第一版就是这样 MISSED）。
    rc0, out0, dt0 = run_suite("full", workers=None)
    w0 = re.search(r"WORKERS (\d+)", out0)
    check("AC4", "不传 -n 时默认就是 4 个 worker", bool(w0) and w0.group(1) == "4",
          "实测默认 WORKERS=%s（期望 4）" % (w0.group(1) if w0 else "未解析"))

    runs = []
    for i in range(3):
        rc, out, dt = run_suite("full", workers=4)
        passed, failed = parse_pass(out)
        w = re.search(r"WORKERS (\d+)", out)
        r = re.search(r"RUN_IDS (\d+)", out)
        runs.append((i + 1, rc, passed, failed,
                     int(w.group(1)) if w else -1,
                     int(r.group(1)) if r else -1, dt))
    ok = all(x[1] == 0 and x[2] == 75 and x[3] == 0 for x in runs)
    check("AC4", "连续 3 次 full 全部 75/75 通过", ok,
          "逐次 rc/passed/failed=" + " ".join("%d:%d/%d/%d" % (x[0], x[1], x[2], x[3]) for x in runs))
    check("AC4", "每次都有 4 个 worker 参与", all(x[4] == 4 for x in runs),
          "逐次 WORKERS=" + ",".join(str(x[4]) for x in runs))
    check("AC4", "每次 75 条用例各有独立 run_id（不共享执行状态）",
          all(x[5] == 75 for x in runs),
          "逐次 RUN_IDS=" + ",".join(str(x[5]) for x in runs))
    check("AC4", "单次耗时远低于 900 秒", all(x[6] < 900 for x in runs),
          "逐次 elapsed=" + ",".join("%.2fs" % x[6] for x in runs))


def extra():
    """范围类证据（非某条 AC）：七个套件都能独立跑通、顺序确实被随机化。"""
    print("\n--- [范围] 七个套件独立跑通 + 随机化生效 ---")
    want = {"smoke": 16, "loop1": 12, "loop2": 12, "loop3": 11,
            "loop4": 11, "sales": 10, "full": 75}
    got = {}
    for s in want:
        rc, out, _ = run_suite(s, workers=4)
        p_, f_ = parse_pass(out)
        got[s] = (rc, p_)
    bad = [s for s in want if got[s][0] != 0 or got[s][1] != want[s]]
    check("[范围]", "7 个套件全部 rc=0 且条数与预期一致", not bad,
          "实测 " + " ".join("%s=%d/%d" % (s, got[s][1], want[s]) for s in want))
    # 随机化：同一份 full 日志里，nodeid 出现顺序 ≠ 文件字典序
    t = open(os.path.join(REPORT, "full.log"), encoding="utf-8").read()
    order = re.findall(r"(tests/[a-z0-9]+/test_[a-z0-9]+\.py)::", t)
    seen = []
    for x in order:
        if not seen or seen[-1] != x:
            seen.append(x)
    # 判据：把执行序列压成「相邻去重」后，长度 > 文件种类数 —— 说明同一文件
    # 的用例被打散插入到别的文件之间，即顺序不是按文件分组的。
    # （早先写成「首文件不是 contract」，本次首文件恰好就是 contract 而误报，
    #  那不是判据、那是抽样。）
    compressed = [x for i, x in enumerate(order) if i == 0 or x != order[i - 1]]
    n_files = len(set(order))
    check("[范围]", "用例执行顺序按文件交错（pytest-randomly 生效）",
          len(compressed) > n_files,
          "文件种类=%d 相邻去重后段数=%d 首 4 段=%s"
          % (n_files, len(compressed), ",".join(compressed[:4])))


def main():
    t0 = time.time()
    only = os.environ.get("VERIFY_ONLY", "").strip()
    fns = [("ac1", ac1), ("ac2", ac2), ("ac3", ac3), ("ac4", ac4),
           ("extra", extra)]
    for name, fn in fns:
        if only and name not in only.split(","):
            continue
        fn()
    bad = [x for x in OUT if not x[2]]
    print("\nSUMMARY %d/%d PASS  |  FAIL %d  |  总耗时 %.2fs"
          % (len(OUT) - len(bad), len(OUT), len(bad), time.time() - t0))
    for tag, name, _ in bad:
        print("  FAILED %s %s" % (tag, name))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
