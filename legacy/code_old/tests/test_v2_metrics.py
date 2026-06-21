# -*- coding: utf-8 -*-
import pytest
from v2 import metrics as M
from v2.parser import parse_dsl


def test_accuracy_and_f1():
    g = ["비현실적", "달성가능", "조건부가능", "비현실적"]
    p = ["달성가능", "달성가능", "조건부가능", "비현실적"]
    assert M.accuracy(g, p) == 0.75
    assert 0 <= M.macro_f1(g, p) <= 1


def test_unsafe_optimism():
    g = ["비현실적", "비현실적", "달성가능"]
    p = ["달성가능", "비현실적", "달성가능"]
    assert M.unsafe_optimism_rate(g, p) == 0.5   # 비현실 2건 중 1건 과낙관


def test_bootstrap_ci_bounds():
    lo, hi = M.bootstrap_ci([1, 1, 0, 1, 1, 0, 1, 1, 1, 0])
    assert 0 <= lo <= hi <= 1


def test_mcnemar():
    r = M.mcnemar([1, 1, 1, 0], [0, 1, 1, 0])
    assert "p_value" in r and r["b_only_A_correct"] == 1


def test_slots_v2_multigoal():
    dsl = ('GOAL "a" TARGET 4000000 KRW HORIZON 12 PRIORITY 2\n'
           'GOAL "b" TARGET 30000000 KRW HORIZON 36 PRIORITY 1\n'
           'WEALTH START 5000000 KRW CONTRIB 800000 KRW/month\nRISK low')
    s = M.slots_of(parse_dsl(dsl))
    assert s["start"] == 5000000 and s["contrib"] == 800000 and s["risk"] == "low"
    assert (1, 30000000, 36.0) in s["goals"] and (2, 4000000, 12.0) in s["goals"]


def test_slot_accuracy_identical_is_one():
    dsl = 'GOAL "a" TARGET 1000 KRW HORIZON 6 PRIORITY 1\nWEALTH START 500 KRW'
    gp = [parse_dsl(dsl)]
    acc, exact = M.slot_accuracy(gp, gp)
    assert exact == 1.0 and all(v == 1.0 for v in acc.values())
