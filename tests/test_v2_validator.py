# -*- coding: utf-8 -*-
import pytest
from v2.parser import parse_dsl
from v2.validator import validate
from v2 import config as vcfg

VALID = '''GOAL "t" TARGET 4000000 KRW HORIZON 12 PRIORITY 2
GOAL "j" TARGET 30000000 KRW HORIZON 36 PRIORITY 1
WEALTH START 5000000 KRW CONTRIB 800000 KRW/month
RISK low'''


def V(dsl):
    return validate(parse_dsl(dsl))


def test_valid_multi_goal_ok():
    r = V(VALID)
    assert r["ok"] and r["patches"] == []


def test_horizon_out_of_range():
    r = V('GOAL "a" TARGET 1000 KRW HORIZON 240 PRIORITY 1\nWEALTH START 500 KRW')
    assert not r["ok"]
    assert any(p["error_class"] == "RANGE" for p in r["patches"])


def test_zero_target_flagged():
    r = V('GOAL "a" TARGET 0 KRW HORIZON 6 PRIORITY 1\nWEALTH START 500 KRW')
    assert not r["ok"]
    assert any("target" in p["constraint"].lower() or "TARGET" in p["invalid_token"] for p in r["patches"])


def test_negative_start_flagged():
    r = V('GOAL "a" TARGET 1000 KRW HORIZON 6 PRIORITY 1\nWEALTH START -5 KRW')
    assert not r["ok"]
    assert any(p["error_class"] in ("RANGE", "TYPE") for p in r["patches"])


def test_duplicate_priority():
    dsl = ('GOAL "a" TARGET 1000 KRW HORIZON 6 PRIORITY 1\n'
           'GOAL "b" TARGET 1000 KRW HORIZON 6 PRIORITY 1\nWEALTH START 500 KRW')
    r = V(dsl)
    assert not r["ok"]
    assert any("우선순위" in p["constraint"] or "PRIORITY" in p["invalid_token"] for p in r["patches"])


def test_no_goal_flagged():
    r = V('WEALTH START 500 KRW')
    assert not r["ok"]


def test_needs_clarification_propagated_makes_not_ok():
    r = V('GOAL "a" TARGET ? KRW HORIZON 6 PRIORITY 1\nWEALTH START 500 KRW')
    assert not r["ok"]
    assert "goal[0].target" in r["needs_clarification"]


def test_syntax_error_is_patch():
    r = V('GOAL "a" TARGET 1000 KRW HORIZON 6 PRIORITY 1\nWEALTH START 500 KRW\nFOO x')
    assert any(p["error_class"] == "SYNTAX" for p in r["patches"])


def test_contrib_cap(monkeypatch):
    monkeypatch.setattr(vcfg, "CONTRIB_MAX", 700000)
    r = V('GOAL "a" TARGET 1000 KRW HORIZON 6 PRIORITY 1\nWEALTH START 500 KRW CONTRIB 800000 KRW/month')
    assert not r["ok"]
    assert any("CONTRIB" in p["invalid_token"] or "월" in p["constraint"] for p in r["patches"])


def test_patch_has_required_fields():
    r = V('GOAL "a" TARGET 1000 KRW HORIZON 240 PRIORITY 1\nWEALTH START 500 KRW')
    for p in r["patches"]:
        assert set(["error_class", "invalid_token", "constraint", "instruction"]).issubset(p)
