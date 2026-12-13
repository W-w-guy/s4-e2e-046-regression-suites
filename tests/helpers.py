# -*- coding: utf-8 -*-
"""用例共用的断言辅助。"""
import app.stub as stub


def expect(code, fn):
    """断言调用抛出 StubError 且错误码等于 code，返回该异常供进一步断言。"""
    try:
        fn()
    except stub.StubError as e:
        assert e.code == code, "期望错误码 %s，实际 %s" % (code, e.code)
        return e
    raise AssertionError("期望抛出 %s，实际没有抛异常" % code)
