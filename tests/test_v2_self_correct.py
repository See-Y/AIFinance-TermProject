# -*- coding: utf-8 -*-
import pytest
from v2.self_correct import self_correct

VALID = ('GOAL "a" TARGET 1000000 KRW HORIZON 12 PRIORITY 1\n'
         'WEALTH START 500000 KRW CONTRIB 100000 KRW/month')
BAD = ('GOAL "a" TARGET 1000000 KRW HORIZON 240 PRIORITY 1\n'   # horizon out of range (1 error)
       'WEALTH START 500000 KRW')
WORSE = ('GOAL "a" TARGET 0 KRW HORIZON 240 PRIORITY 1\n'        # several errors
         'WEALTH START -5 KRW')
NEED = ('GOAL "a" TARGET ? KRW HORIZON 12 PRIORITY 1\n'          # missing info, not fixable by regen
        'WEALTH START 500000 KRW')


def test_already_valid_no_iters():
    res = self_correct(VALID, regenerate=lambda prev, patches: prev)
    assert res["status"] == "valid" and res["iters"] == 0
    assert res["final_dsl"].strip() == VALID.strip()


def test_fix_after_one_regen():
    calls = []
    def regen(prev, patches):
        calls.append(patches)
        return VALID
    res = self_correct(BAD, regenerate=regen)
    assert res["status"] == "valid" and res["iters"] == 1
    assert len(calls) == 1 and calls[0]   # patches passed and non-empty


def test_never_fixes_exhausts_max3():
    calls = []
    def regen(prev, patches):
        calls.append(1)
        return BAD
    res = self_correct(BAD, regenerate=regen, max_iters=3)
    assert res["status"] == "exhausted" and len(calls) == 3


def test_rollback_keeps_lowest_error_candidate():
    def regen(prev, patches):
        return WORSE   # always worse than BAD
    res = self_correct(BAD, regenerate=regen, max_iters=3)
    assert res["status"] == "exhausted"
    assert res["final_dsl"].strip() == BAD.strip()   # best (fewest errors) retained


def test_regenerate_exception_handled():
    def regen(prev, patches):
        raise RuntimeError("model down")
    res = self_correct(BAD, regenerate=regen, max_iters=3)
    assert res["status"] == "exhausted"
    assert res["final_dsl"].strip() == BAD.strip()


def test_needs_clarification_stops_without_regen():
    calls = []
    def regen(prev, patches):
        calls.append(1)
        return NEED
    res = self_correct(NEED, regenerate=regen)
    assert res["status"] == "needs_clarification"
    assert calls == []   # clarification is not regen-fixable -> no regen call
