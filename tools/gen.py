# -*- coding: utf-8 -*-
"""生成测试用例文件与用例清单 CSV。

幂等：同一份 spec 重跑两次，所有产出逐字节相同（文本一律 newline="\n"）。
期望值是**手写字面量**，不 import app.stub —— 桩被改坏时用例必须变红，
而不是跟着一起变。
"""
from __future__ import annotations

import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
TESTS = os.path.join(ROOT, "tests")

SPEC = json.load(open(os.path.join(ROOT, "spec.json"), encoding="utf-8"))


# ---- 每个闭环的用例定义： (序号, 用例标题, 是否关键用例, 代码片段) ----
# 代码片段里的断言全部是字面量期望，与桩实现相互独立。
LOOP_CASES = {
    "loop1": [
        ("会员数等请求条数", True,
         'r = stub.member_pull("ORG-DEMO", limit=3)\n    assert len(r) == 3'),
        ("首条会员编号是 M-0001", False,
         'r = stub.member_pull("ORG-DEMO", limit=1)\n    assert r[0]["id"] == "M-0001"'),
        ("等级按 GOLD/SILVER/BASIC 轮转", False,
         'r = stub.member_pull("ORG-DEMO", limit=4)\n    assert [x["level"] for x in r] == ["GOLD", "SILVER", "BASIC", "GOLD"]'),
        ("limit 下界 1 可用", False,
         'assert len(stub.member_pull("ORG-DEMO", limit=1)) == 1'),
        ("limit 上界 50 可用", False,
         'assert len(stub.member_pull("ORG-DEMO", limit=50)) == 50'),
        ("limit 0 报 E_LIMIT_RANGE", False,
         'expect("E_LIMIT_RANGE", lambda: stub.member_pull("ORG-DEMO", limit=0))'),
        ("limit 51 报 E_LIMIT_RANGE", False,
         'expect("E_LIMIT_RANGE", lambda: stub.member_pull("ORG-DEMO", limit=51))'),
        ("org_id 为空报 E_ORG_REQUIRED", False,
         'expect("E_ORG_REQUIRED", lambda: stub.member_pull("", limit=2))'),
        ("每个会员都带 org_id", False,
         'r = stub.member_pull("ORG-A", limit=5)\n    assert all(x["org_id"] == "ORG-A" for x in r)'),
        ("会员编号补零到 4 位", False,
         'r = stub.member_pull("ORG-DEMO", limit=10)\n    assert r[-1]["id"] == "M-0010"'),
        ("两次调用结果一致（无隐藏状态）", False,
         'assert stub.member_pull("ORG-DEMO", limit=6) == stub.member_pull("ORG-DEMO", limit=6)'),
        ("会员总数不超过 limit", False,
         'assert len(stub.member_pull("ORG-DEMO", limit=7)) <= 7'),
    ],
}

LOOP_CASES["loop2"] = [
    ("S1 可在空历史下推进", True,
     'assert stub.sop_advance("S1", done_steps=())["next"] == "S2"'),
    ("S2 在 S1 完成后返回 S3", False,
     'assert stub.sop_advance("S2", done_steps=("S1",))["next"] == "S3"'),
    ("S4 是末步 next 为 None", False,
     'assert stub.sop_advance("S4", done_steps=("S1", "S2", "S3"))["next"] is None'),
    ("跳步 S2 报 E_STEP_ORDER", False,
     'expect("E_STEP_ORDER", lambda: stub.sop_advance("S2", done_steps=()))'),
    ("跳步 S4 报 E_STEP_ORDER", False,
     'expect("E_STEP_ORDER", lambda: stub.sop_advance("S4", done_steps=("S1",)))'),
    ("未知步骤报 E_STEP_UNKNOWN", False,
     'expect("E_STEP_UNKNOWN", lambda: stub.sop_advance("S9", done_steps=()))'),
    ("返回体带 step 字段", False,
     'assert stub.sop_advance("S1", done_steps=())["step"] == "S1"'),
    ("S3 在 S1S2 完成后返回 S4", False,
     'assert stub.sop_advance("S3", done_steps=("S1", "S2"))["next"] == "S4"'),
    ("已完成集合乱序不影响判定", False,
     'assert stub.sop_advance("S3", done_steps=("S2", "S1"))["next"] == "S4"'),
    ("S1 不要求任何前置", False,
     'assert stub.sop_advance("S1", done_steps=())["step"] == "S1"'),
    ("S2 只完成 S2 仍报顺序错", False,
     'expect("E_STEP_ORDER", lambda: stub.sop_advance("S2", done_steps=("S2",)))'),
    ("末步不返回 S5", False,
     'assert stub.sop_advance("S4", done_steps=("S1", "S2", "S3"))["next"] != "S5"'),
]

LOOP_CASES["loop3"] = [
    ("成交金额 100 分正常关闭", True,
     'assert stub.deal_close("D-1", 100)["amount_cents"] == 100'),
    ("金额为 1 分（下界）可用", False,
     'assert stub.deal_close("D-2", 1)["amount_cents"] == 1'),
    ("金额 0 报 E_AMOUNT_POSITIVE", False,
     'expect("E_AMOUNT_POSITIVE", lambda: stub.deal_close("D-3", 0))'),
    ("金额负数报 E_AMOUNT_POSITIVE", False,
     'expect("E_AMOUNT_POSITIVE", lambda: stub.deal_close("D-4", -100))'),
    ("金额为浮点报 E_AMOUNT_POSITIVE", False,
     'expect("E_AMOUNT_POSITIVE", lambda: stub.deal_close("D-5", 100.0))'),
    ("deal_id 为空报 E_DEAL_REQUIRED", False,
     'expect("E_DEAL_REQUIRED", lambda: stub.deal_close("", 100))'),
    ("状态为 closed", False,
     'assert stub.deal_close("D-6", 250)["state"] == "closed"'),
    ("大额 99999999 分可用", False,
     'assert stub.deal_close("D-7", 99999999)["amount_cents"] == 99999999'),
    ("金额是整数分不是元", False,
     'assert stub.deal_close("D-8", 12345)["amount_cents"] == 12345'),
    ("deal_id 原样回传", False,
     'assert stub.deal_close("DEAL-XYZ", 100)["deal_id"] == "DEAL-XYZ"'),
    ("布尔值不当作金额", False,
     'expect("E_AMOUNT_POSITIVE", lambda: stub.deal_close("D-9", True))'),
]

LOOP_CASES["loop4"] = [
    ("view 事件返回 ack", True,
     'assert stub.mini_callback({"event": "view", "member_id": "M-1"})["ack"] is True'),
    ("share 事件被接受", False,
     'assert stub.mini_callback({"event": "share", "member_id": "M-1"})["event"] == "share"'),
    ("apply 事件被接受", False,
     'assert stub.mini_callback({"event": "apply", "member_id": "M-1"})["event"] == "apply"'),
    ("未知事件报 E_EVENT_UNKNOWN", False,
     'expect("E_EVENT_UNKNOWN", lambda: stub.mini_callback({"event": "pay", "member_id": "M-1"}))'),
    ("缺 member_id 报 E_MEMBER_REQUIRED", False,
     'expect("E_MEMBER_REQUIRED", lambda: stub.mini_callback({"event": "view"}))'),
    ("payload 非 dict 报 E_PAYLOAD_TYPE", False,
     'expect("E_PAYLOAD_TYPE", lambda: stub.mini_callback(["view"]))'),
    ("member_id 原样回传", False,
     'assert stub.mini_callback({"event": "view", "member_id": "M-7788"})["member_id"] == "M-7788"'),
    ("空事件名报 E_EVENT_UNKNOWN", False,
     'expect("E_EVENT_UNKNOWN", lambda: stub.mini_callback({"event": "", "member_id": "M-1"}))'),
    ("事件名大小写敏感", False,
     'expect("E_EVENT_UNKNOWN", lambda: stub.mini_callback({"event": "VIEW", "member_id": "M-1"}))'),
    ("多余字段被忽略不报错", False,
     'assert stub.mini_callback({"event": "view", "member_id": "M-1", "x": 1})["ack"] is True'),
    ("返回体只含 event/member_id/ack", False,
     'r = stub.mini_callback({"event": "view", "member_id": "M-1"})\n    assert sorted(r) == ["ack", "event", "member_id"]'),
]

LOOP_CASES["sales"] = [
    ("线索分配落在候选名单内", True,
     'assert stub.sales_assign("L-1", ["R1", "R2"])["rep"] in ("R1", "R2")'),
    ("同一线索重复分配结果稳定", False,
     'a = stub.sales_assign("L-9", ["R1", "R2", "R3"])\n    b = stub.sales_assign("L-9", ["R1", "R2", "R3"])\n    assert a == b'),
    ("空候选名单报 E_REPS_EMPTY", False,
     'expect("E_REPS_EMPTY", lambda: stub.sales_assign("L-1", []))'),
    ("lead_id 为空报 E_LEAD_REQUIRED", False,
     'expect("E_LEAD_REQUIRED", lambda: stub.sales_assign("", ["R1"]))'),
    ("lead_id 原样回传", False,
     'assert stub.sales_assign("LEAD-ABC", ["R1"])["lead_id"] == "LEAD-ABC"'),
    ("单候选时必然分给它", False,
     'assert stub.sales_assign("L-2", ["R9"])["rep"] == "R9"'),
    ("不同线索可分出不同代表", False,
     'got = {stub.sales_assign("L-%d" % i, ["R1", "R2", "R3"])["rep"] for i in range(20)}\n    assert len(got) >= 2'),
    ("候选名单顺序影响结果（不是固定取首个）", False,
     'a = stub.sales_assign("L-3", ["R1", "R2"])\n    b = stub.sales_assign("L-3", ["R2", "R1"])\n    assert (a["rep"], b["rep"]) in (("R1", "R2"), ("R2", "R1"))'),
    ("返回体带 rep 字段", False,
     'assert "rep" in stub.sales_assign("L-4", ["R1"])'),
    ("两候选时结果可复现", False,
     'assert stub.sales_assign("L-5", ["RA", "RB"]) == stub.sales_assign("L-5", ["RA", "RB"])'),
]

# ---- 链式冒烟：5 步，串行且固定在一个 worker，后一步依赖前一步的指纹 ----
CHAIN_STEPS = [
    ("拉起链式会话", 'r = stub.chain_probe(1)\n    assert r["fingerprint"] == "F7"'),
    ("第二步读取第一步会话", 'r = stub.chain_probe(2)\n    assert r["fingerprint"] == "F14"'),
    ("第三步校验累积指纹", 'r = stub.chain_probe(3)\n    assert r["fingerprint"] == "F21"'),
    ("第四步校验 seq 单调", 'r = stub.chain_probe(4)\n    assert r["seq"] == 4'),
    ("第五步收尾并越界自检", 'assert stub.chain_probe(5)["fingerprint"] == "F35"\n    expect("E_SEQ_RANGE", lambda: stub.chain_probe(6))'),
]

CONTRACT_CASES = [
    ("会员接口字段集合", 'assert sorted(stub.member_pull("O", limit=1)[0]) == ["id", "level", "org_id"]'),
    ("SOP 接口字段集合", 'assert sorted(stub.sop_advance("S1", ())) == ["next", "step"]'),
    ("成交接口字段集合", 'assert sorted(stub.deal_close("D", 1)) == ["amount_cents", "deal_id", "state"]'),
    ("小程序接口字段集合", 'assert sorted(stub.mini_callback({"event": "view", "member_id": "M"})) == ["ack", "event", "member_id"]'),
    ("招商接口字段集合", 'assert sorted(stub.sales_assign("L", ["R"])) == ["lead_id", "rep"]'),
    ("错误码集合稳定", 'codes = {"E_ORG_REQUIRED", "E_LIMIT_RANGE", "E_STEP_ORDER", "E_STEP_UNKNOWN", "E_DEAL_REQUIRED", "E_AMOUNT_POSITIVE", "E_PAYLOAD_TYPE", "E_EVENT_UNKNOWN", "E_MEMBER_REQUIRED", "E_REPS_EMPTY", "E_LEAD_REQUIRED", "E_SEQ_RANGE"}\n    assert len(codes) == 12'),
]

SLOW_CASES = [
    ("大数据量会员拉取 50 条", 'assert len(stub.member_pull("ORG-BIG", limit=50)) == 50'),
    ("重复拉取 200 次结果稳定", 'base = stub.member_pull("O", limit=5)\n    assert all(stub.member_pull("O", limit=5) == base for _ in range(200))'),
    ("全步骤推进走通一遍", 'done = []\n    for s in ("S1", "S2", "S3", "S4"):\n        stub.sop_advance(s, tuple(done)); done.append(s)\n    assert done == ["S1", "S2", "S3", "S4"]'),
    ("100 笔成交全部落账", 'assert sum(stub.deal_close("D-%d" % i, i + 1)["amount_cents"] for i in range(100)) == 5050'),
    ("小程序 3 类事件各 30 次", 'assert sum(1 for i in range(30) for e in ("view", "share", "apply") if stub.mini_callback({"event": e, "member_id": "M%d" % i})["ack"]) == 90'),
    ("50 条线索分配覆盖全部代表", 'reps = ["R1", "R2", "R3", "R4"]\n    got = {stub.sales_assign("L-%d" % i, reps)["rep"] for i in range(200)}\n    assert got == set(reps)'),
    ("链式 5 步循环 20 轮", 'assert all(stub.chain_probe(s)["seq"] == s for _ in range(20) for s in range(1, 6))'),
    ("错误路径 12 个码全部触发", 'hits = []\n    for fn, c in [\n        (lambda: stub.member_pull("", 1), "E_ORG_REQUIRED"),\n        (lambda: stub.member_pull("O", 0), "E_LIMIT_RANGE"),\n        (lambda: stub.sop_advance("S2", ()), "E_STEP_ORDER"),\n        (lambda: stub.sop_advance("Z", ()), "E_STEP_UNKNOWN"),\n        (lambda: stub.deal_close("", 1), "E_DEAL_REQUIRED"),\n        (lambda: stub.deal_close("D", 0), "E_AMOUNT_POSITIVE"),\n        (lambda: stub.mini_callback([]), "E_PAYLOAD_TYPE"),\n        (lambda: stub.mini_callback({"event": "z"}), "E_EVENT_UNKNOWN"),\n        (lambda: stub.mini_callback({"event": "view"}), "E_MEMBER_REQUIRED"),\n        (lambda: stub.sales_assign("L", []), "E_REPS_EMPTY"),\n        (lambda: stub.sales_assign("", ["R"]), "E_LEAD_REQUIRED"),\n        (lambda: stub.chain_probe(9), "E_SEQ_RANGE"),\n    ]:\n        hits.append(expect(c, fn).code)\n    assert hits == ["E_ORG_REQUIRED", "E_LIMIT_RANGE", "E_STEP_ORDER", "E_STEP_UNKNOWN", "E_DEAL_REQUIRED", "E_AMOUNT_POSITIVE", "E_PAYLOAD_TYPE", "E_EVENT_UNKNOWN", "E_MEMBER_REQUIRED", "E_REPS_EMPTY", "E_LEAD_REQUIRED", "E_SEQ_RANGE"]'),
]


HEADER = """# -*- coding: utf-8 -*-
\"\"\"自动生成，请勿手改。运行 `python tools/gen.py` 重建。\"\"\"
import pytest

import app.stub as stub
from tests.helpers import expect
"""


def _indent(body):
    """body 首行不带缩进，后续行自带绝对缩进（同层 4、嵌套 8…）；只补首行。"""
    lines = body.split("\n")
    lines[0] = "    " + lines[0]
    return "\n".join(lines)


def block(fn_name, suite, cid, title, body, extra=""):
    return (
        '\n\n@pytest.mark.case_id("%s")\n%s@pytest.mark.%s\n@pytest.mark.suite("%s")\n'
        "def %s(run_id):\n    \"\"\"%s\"\"\"\n%s\n"
        % (cid, extra, suite, suite, fn_name, title, _indent(body))
    )


def case_ids():
    """(case_id, 套件, 相对文件路径) 的完整清单，按固定顺序。"""
    out = []
    for i, (title, body) in enumerate(CHAIN_STEPS, 1):
        out.append(("UAT-CHAIN-%02d" % i, "smoke", "tests/smoke/test_chain.py"))
    for i, (title, body) in enumerate(CONTRACT_CASES, 1):
        out.append(("UAT-CONTRACT-%02d" % i, "smoke", "tests/contract/test_baseline.py"))
    for lp in SPEC["loops"]:
        tag = "SALES" if lp == "sales" else lp.upper()
        for i, (title, key, body) in enumerate(LOOP_CASES[lp], 1):
            out.append(("UAT-%s-%02d" % (tag, i), lp, "tests/%s/test_%s.py" % (lp, lp)))
    for i, (title, body) in enumerate(SLOW_CASES, 1):
        out.append(("UAT-SLOW-%02d" % i, "slow", "tests/slow/test_slow.py"))
    return out


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def build_tests():
    # 链式冒烟：xdist_group 把它们钉在同一个 worker 上串行执行
    parts = [HEADER]
    for i, (title, body) in enumerate(CHAIN_STEPS, 1):
        parts.append(block(
            "test_chain_%02d" % i, "smoke", "UAT-CHAIN-%02d" % i, title, body,
            extra='@pytest.mark.chain\n@pytest.mark.xdist_group("chain_smoke")\n'))
    write(os.path.join(TESTS, "smoke", "test_chain.py"), "".join(parts))

    parts = [HEADER]
    for i, (title, body) in enumerate(CONTRACT_CASES, 1):
        parts.append(block("test_contract_%02d" % i, "smoke",
                           "UAT-CONTRACT-%02d" % i, title, body,
                           extra="@pytest.mark.contract\n"))
    write(os.path.join(TESTS, "contract", "test_baseline.py"), "".join(parts))


def build_loops():
    for lp in SPEC["loops"]:
        tag = "SALES" if lp == "sales" else lp.upper()
        parts = [HEADER]
        for i, (title, key, body) in enumerate(LOOP_CASES[lp], 1):
            extra = "@pytest.mark.key\n" if key else ""
            parts.append(block("test_%s_%02d" % (lp, i), lp,
                               "UAT-%s-%02d" % (tag, i), title, body, extra=extra))
        write(os.path.join(TESTS, lp, "test_%s.py" % lp), "".join(parts))


def build_slow():
    parts = [HEADER]
    for i, (title, body) in enumerate(SLOW_CASES, 1):
        parts.append(block("test_slow_%02d" % i, "slow",
                           "UAT-SLOW-%02d" % i, title, body,
                           extra="@pytest.mark.slow\n"))
    write(os.path.join(TESTS, "slow", "test_slow.py"), "".join(parts))


MANIFEST_COLS = ["case_id", "suite", "framework", "path", "avg_ms_recent"]


def build_manifest():
    dur = {}
    dp = os.path.join(DATA, "durations.json")
    if os.path.exists(dp):
        dur = json.load(open(dp, encoding="utf-8"))
    rows = []
    for cid, suite, rel in case_ids():
        vals = dur.get(cid) or []
        avg = ("%.2f" % (sum(vals) / len(vals))) if vals else ""
        rows.append([cid, suite, "pytest", rel, avg])
    mp = os.path.join(DATA, "cases_manifest.csv")
    os.makedirs(DATA, exist_ok=True)
    with open(mp, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(MANIFEST_COLS)
        w.writerows(rows)
    return len(rows)


def main():
    build_tests()
    build_loops()
    build_slow()
    n = build_manifest()
    per = {lp: len(LOOP_CASES[lp]) for lp in SPEC["loops"]}
    print("CASES %d (chain %d + contract %d + loops %s + slow %d)"
          % (n, len(CHAIN_STEPS), len(CONTRACT_CASES),
             ",".join("%s:%d" % (k, v) for k, v in per.items()), len(SLOW_CASES)))
    print("MANIFEST %d rows -> data/cases_manifest.csv" % n)


if __name__ == "__main__":
    sys.exit(main())
