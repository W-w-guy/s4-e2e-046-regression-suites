# -*- coding: utf-8 -*-
"""五个闭环的接口桩。全部虚构数据，纯函数，无 IO，可重复执行。

设计要点：每个接口都有确定的返回值与明确的错误码，用例据此断言，
不依赖任何真实系统或网络。
"""
from __future__ import annotations

LOOPS = ("loop1", "loop2", "loop3", "loop4", "sales")


class StubError(Exception):
    def __init__(self, code, msg=""):
        super().__init__("%s %s" % (code, msg))
        self.code = code


def _need(cond, code):
    if not cond:
        raise StubError(code)


def member_pull(org_id, limit=10):
    """loop1 会员数据：返回会员列表，org_id 必填，limit 1..50。"""
    _need(org_id, "E_ORG_REQUIRED")
    _need(1 <= limit <= 50, "E_LIMIT_RANGE")
    return [{"id": "M-%04d" % i, "org_id": org_id,
             "level": ("GOLD", "SILVER", "BASIC")[(i - 1) % 3]}
            for i in range(1, limit + 1)]


def sop_advance(step_key, done_steps=()):
    """loop2 SOP：按预定顺序推进，跳步报 E_STEP_ORDER。"""
    order = ["S1", "S2", "S3", "S4"]
    _need(step_key in order, "E_STEP_UNKNOWN")
    idx = order.index(step_key)
    _need(all(s in done_steps for s in order[:idx]), "E_STEP_ORDER")
    return {"step": step_key, "next": order[idx + 1] if idx + 1 < len(order) else None}


def deal_close(deal_id, amount_cents):
    """loop3 需求成交：金额必须为正整数分，否则拒绝。"""
    _need(deal_id, "E_DEAL_REQUIRED")
    _need(type(amount_cents) is int and amount_cents > 0, "E_AMOUNT_POSITIVE")
    return {"deal_id": deal_id, "amount_cents": amount_cents, "state": "closed"}


def mini_callback(payload):
    """loop4 小程序回流：payload 必须含 event 与 member_id，事件白名单。"""
    _need(isinstance(payload, dict), "E_PAYLOAD_TYPE")
    _need(payload.get("event") in ("view", "share", "apply"), "E_EVENT_UNKNOWN")
    _need(payload.get("member_id"), "E_MEMBER_REQUIRED")
    return {"event": payload["event"], "member_id": payload["member_id"], "ack": True}


def sales_assign(lead_id, reps):
    """sales 招商：按轮询分配，reps 不能为空。"""
    _need(reps, "E_REPS_EMPTY")
    _need(lead_id, "E_LEAD_REQUIRED")
    return {"lead_id": lead_id, "rep": reps[hash(lead_id) % len(reps)]}


def chain_probe(seq):
    """链式冒烟的一步：seq 从 1 开始，越界报错。返回该步的确定性指纹。"""
    _need(isinstance(seq, int) and 1 <= seq <= 5, "E_SEQ_RANGE")
    return {"seq": seq, "fingerprint": "F%d" % (seq * 7)}
