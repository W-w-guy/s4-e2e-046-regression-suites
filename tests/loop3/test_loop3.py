# -*- coding: utf-8 -*-
"""自动生成，请勿手改。运行 `python tools/gen.py` 重建。"""
import pytest

import app.stub as stub
from tests.helpers import expect


@pytest.mark.case_id("UAT-LOOP3-01")
@pytest.mark.key
@pytest.mark.loop3
@pytest.mark.suite("loop3")
def test_loop3_01(run_id):
    """成交金额 100 分正常关闭"""
    assert stub.deal_close("D-1", 100)["amount_cents"] == 100


@pytest.mark.case_id("UAT-LOOP3-02")
@pytest.mark.loop3
@pytest.mark.suite("loop3")
def test_loop3_02(run_id):
    """金额为 1 分（下界）可用"""
    assert stub.deal_close("D-2", 1)["amount_cents"] == 1


@pytest.mark.case_id("UAT-LOOP3-03")
@pytest.mark.loop3
@pytest.mark.suite("loop3")
def test_loop3_03(run_id):
    """金额 0 报 E_AMOUNT_POSITIVE"""
    expect("E_AMOUNT_POSITIVE", lambda: stub.deal_close("D-3", 0))


@pytest.mark.case_id("UAT-LOOP3-04")
@pytest.mark.loop3
@pytest.mark.suite("loop3")
def test_loop3_04(run_id):
    """金额负数报 E_AMOUNT_POSITIVE"""
    expect("E_AMOUNT_POSITIVE", lambda: stub.deal_close("D-4", -100))


@pytest.mark.case_id("UAT-LOOP3-05")
@pytest.mark.loop3
@pytest.mark.suite("loop3")
def test_loop3_05(run_id):
    """金额为浮点报 E_AMOUNT_POSITIVE"""
    expect("E_AMOUNT_POSITIVE", lambda: stub.deal_close("D-5", 100.0))


@pytest.mark.case_id("UAT-LOOP3-06")
@pytest.mark.loop3
@pytest.mark.suite("loop3")
def test_loop3_06(run_id):
    """deal_id 为空报 E_DEAL_REQUIRED"""
    expect("E_DEAL_REQUIRED", lambda: stub.deal_close("", 100))


@pytest.mark.case_id("UAT-LOOP3-07")
@pytest.mark.loop3
@pytest.mark.suite("loop3")
def test_loop3_07(run_id):
    """状态为 closed"""
    assert stub.deal_close("D-6", 250)["state"] == "closed"


@pytest.mark.case_id("UAT-LOOP3-08")
@pytest.mark.loop3
@pytest.mark.suite("loop3")
def test_loop3_08(run_id):
    """大额 99999999 分可用"""
    assert stub.deal_close("D-7", 99999999)["amount_cents"] == 99999999


@pytest.mark.case_id("UAT-LOOP3-09")
@pytest.mark.loop3
@pytest.mark.suite("loop3")
def test_loop3_09(run_id):
    """金额是整数分不是元"""
    assert stub.deal_close("D-8", 12345)["amount_cents"] == 12345


@pytest.mark.case_id("UAT-LOOP3-10")
@pytest.mark.loop3
@pytest.mark.suite("loop3")
def test_loop3_10(run_id):
    """deal_id 原样回传"""
    assert stub.deal_close("DEAL-XYZ", 100)["deal_id"] == "DEAL-XYZ"


@pytest.mark.case_id("UAT-LOOP3-11")
@pytest.mark.loop3
@pytest.mark.suite("loop3")
def test_loop3_11(run_id):
    """布尔值不当作金额"""
    expect("E_AMOUNT_POSITIVE", lambda: stub.deal_close("D-9", True))
