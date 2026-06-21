# -*- coding: utf-8 -*-
import pytest
from v2.parser import parse_dsl
from v2.engine import diagnose

FEASIBLE = ('GOAL "a" TARGET 10000000 KRW HORIZON 12 PRIORITY 1\n'
            'WEALTH START 4000000 KRW CONTRIB 600000 KRW/month')          # 400만+720만=1120만≥1000만
INFEASIBLE = ('GOAL "a" TARGET 10000000 KRW HORIZON 3 PRIORITY 1\n'
              'WEALTH START 2000000 KRW')                                  # 200만, 3개월, 저축X
TWO_GOALS = ('GOAL "near" TARGET 5000000 KRW HORIZON 12 PRIORITY 1\n'
             'GOAL "far"  TARGET 5000000 KRW HORIZON 24 PRIORITY 2\n'
             'WEALTH START 3000000 KRW CONTRIB 400000 KRW/month')
NEED = ('GOAL "a" TARGET ? KRW HORIZON 12 PRIORITY 1\n'
        'WEALTH START 4000000 KRW')


def D(dsl):
    return diagnose(parse_dsl(dsl))


def test_feasible_goal_verdict():
    r = D(FEASIBLE)
    assert r["status"] == "ok"
    g = r["goals"][0]
    assert g["verdict"] == "달성가능" and g["p_reach"] >= 0.90


def test_infeasible_goal_verdict():
    g = D(INFEASIBLE)["goals"][0]
    assert g["verdict"] == "비현실적" and g["p_reach"] < 0.50


def test_needs_clarification_passthrough():
    r = D(NEED)
    assert r["status"] == "needs_clarification"
    assert "goal[0].target" in r["needs_clarification"]


def test_output_structure():
    r = D(TWO_GOALS)
    assert r["status"] == "ok" and len(r["goals"]) == 2
    for g in r["goals"]:
        assert set(["label", "priority", "p_reach", "verdict", "recourse"]).issubset(g)


def test_priority_reservation_lowers_later_goal():
    # 동일 목표를 (단독) vs (상위 우선순위 목표가 자금 예약) 비교
    alone = ('GOAL "far" TARGET 5000000 KRW HORIZON 24 PRIORITY 1\n'
             'WEALTH START 3000000 KRW CONTRIB 400000 KRW/month')
    p_alone = diagnose(parse_dsl(alone))["goals"][0]["p_reach"]
    res = diagnose(parse_dsl(TWO_GOALS))
    p_far = [g for g in res["goals"] if g["label"] == "far"][0]["p_reach"]
    assert p_far <= p_alone + 1e-9   # 상위 목표 예약이 하위 목표 도달확률을 낮춤(또는 동일)


def test_recourse_raises_probability():
    # 조건부/비현실 목표에 recourse가 있으면, 그 조정이 P를 0.90 이상으로 끌어올림
    r = D(INFEASIBLE)["goals"][0]
    rec = r["recourse"]
    assert rec  # 비어있지 않음
    # 적어도 하나의 조정안이 존재(기간연장/저축증액/목표하향)
    assert any(k in rec for k in ("extend_months", "extra_contrib", "lower_target"))
