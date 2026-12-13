# -*- coding: utf-8 -*-
"""自动生成，请勿手改。运行 `python tools/gen.py` 重建。"""
import pytest

import app.stub as stub
from tests.helpers import expect


@pytest.mark.case_id("UAT-CHAIN-01")
@pytest.mark.chain
@pytest.mark.xdist_group("chain_smoke")
@pytest.mark.smoke
@pytest.mark.suite("smoke")
def test_chain_01(run_id):
    """拉起链式会话"""
    r = stub.chain_probe(1)
    assert r["fingerprint"] == "F7"


@pytest.mark.case_id("UAT-CHAIN-02")
@pytest.mark.chain
@pytest.mark.xdist_group("chain_smoke")
@pytest.mark.smoke
@pytest.mark.suite("smoke")
def test_chain_02(run_id):
    """第二步读取第一步会话"""
    r = stub.chain_probe(2)
    assert r["fingerprint"] == "F14"


@pytest.mark.case_id("UAT-CHAIN-03")
@pytest.mark.chain
@pytest.mark.xdist_group("chain_smoke")
@pytest.mark.smoke
@pytest.mark.suite("smoke")
def test_chain_03(run_id):
    """第三步校验累积指纹"""
    r = stub.chain_probe(3)
    assert r["fingerprint"] == "F21"


@pytest.mark.case_id("UAT-CHAIN-04")
@pytest.mark.chain
@pytest.mark.xdist_group("chain_smoke")
@pytest.mark.smoke
@pytest.mark.suite("smoke")
def test_chain_04(run_id):
    """第四步校验 seq 单调"""
    r = stub.chain_probe(4)
    assert r["seq"] == 4


@pytest.mark.case_id("UAT-CHAIN-05")
@pytest.mark.chain
@pytest.mark.xdist_group("chain_smoke")
@pytest.mark.smoke
@pytest.mark.suite("smoke")
def test_chain_05(run_id):
    """第五步收尾并越界自检"""
    assert stub.chain_probe(5)["fingerprint"] == "F35"
    expect("E_SEQ_RANGE", lambda: stub.chain_probe(6))
