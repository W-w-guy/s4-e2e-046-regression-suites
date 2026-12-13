# -*- coding: utf-8 -*-
"""自动生成，请勿手改。运行 `python tools/gen.py` 重建。"""
import pytest

import app.stub as stub
from tests.helpers import expect


@pytest.mark.case_id("UAT-LOOP4-01")
@pytest.mark.key
@pytest.mark.loop4
@pytest.mark.suite("loop4")
def test_loop4_01(run_id):
    """view 事件返回 ack"""
    assert stub.mini_callback({"event": "view", "member_id": "M-1"})["ack"] is True


@pytest.mark.case_id("UAT-LOOP4-02")
@pytest.mark.loop4
@pytest.mark.suite("loop4")
def test_loop4_02(run_id):
    """share 事件被接受"""
    assert stub.mini_callback({"event": "share", "member_id": "M-1"})["event"] == "share"


@pytest.mark.case_id("UAT-LOOP4-03")
@pytest.mark.loop4
@pytest.mark.suite("loop4")
def test_loop4_03(run_id):
    """apply 事件被接受"""
    assert stub.mini_callback({"event": "apply", "member_id": "M-1"})["event"] == "apply"


@pytest.mark.case_id("UAT-LOOP4-04")
@pytest.mark.loop4
@pytest.mark.suite("loop4")
def test_loop4_04(run_id):
    """未知事件报 E_EVENT_UNKNOWN"""
    expect("E_EVENT_UNKNOWN", lambda: stub.mini_callback({"event": "pay", "member_id": "M-1"}))


@pytest.mark.case_id("UAT-LOOP4-05")
@pytest.mark.loop4
@pytest.mark.suite("loop4")
def test_loop4_05(run_id):
    """缺 member_id 报 E_MEMBER_REQUIRED"""
    expect("E_MEMBER_REQUIRED", lambda: stub.mini_callback({"event": "view"}))


@pytest.mark.case_id("UAT-LOOP4-06")
@pytest.mark.loop4
@pytest.mark.suite("loop4")
def test_loop4_06(run_id):
    """payload 非 dict 报 E_PAYLOAD_TYPE"""
    expect("E_PAYLOAD_TYPE", lambda: stub.mini_callback(["view"]))


@pytest.mark.case_id("UAT-LOOP4-07")
@pytest.mark.loop4
@pytest.mark.suite("loop4")
def test_loop4_07(run_id):
    """member_id 原样回传"""
    assert stub.mini_callback({"event": "view", "member_id": "M-7788"})["member_id"] == "M-7788"


@pytest.mark.case_id("UAT-LOOP4-08")
@pytest.mark.loop4
@pytest.mark.suite("loop4")
def test_loop4_08(run_id):
    """空事件名报 E_EVENT_UNKNOWN"""
    expect("E_EVENT_UNKNOWN", lambda: stub.mini_callback({"event": "", "member_id": "M-1"}))


@pytest.mark.case_id("UAT-LOOP4-09")
@pytest.mark.loop4
@pytest.mark.suite("loop4")
def test_loop4_09(run_id):
    """事件名大小写敏感"""
    expect("E_EVENT_UNKNOWN", lambda: stub.mini_callback({"event": "VIEW", "member_id": "M-1"}))


@pytest.mark.case_id("UAT-LOOP4-10")
@pytest.mark.loop4
@pytest.mark.suite("loop4")
def test_loop4_10(run_id):
    """多余字段被忽略不报错"""
    assert stub.mini_callback({"event": "view", "member_id": "M-1", "x": 1})["ack"] is True


@pytest.mark.case_id("UAT-LOOP4-11")
@pytest.mark.loop4
@pytest.mark.suite("loop4")
def test_loop4_11(run_id):
    """返回体只含 event/member_id/ack"""
    r = stub.mini_callback({"event": "view", "member_id": "M-1"})
    assert sorted(r) == ["ack", "event", "member_id"]
