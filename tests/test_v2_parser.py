# -*- coding: utf-8 -*-
import pytest
from v2.parser import parse_dsl

MULTI = '''GOAL "travel" TARGET 4000000 KRW HORIZON 12 PRIORITY 2
GOAL "jeonse" TARGET 30000000 KRW HORIZON 36 PRIORITY 1
WEALTH START 5000000 KRW CONTRIB 800000 KRW/month
RISK low'''


def test_multi_goal_parse():
    p = parse_dsl(MULTI)
    assert len(p["goals"]) == 2
    g = {x["label"]: x for x in p["goals"]}
    assert g["travel"]["target"] == 4000000
    assert g["travel"]["horizon_months"] == 12
    assert g["travel"]["priority"] == 2
    assert g["jeonse"]["target"] == 30000000 and g["jeonse"]["priority"] == 1
    assert p["wealth"]["start"] == 5000000 and p["wealth"]["contrib"] == 800000
    assert p["risk"] == "low"
    assert p["expenses"] == [] and p["needs_clarification"] == [] and p["errors"] == []


def test_default_risk_mid_and_contrib_zero():
    p = parse_dsl('GOAL "a" TARGET 1000 KRW HORIZON 6 PRIORITY 1\nWEALTH START 500 KRW')
    assert p["risk"] == "mid" and p["wealth"]["contrib"] == 0


@pytest.mark.parametrize("lv", ["low", "mid", "high"])
def test_risk_levels(lv):
    p = parse_dsl('GOAL "a" TARGET 1000 KRW HORIZON 6 PRIORITY 1\nWEALTH START 500 KRW\nRISK %s' % lv)
    assert p["risk"] == lv


def test_target_question_mark_clarification():
    p = parse_dsl('GOAL "a" TARGET ? KRW HORIZON 6 PRIORITY 1\nWEALTH START 500 KRW')
    assert p["goals"][0]["target"] is None
    assert "goal[0].target" in p["needs_clarification"]


def test_horizon_question_mark():
    p = parse_dsl('GOAL "a" TARGET 1000 KRW HORIZON ? PRIORITY 1\nWEALTH START 500 KRW')
    assert p["goals"][0]["horizon_months"] is None
    assert "goal[0].horizon" in p["needs_clarification"]


def test_missing_wealth_start_clarification():
    p = parse_dsl('GOAL "a" TARGET 1000 KRW HORIZON 6 PRIORITY 1')
    assert p["wealth"]["start"] is None
    assert "wealth.start" in p["needs_clarification"]


def test_expense_relative_due():
    p = parse_dsl('GOAL "a" TARGET 1000 KRW HORIZON 6 PRIORITY 1\nWEALTH START 500 KRW\n'
                  'EXPENSE "rent" 300000 KRW DUE +3 months')
    e = p["expenses"][0]
    assert e["label"] == "rent" and e["amount"] == 300000 and e["due_months"] == 3.0


def test_expense_iso_due():
    p = parse_dsl('GOAL "a" TARGET 1000 KRW HORIZON 6 PRIORITY 1\nWEALTH START 500 KRW\n'
                  'EXPENSE "x" 100 KRW DUE 2026-09-01')
    assert 2.4 < p["expenses"][0]["due_months"] < 2.9


def test_whitespace_and_case_tolerant():
    p = parse_dsl('  goal "a" TARGET 1000 KRW HORIZON 6 PRIORITY 1 \n\n  wealth start 500 KRW  ')
    assert p["goals"][0]["label"] == "a" and p["wealth"]["start"] == 500


def test_unknown_line_records_error():
    p = parse_dsl('GOAL "a" TARGET 1000 KRW HORIZON 6 PRIORITY 1\nWEALTH START 500 KRW\nFOO bar baz')
    assert p["errors"]


def test_risk_question_mark_defaults_mid_no_error():
    # RISK는 선택 -> '?'면 에러 없이 기본값 mid (실제 Gemma 'RISK ?' 사례)
    p = parse_dsl('GOAL "a" TARGET 20000000 KRW HORIZON 6 PRIORITY 1\n'
                  'WEALTH START 2000000 KRW\nRISK ?')
    assert p["risk"] == "mid"
    assert p["errors"] == []
    assert "risk" not in " ".join(p["needs_clarification"])  # 선택항목이라 clarification도 아님


def test_risk_invalid_defaults_mid_no_error():
    p = parse_dsl('GOAL "a" TARGET 1000 KRW HORIZON 6 PRIORITY 1\nWEALTH START 500 KRW\nRISK hihg')
    assert p["risk"] == "mid" and p["errors"] == []
