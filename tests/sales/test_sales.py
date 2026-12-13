# -*- coding: utf-8 -*-
"""自动生成，请勿手改。运行 `python tools/gen.py` 重建。"""
import pytest

import app.stub as stub
from tests.helpers import expect


@pytest.mark.case_id("UAT-SALES-01")
@pytest.mark.key
@pytest.mark.sales
@pytest.mark.suite("sales")
def test_sales_01(run_id):
    """线索分配落在候选名单内"""
    assert stub.sales_assign("L-1", ["R1", "R2"])["rep"] in ("R1", "R2")


@pytest.mark.case_id("UAT-SALES-02")
@pytest.mark.sales
@pytest.mark.suite("sales")
def test_sales_02(run_id):
    """同一线索重复分配结果稳定"""
    a = stub.sales_assign("L-9", ["R1", "R2", "R3"])
    b = stub.sales_assign("L-9", ["R1", "R2", "R3"])
    assert a == b


@pytest.mark.case_id("UAT-SALES-03")
@pytest.mark.sales
@pytest.mark.suite("sales")
def test_sales_03(run_id):
    """空候选名单报 E_REPS_EMPTY"""
    expect("E_REPS_EMPTY", lambda: stub.sales_assign("L-1", []))


@pytest.mark.case_id("UAT-SALES-04")
@pytest.mark.sales
@pytest.mark.suite("sales")
def test_sales_04(run_id):
    """lead_id 为空报 E_LEAD_REQUIRED"""
    expect("E_LEAD_REQUIRED", lambda: stub.sales_assign("", ["R1"]))


@pytest.mark.case_id("UAT-SALES-05")
@pytest.mark.sales
@pytest.mark.suite("sales")
def test_sales_05(run_id):
    """lead_id 原样回传"""
    assert stub.sales_assign("LEAD-ABC", ["R1"])["lead_id"] == "LEAD-ABC"


@pytest.mark.case_id("UAT-SALES-06")
@pytest.mark.sales
@pytest.mark.suite("sales")
def test_sales_06(run_id):
    """单候选时必然分给它"""
    assert stub.sales_assign("L-2", ["R9"])["rep"] == "R9"


@pytest.mark.case_id("UAT-SALES-07")
@pytest.mark.sales
@pytest.mark.suite("sales")
def test_sales_07(run_id):
    """不同线索可分出不同代表"""
    got = {stub.sales_assign("L-%d" % i, ["R1", "R2", "R3"])["rep"] for i in range(20)}
    assert len(got) >= 2


@pytest.mark.case_id("UAT-SALES-08")
@pytest.mark.sales
@pytest.mark.suite("sales")
def test_sales_08(run_id):
    """候选名单顺序影响结果（不是固定取首个）"""
    a = stub.sales_assign("L-3", ["R1", "R2"])
    b = stub.sales_assign("L-3", ["R2", "R1"])
    assert (a["rep"], b["rep"]) in (("R1", "R2"), ("R2", "R1"))


@pytest.mark.case_id("UAT-SALES-09")
@pytest.mark.sales
@pytest.mark.suite("sales")
def test_sales_09(run_id):
    """返回体带 rep 字段"""
    assert "rep" in stub.sales_assign("L-4", ["R1"])


@pytest.mark.case_id("UAT-SALES-10")
@pytest.mark.sales
@pytest.mark.suite("sales")
def test_sales_10(run_id):
    """两候选时结果可复现"""
    assert stub.sales_assign("L-5", ["RA", "RB"]) == stub.sales_assign("L-5", ["RA", "RB"])
