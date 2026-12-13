# -*- coding: utf-8 -*-
"""自动生成，请勿手改。运行 `python tools/gen.py` 重建。"""
import pytest

import app.stub as stub
from tests.helpers import expect


@pytest.mark.case_id("UAT-LOOP2-01")
@pytest.mark.key
@pytest.mark.loop2
@pytest.mark.suite("loop2")
def test_loop2_01(run_id):
    """S1 可在空历史下推进"""
    assert stub.sop_advance("S1", done_steps=())["next"] == "S2"


@pytest.mark.case_id("UAT-LOOP2-02")
@pytest.mark.loop2
@pytest.mark.suite("loop2")
def test_loop2_02(run_id):
    """S2 在 S1 完成后返回 S3"""
    assert stub.sop_advance("S2", done_steps=("S1",))["next"] == "S3"


@pytest.mark.case_id("UAT-LOOP2-03")
@pytest.mark.loop2
@pytest.mark.suite("loop2")
def test_loop2_03(run_id):
    """S4 是末步 next 为 None"""
    assert stub.sop_advance("S4", done_steps=("S1", "S2", "S3"))["next"] is None


@pytest.mark.case_id("UAT-LOOP2-04")
@pytest.mark.loop2
@pytest.mark.suite("loop2")
def test_loop2_04(run_id):
    """跳步 S2 报 E_STEP_ORDER"""
    expect("E_STEP_ORDER", lambda: stub.sop_advance("S2", done_steps=()))


@pytest.mark.case_id("UAT-LOOP2-05")
@pytest.mark.loop2
@pytest.mark.suite("loop2")
def test_loop2_05(run_id):
    """跳步 S4 报 E_STEP_ORDER"""
    expect("E_STEP_ORDER", lambda: stub.sop_advance("S4", done_steps=("S1",)))


@pytest.mark.case_id("UAT-LOOP2-06")
@pytest.mark.loop2
@pytest.mark.suite("loop2")
def test_loop2_06(run_id):
    """未知步骤报 E_STEP_UNKNOWN"""
    expect("E_STEP_UNKNOWN", lambda: stub.sop_advance("S9", done_steps=()))


@pytest.mark.case_id("UAT-LOOP2-07")
@pytest.mark.loop2
@pytest.mark.suite("loop2")
def test_loop2_07(run_id):
    """返回体带 step 字段"""
    assert stub.sop_advance("S1", done_steps=())["step"] == "S1"


@pytest.mark.case_id("UAT-LOOP2-08")
@pytest.mark.loop2
@pytest.mark.suite("loop2")
def test_loop2_08(run_id):
    """S3 在 S1S2 完成后返回 S4"""
    assert stub.sop_advance("S3", done_steps=("S1", "S2"))["next"] == "S4"


@pytest.mark.case_id("UAT-LOOP2-09")
@pytest.mark.loop2
@pytest.mark.suite("loop2")
def test_loop2_09(run_id):
    """已完成集合乱序不影响判定"""
    assert stub.sop_advance("S3", done_steps=("S2", "S1"))["next"] == "S4"


@pytest.mark.case_id("UAT-LOOP2-10")
@pytest.mark.loop2
@pytest.mark.suite("loop2")
def test_loop2_10(run_id):
    """S1 不要求任何前置"""
    assert stub.sop_advance("S1", done_steps=())["step"] == "S1"


@pytest.mark.case_id("UAT-LOOP2-11")
@pytest.mark.loop2
@pytest.mark.suite("loop2")
def test_loop2_11(run_id):
    """S2 只完成 S2 仍报顺序错"""
    expect("E_STEP_ORDER", lambda: stub.sop_advance("S2", done_steps=("S2",)))


@pytest.mark.case_id("UAT-LOOP2-12")
@pytest.mark.loop2
@pytest.mark.suite("loop2")
def test_loop2_12(run_id):
    """末步不返回 S5"""
    assert stub.sop_advance("S4", done_steps=("S1", "S2", "S3"))["next"] != "S5"
