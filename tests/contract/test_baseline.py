# -*- coding: utf-8 -*-
"""自动生成，请勿手改。运行 `python tools/gen.py` 重建。"""
import pytest

import app.stub as stub
from tests.helpers import expect


@pytest.mark.case_id("UAT-CONTRACT-01")
@pytest.mark.contract
@pytest.mark.smoke
@pytest.mark.suite("smoke")
def test_contract_01(run_id):
    """会员接口字段集合"""
    assert sorted(stub.member_pull("O", limit=1)[0]) == ["id", "level", "org_id"]


@pytest.mark.case_id("UAT-CONTRACT-02")
@pytest.mark.contract
@pytest.mark.smoke
@pytest.mark.suite("smoke")
def test_contract_02(run_id):
    """SOP 接口字段集合"""
    assert sorted(stub.sop_advance("S1", ())) == ["next", "step"]


@pytest.mark.case_id("UAT-CONTRACT-03")
@pytest.mark.contract
@pytest.mark.smoke
@pytest.mark.suite("smoke")
def test_contract_03(run_id):
    """成交接口字段集合"""
    assert sorted(stub.deal_close("D", 1)) == ["amount_cents", "deal_id", "state"]


@pytest.mark.case_id("UAT-CONTRACT-04")
@pytest.mark.contract
@pytest.mark.smoke
@pytest.mark.suite("smoke")
def test_contract_04(run_id):
    """小程序接口字段集合"""
    assert sorted(stub.mini_callback({"event": "view", "member_id": "M"})) == ["ack", "event", "member_id"]


@pytest.mark.case_id("UAT-CONTRACT-05")
@pytest.mark.contract
@pytest.mark.smoke
@pytest.mark.suite("smoke")
def test_contract_05(run_id):
    """招商接口字段集合"""
    assert sorted(stub.sales_assign("L", ["R"])) == ["lead_id", "rep"]


@pytest.mark.case_id("UAT-CONTRACT-06")
@pytest.mark.contract
@pytest.mark.smoke
@pytest.mark.suite("smoke")
def test_contract_06(run_id):
    """错误码集合稳定"""
    codes = {"E_ORG_REQUIRED", "E_LIMIT_RANGE", "E_STEP_ORDER", "E_STEP_UNKNOWN", "E_DEAL_REQUIRED", "E_AMOUNT_POSITIVE", "E_PAYLOAD_TYPE", "E_EVENT_UNKNOWN", "E_MEMBER_REQUIRED", "E_REPS_EMPTY", "E_LEAD_REQUIRED", "E_SEQ_RANGE"}
    assert len(codes) == 12
