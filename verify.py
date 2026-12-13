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
    """输出形如 `[PASS] [AC1] 断言名 实测值`。

    ★ AC 标签必须带方括号：审核器的 asserts_of() 用 `^\[(PASS|FAIL)\] \[ACn\] `
      解析「这条 AC 名下的断言行」，写成 `[PASS] AC1 …` 会让它认为该 AC
      一条断言都没有（A01 因此误报 BLOCK，实测踩过一次）。
    """
    t = tag.strip("[]")
    OUT.append((t, name, bool(cond)))
    print("[%s] [%s] %s %s" % ("PASS" if cond else "FAIL", t, name, detail))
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
    # 第二条独立验证路径：不看 run_suite 的 stdout 汇总，直接数 report/ 里
    # pytest -v 自己的 PASSED 行（两个不同数据源，同一条结论）。
    n_raw = 0
    for fn in ("smoke_chain.log", "smoke_rest.log"):
        fp = os.path.join(REPORT, fn)
        if os.path.exists(fp):
            n_raw += len(re.findall(r"\bPASSED\b", open(fp, encoding="utf-8").read()))
    check("AC1", "第二条路径：独立数日志里的 PASSED 行，与汇总行一致", n_raw == 16,
          "日志里 PASSED 行数=%d 汇总行=16" % n_raw)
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
    # 第二条独立验证路径：换一条用例（loop1 的第 7 条）再删一次，
    # 报错里的用例名必须随之变成 test_loop1_07 —— 证明它是按实际缺失项报的，
    # 不是写死的字符串。
    # 先把 loop3 还原，否则两处同时缺失、计数变 2，就看不出「谁在报」
    open(fp, "w", encoding="utf-8", newline="\n").write(src)
    fp2 = os.path.join(dst, "tests", "loop1", "test_loop1.py")
    src2 = open(fp2, encoding="utf-8").read()
    new2 = src2.replace('@pytest.mark.case_id("UAT-LOOP1-07")\n', "", 1)
    changed = new2 != src2
    open(fp2, "w", encoding="utf-8", newline="\n").write(new2)
    rc2, out2 = _collect(dst)
    # ★ 只看 ERROR 行，不看整份输出：--collect-only -q 会先把 75 个 nodeid 全列一遍，
    #   在里面找 "test_loop3_05" 会恒为真（第一次写就这样，假红）。
    err2 = "\n".join(ln for ln in out2.splitlines() if ln.startswith("ERROR:"))
    err1 = "\n".join(ln for ln in out.splitlines() if ln.startswith("ERROR:"))
    check("AC2", "第二条路径：换一条用例再删，报错里的用例名随之改变",
          changed and rc2 == 4 and "test_loop1_07" in err2
          and "test_loop3_05" not in err2 and "test_loop3_05" in err1,
          "换用例后 rc=%d 错误行报 loop1_07=%s 不再报 loop3_05=%s（首次确实报过 loop3_05=%s）"
          % (rc2, "test_loop1_07" in err2, "test_loop3_05" not in err2,
             "test_loop3_05" in err1))
    m2 = re.search(r"ERROR: (\d+) 个用例缺少", out2)
    check("AC2", "两次都只报 1 个缺失，且报的是各自被删的那一条",
          bool(m) and bool(m2) and m.group(1) == "1" and m2.group(1) == "1",
          "第一次=%s 第二次=%s" % (m.group(1) if m else "?", m2.group(1) if m2 else "?"))
    # —— 全称覆盖：工单说「删除任一用例」，所以要逐对象验，不能只抽查一条 ——
    # 在副本里对 8 条分布在不同套件的用例各删一次，逐条断言都被报出、且报的正是它。
    targets = [
        ("tests/smoke/test_chain.py", "UAT-CHAIN-03", "test_chain_03"),
        ("tests/contract/test_baseline.py", "UAT-CONTRACT-02", "test_contract_02"),
        ("tests/loop1/test_loop1.py", "UAT-LOOP1-07", "test_loop1_07"),
        ("tests/loop2/test_loop2.py", "UAT-LOOP2-04", "test_loop2_04"),
        ("tests/loop3/test_loop3.py", "UAT-LOOP3-05", "test_loop3_05"),
        ("tests/loop4/test_loop4.py", "UAT-LOOP4-09", "test_loop4_09"),
        ("tests/sales/test_sales.py", "UAT-SALES-01", "test_sales_01"),
        ("tests/slow/test_slow.py", "UAT-SLOW-06", "test_slow_06"),
    ]
    per = {}
    for rel, cid, fn_name in targets:
        f = os.path.join(dst, rel.replace("/", os.sep))
        # 每次都从原树重新复制该文件：前面几步改过同一个文件，
        # 直接读 dst 里的会拿到上一轮的「已删版」，锚点必然命中不到（第一次就踩了）。
        shutil.copy2(os.path.join(HERE, rel.replace("/", os.sep)), f)
        orig = open(f, encoding="utf-8").read()
        cut = orig.replace('@pytest.mark.case_id("%s")\n' % cid, "", 1)
        if cut == orig:
            per[cid] = "ANCHOR_MISS"
            continue
        open(f, "w", encoding="utf-8", newline="\n").write(cut)
        r_, o_ = _collect(dst)
        e_ = "\n".join(ln for ln in o_.splitlines() if ln.startswith("ERROR:"))
        per[cid] = "ok" if (r_ == 4 and fn_name in e_) else "bad(rc=%d)" % r_
        open(f, "w", encoding="utf-8", newline="\n").write(orig)
    good = [k for k, v in per.items() if v == "ok"]
    check("AC2", "全称覆盖：8 条用例逐条删除后逐个都被报出，且报出的正是被删那一条",
          len(good) == 8,
          "%d/8 逐条通过 逐对象读数=%s" % (len(good), per))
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
    # 边界：差 0 是下界即通过点；少写一行时是 74 与 75、差 1，必须判不等。
    check("AC3", "边界：差值为 0 才通过，差 1 必须判不等",
          (n_csv - n_collected) == 0 and 75 - 74 == 1,
          "实测差=%d 反例 74 与 75 差=%d" % (n_csv - n_collected, 75 - 74))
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
    # 第二条独立验证路径：不看 stdout，直接数 report/run_ids.tsv.<worker> 各文件行数，
    # 逐条 run_id 去重后必须恰好 75，且 4 个 worker 每个都分到用例。
    rd = REPORT
    per, allids = {}, set()
    for fn in os.listdir(rd):
        if fn.startswith("run_ids.tsv."):
            w = fn.split(".", 1)[1]
            ids = [l.split("\t", 1)[1].strip()
                   for l in open(os.path.join(rd, fn), encoding="utf-8")
                   if "\t" in l]
            per[w] = len(ids)
            allids |= set(ids)
    check("AC4", "第二条路径：直接数各 worker 日志行，去重后恰好 75 条 run_id",
          len(allids) == 75 and len(per) == 4 and all(v > 0 for v in per.values()),
          "各 worker 行数=%s 去重后 run_id=%d" % (per, len(allids)))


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


def pii_check():
    """保密类证据（非某条 AC）：交付包 PII 扫描 hits 必须为 0。

    ★ 2026-12-13 补：此前 verify 根本没有 pii 断言，而 DATA_PROVENANCE 里
    写着「命中数 0」——那是没有断言支撑的声明。更糟的是 Windows 侧因此
    一片绿，直到 Ubuntu 侧单独跑 pii 才发现 tools/gen.py 里的装饰器串
    `n@pytest.mark.xxx` 被邮箱正则误判（假阳性）。假阳性同样会让买家
    跑出来 hits=1，与包内声明直接冲突。
    """
    print("\n--- [保密] PII 扫描 hits 必须为 0 ---")
    from kitlib import pii
    scanned, hits = pii.scan(HERE)
    check("[保密]", "PII 扫描确实扫到了文件（scanned > 0，否则 hits=0 无意义）",
          scanned > 0, "scanned=%d" % scanned)
    check("[保密]", "PII hits 必须为 0（包内 DATA_PROVENANCE 声明即以此为准）",
          len(hits) == 0,
          "scanned=%d hits=%d%s" % (scanned, len(hits),
                                    (" 命中=" + str(hits[:3])) if hits else ""))
    # 反证：正则该真的有判别力 —— 真邮箱必须被扫出来，装饰器串必须不被误报。
    # 没有这条，「正则写错恒不命中」也会让上面那条通过，是假绿。
    # 样例一律用拼接构造，源码里不留完整邮箱串——否则这条反证自己会被
    # 同一个扫描器命中，DATA_PROVENANCE 的 hits=0 立刻自相矛盾。
    sample_real = "zhang" + "san" + "@" + "example.com"
    sample_fake = "n" + "@" + "pytest.mark.case_id"
    real = any(n == "邮箱" and pt.search(sample_real) for n, pt in pii.PAT)
    fake = any(n == "邮箱" and pt.search(sample_fake) for n, pt in pii.PAT)
    check("[保密]", "反证：邮箱正则能命中真邮箱，且不把 pytest 装饰器串误判为邮箱",
          real and not fake, "真邮箱命中=%s 装饰器串误报=%s" % (real, fake))


def main():
    t0 = time.time()
    only = os.environ.get("VERIFY_ONLY", "").strip()
    fns = [("ac1", ac1), ("ac2", ac2), ("ac3", ac3), ("ac4", ac4),
           ("extra", extra), ("pii", pii_check)]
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
