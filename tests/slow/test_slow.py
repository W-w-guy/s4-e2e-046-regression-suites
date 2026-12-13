# -*- coding: utf-8 -*-
"""自动生成，请勿手改。运行 `python tools/gen.py` 重建。"""
import pytest

import app.stub as stub
from tests.helpers import expect


@pytest.mark.case_id("UAT-SLOW-01")
@pytest.mark.slow
@pytest.mark.slow
@pytest.mark.suite("slow")
def test_slow_01(run_id):
    """大数据量会员拉取 50 条"""
    assert len(stub.member_pull("ORG-BIG", limit=50)) == 50


@pytest.mark.case_id("UAT-SLOW-02")
@pytest.mark.slow
@pytest.mark.slow
@pytest.mark.suite("slow")
def test_slow_02(run_id):
    """重复拉取 200 次结果稳定"""
    base = stub.member_pull("O", limit=5)
    assert all(stub.member_pull("O", limit=5) == base for _ in range(200))


@pytest.mark.case_id("UAT-SLOW-03")
@pytest.mark.slow
@pytest.mark.slow
@pytest.mark.suite("slow")
def test_slow_03(run_id):
    """全步骤推进走通一遍"""
    done = []
    for s in ("S1", "S2", "S3", "S4"):
        stub.sop_advance(s, tuple(done)); done.append(s)
    assert done == ["S1", "S2", "S3", "S4"]


@pytest.mark.case_id("UAT-SLOW-04")
@pytest.mark.slow
@pytest.mark.slow
@pytest.mark.suite("slow")
def test_slow_04(run_id):
    """100 笔成交全部落账"""
    assert sum(stub.deal_close("D-%d" % i, i + 1)["amount_cents"] for i in range(100)) == 5050


@pytest.mark.case_id("UAT-SLOW-05")
@pytest.mark.slow
@pytest.mark.slow
@pytest.mark.suite("slow")
def test_slow_05(run_id):
    """小程序 3 类事件各 30 次"""
    assert sum(1 for i in range(30) for e in ("view", "share", "apply") if stub.mini_callback({"event": e, "member_id": "M%d" % i})["ack"]) == 90


@pytest.mark.case_id("UAT-SLOW-06")
@pytest.mark.slow
@pytest.mark.slow
@pytest.mark.suite("slow")
def test_slow_06(run_id):
    """50 条线索分配覆盖全部代表"""
    reps = ["R1", "R2", "R3", "R4"]
    got = {stub.sales_assign("L-%d" % i, reps)["rep"] for i in range(200)}
    assert got == set(reps)


@pytest.mark.case_id("UAT-SLOW-07")
@pytest.mark.slow
@pytest.mark.slow
@pytest.mark.suite("slow")
def test_slow_07(run_id):
    """链式 5 步循环 20 轮"""
    assert all(stub.chain_probe(s)["seq"] == s for _ in range(20) for s in range(1, 6))


@pytest.mark.case_id("UAT-SLOW-08")
@pytest.mark.slow
@pytest.mark.slow
@pytest.mark.suite("slow")
def test_slow_08(run_id):
    """错误路径 12 个码全部触发"""
    hits = []
    for fn, c in [
        (lambda: stub.member_pull("", 1), "E_ORG_REQUIRED"),
        (lambda: stub.member_pull("O", 0), "E_LIMIT_RANGE"),
        (lambda: stub.sop_advance("S2", ()), "E_STEP_ORDER"),
        (lambda: stub.sop_advance("Z", ()), "E_STEP_UNKNOWN"),
        (lambda: stub.deal_close("", 1), "E_DEAL_REQUIRED"),
        (lambda: stub.deal_close("D", 0), "E_AMOUNT_POSITIVE"),
        (lambda: stub.mini_callback([]), "E_PAYLOAD_TYPE"),
        (lambda: stub.mini_callback({"event": "z"}), "E_EVENT_UNKNOWN"),
        (lambda: stub.mini_callback({"event": "view"}), "E_MEMBER_REQUIRED"),
        (lambda: stub.sales_assign("L", []), "E_REPS_EMPTY"),
        (lambda: stub.sales_assign("", ["R"]), "E_LEAD_REQUIRED"),
        (lambda: stub.chain_probe(9), "E_SEQ_RANGE"),
    ]:
        hits.append(expect(c, fn).code)
    assert hits == ["E_ORG_REQUIRED", "E_LIMIT_RANGE", "E_STEP_ORDER", "E_STEP_UNKNOWN", "E_DEAL_REQUIRED", "E_AMOUNT_POSITIVE", "E_PAYLOAD_TYPE", "E_EVENT_UNKNOWN", "E_MEMBER_REQUIRED", "E_REPS_EMPTY", "E_LEAD_REQUIRED", "E_SEQ_RANGE"]
