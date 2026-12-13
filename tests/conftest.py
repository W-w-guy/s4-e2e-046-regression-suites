# -*- coding: utf-8 -*-
"""全局夹具与收集期校验。

AC2 的落点：pytest_collection_modifyitems 里逐条检查 case_id marker，
缺失即 raise pytest.UsageError —— 退出码 4（收集错误），报错文本带
文件路径 + 用例名 + nodeid。
"""
import os
import time
import uuid

import pytest

RUN_LOG = os.environ.get("E2E_RUN_ID_LOG", "")
DUR_LOG = os.environ.get("E2E_DURATION_LOG", "")


def pytest_collection_modifyitems(config, items):
    bad = []
    for it in items:
        m = it.get_closest_marker("case_id")
        if m is None or not (m.args and str(m.args[0]).strip()):
            bad.append(it)
    if bad:
        detail = "; ".join(
            "%s (%s:%s)" % (i.nodeid, i.path, i.name) for i in bad
        )
        raise pytest.UsageError(
            "%d 个用例缺少 case_id marker，必须在用例上声明验收用例编号： %s"
            % (len(bad), detail)
        )


@pytest.fixture(scope="session")
def worker_id():
    """xdist 下每个 worker 一个名字；串行时是 master。"""
    return os.environ.get("PYTEST_XDIST_WORKER", "master")


@pytest.fixture
def run_id(request, worker_id):
    """每条用例独立 run_id；teardown 时把这条用例的真实耗时记进 durations 日志。

    AC3 的「最近平均耗时」列就来自这里，所以它必须是**真实跑出来的**，
    不能是估的：日志按 worker 分文件，由 run_suite.py 汇总成 data/durations.json。
    """
    t0 = time.perf_counter()
    rid = "%s-%s" % (worker_id, uuid.uuid4().hex[:8])
    if RUN_LOG:
        # 每个 worker 写自己的文件：xdist 下多进程 append 同一文件会丢行
        # （实测 75 条只记到 65~70 行），按 worker 分文件后 75/75 稳定。
        with open("%s.%s" % (RUN_LOG, worker_id), "a",
                  encoding="utf-8", newline="\n") as f:
            f.write("%s\t%s\n" % (worker_id, rid))
    yield rid
    dt_ms = (time.perf_counter() - t0) * 1000.0
    if DUR_LOG:
        m = request.node.get_closest_marker("case_id")
        cid = m.args[0] if (m and m.args) else request.node.name
        with open("%s.%s" % (DUR_LOG, worker_id), "a",
                  encoding="utf-8", newline="\n") as f:
            f.write("%s\t%.3f\n" % (cid, dt_ms))
