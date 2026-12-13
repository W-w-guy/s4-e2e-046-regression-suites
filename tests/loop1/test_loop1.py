# -*- coding: utf-8 -*-
"""自动生成，请勿手改。运行 `python tools/gen.py` 重建。"""
import pytest

import app.stub as stub
from tests.helpers import expect


@pytest.mark.case_id("UAT-LOOP1-01")
@pytest.mark.key
@pytest.mark.loop1
@pytest.mark.suite("loop1")
def test_loop1_01(run_id):
    """会员数等请求条数"""
    r = stub.member_pull("ORG-DEMO", limit=3)
    assert len(r) == 3


@pytest.mark.case_id("UAT-LOOP1-02")
@pytest.mark.loop1
@pytest.mark.suite("loop1")
def test_loop1_02(run_id):
    """首条会员编号是 M-0001"""
    r = stub.member_pull("ORG-DEMO", limit=1)
    assert r[0]["id"] == "M-0001"


@pytest.mark.case_id("UAT-LOOP1-03")
@pytest.mark.loop1
@pytest.mark.suite("loop1")
def test_loop1_03(run_id):
    """等级按 GOLD/SILVER/BASIC 轮转"""
    r = stub.member_pull("ORG-DEMO", limit=4)
    assert [x["level"] for x in r] == ["GOLD", "SILVER", "BASIC", "GOLD"]


@pytest.mark.case_id("UAT-LOOP1-04")
@pytest.mark.loop1
@pytest.mark.suite("loop1")
def test_loop1_04(run_id):
    """limit 下界 1 可用"""
    assert len(stub.member_pull("ORG-DEMO", limit=1)) == 1


@pytest.mark.case_id("UAT-LOOP1-05")
@pytest.mark.loop1
@pytest.mark.suite("loop1")
def test_loop1_05(run_id):
    """limit 上界 50 可用"""
    assert len(stub.member_pull("ORG-DEMO", limit=50)) == 50


@pytest.mark.case_id("UAT-LOOP1-06")
@pytest.mark.loop1
@pytest.mark.suite("loop1")
def test_loop1_06(run_id):
    """limit 0 报 E_LIMIT_RANGE"""
    expect("E_LIMIT_RANGE", lambda: stub.member_pull("ORG-DEMO", limit=0))


@pytest.mark.case_id("UAT-LOOP1-07")
@pytest.mark.loop1
@pytest.mark.suite("loop1")
def test_loop1_07(run_id):
    """limit 51 报 E_LIMIT_RANGE"""
    expect("E_LIMIT_RANGE", lambda: stub.member_pull("ORG-DEMO", limit=51))


@pytest.mark.case_id("UAT-LOOP1-08")
@pytest.mark.loop1
@pytest.mark.suite("loop1")
def test_loop1_08(run_id):
    """org_id 为空报 E_ORG_REQUIRED"""
    expect("E_ORG_REQUIRED", lambda: stub.member_pull("", limit=2))


@pytest.mark.case_id("UAT-LOOP1-09")
@pytest.mark.loop1
@pytest.mark.suite("loop1")
def test_loop1_09(run_id):
    """每个会员都带 org_id"""
    r = stub.member_pull("ORG-A", limit=5)
    assert all(x["org_id"] == "ORG-A" for x in r)


@pytest.mark.case_id("UAT-LOOP1-10")
@pytest.mark.loop1
@pytest.mark.suite("loop1")
def test_loop1_10(run_id):
    """会员编号补零到 4 位"""
    r = stub.member_pull("ORG-DEMO", limit=10)
    assert r[-1]["id"] == "M-0010"


@pytest.mark.case_id("UAT-LOOP1-11")
@pytest.mark.loop1
@pytest.mark.suite("loop1")
def test_loop1_11(run_id):
    """两次调用结果一致（无隐藏状态）"""
    assert stub.member_pull("ORG-DEMO", limit=6) == stub.member_pull("ORG-DEMO", limit=6)


@pytest.mark.case_id("UAT-LOOP1-12")
@pytest.mark.loop1
@pytest.mark.suite("loop1")
def test_loop1_12(run_id):
    """会员总数不超过 limit"""
    assert len(stub.member_pull("ORG-DEMO", limit=7)) <= 7
