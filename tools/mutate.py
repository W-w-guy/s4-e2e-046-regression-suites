# -*- coding: utf-8 -*-
"""变异测试：把实现改坏，断言 verify 必须变红。

三条防假绿纪律
--------------
1. 只在 tempfile 副本里改，交付树只读；跑完比对交付树 sha256 前后一致。
2. 每条变异先断言「文件内容真的变了」，锚点没命中记 INVALID。
3. 跑完必须看到 FAIL 行，只有非零退出码没有 FAIL 记 WEAK。

用法：python tools/mutate.py
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable
sys.path.insert(0, ROOT)
from kitlib.pack import SKIP_DIRS  # noqa: E402

# (编号, 相对路径, 原文整行, 改后整行, 说明, 只跑哪些 AC)
# ★ rel 必须在第 2 位：audit 的 C02 按 (id, rel, old, new, ...) 解析。
# ★ 原文一律抄整行（含缩进）。只改注释、改未被引用的常量都属于无效变异。
MUTATIONS = [
    ("M1", "tests/conftest.py", "    if bad:", "    if False:",
     "去掉收集期 case_id 校验", "ac2"),
    ("M2", "run_suite.py", 'SMOKE_REST_EXPR = "contract or key"',
     'SMOKE_REST_EXPR = "contract"', "smoke 不选关键用例", "ac1"),
    ("M3", "tools/gen.py",
     'MANIFEST_COLS = ["case_id", "suite", "framework", "path", "avg_ms_recent"]',
     'MANIFEST_COLS = ["case_id", "suite", "framework", "path"]', "清单去掉耗时列", "ac3"),
    ("M4", "run_suite.py", "WORKERS_DEFAULT = 4", "WORKERS_DEFAULT = 1",
     "默认 worker 数改 1", "ac4"),
    ("M5", "tests/conftest.py",
     'rid = "%s-%s" % (worker_id, uuid.uuid4().hex[:8])',
     'rid = "%s-fixed" % worker_id', "run_id 固定不变", "ac4"),
    ("M6", "verify.py", "dt < 900,", "dt < 1,", "冒烟预算改 1 秒", "ac1"),
    ("M7", "tools/gen.py", "        w.writerows(rows)",
     "        w.writerows(rows[:-1])", "CSV 少写一行", "ac3"),
    # ★ 2026-12-13 新增：PII 断言的两种失效方向，缺任一条那段断言就是假绿。
    # M8 = 检查器失明（正则永远不命中）→ hits 恒为 0，只有「反证」那条能抓。
    ("M8", "kitlib/pii.py", r'r"[A-Za-z]{2,24}(?![A-Za-z0-9.-])")),',
     r'r"[A-Za-z]{999,}")),', "邮箱正则永不匹配（检查器失明）", "pii"),
    # M9 = 正则过宽 → 把装饰器串误判成邮箱，hits 变 1，主断言能抓。
    ("M9", "kitlib/pii.py", "(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]{2,}@",
     "[A-Za-z0-9._%+-]+@", "邮箱正则放宽到会误报装饰器串", "pii"),
]


def tree_sha(root):
    """交付树快照（排除运行产物），用于证明变异没污染交付树。"""
    h = hashlib.sha256()
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS)
        for fn in sorted(fns):
            fp = os.path.join(dp, fn)
            rel = os.path.relpath(fp, root).replace(os.sep, "/")
            if rel.startswith("report/") or rel.startswith("dist/"):
                continue
            h.update(rel.encode("utf-8"))
            h.update(open(fp, "rb").read())
    return h.hexdigest()


def run_verify(cwd, only):
    env = dict(os.environ)
    env["VERIFY_ONLY"] = only
    p = subprocess.run([PY, "-u", os.path.join(cwd, "verify.py")], cwd=cwd,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=env)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def main():
    before = tree_sha(ROOT)
    print("交付树快照 %s" % before[:16])
    print("（下面每条 CAUGHT 都是我把实现故意改坏、测试正确地变红了；"
          "要看的是 MISSED / INVALID / WEAK）")
    tmp = tempfile.mkdtemp(prefix="e2e046_mut_")
    caught = missed = invalid = weak = 0
    for mid, rel, old, new, desc, only in MUTATIONS:
        dst = os.path.join(tmp, mid)
        shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(
            "__pycache__", ".pytest_cache", "report", "*.zip"))
        fp = os.path.join(dst, rel)
        src = open(fp, encoding="utf-8").read()
        if old not in src:
            print("[INVALID] %s %s 锚点没命中：%s" % (mid, desc, old[:40]))
            invalid += 1
            continue
        open(fp, "w", encoding="utf-8", newline="\n").write(
            src.replace(old, new, 1))
        if open(fp, encoding="utf-8").read() == src:
            print("[INVALID] %s 写入后内容未变" % mid)
            invalid += 1
            continue
        rc, out = run_verify(dst, only)
        reds = [ln for ln in out.splitlines() if ln.startswith("[FAIL]")]
        if rc != 0 and reds:
            caught += 1
            print("[CAUGHT] %s %s -> 测试正确地变红了（%d 条 FAIL，含 %s）"
                  % (mid, desc, len(reds), reds[0][:70]))
        elif rc != 0:
            weak += 1
            print("[WEAK] %s %s rc=%d 但没有 FAIL 行" % (mid, desc, rc))
        else:
            missed += 1
            print("[MISSED] %s %s 改坏了但 verify 仍然全绿" % (mid, desc))
    after = tree_sha(ROOT)
    print("\nMUTATION SUMMARY CAUGHT %d / MISSED %d / INVALID %d / WEAK %d （共 %d 条）"
          % (caught, missed, invalid, weak, len(MUTATIONS)))
    ok_tree = before == after
    print("交付树未被改动：%s（%s）"
          % ("是" if ok_tree else "否",
             before[:16] if ok_tree else before[:8] + "->" + after[:8]))
    return 0 if (missed == 0 and invalid == 0 and weak == 0 and ok_tree) else 1


if __name__ == "__main__":
    sys.exit(main())
