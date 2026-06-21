# -*- coding: utf-8 -*-
"""TDD: 다목표 lexicographic(우선순위=중요도) 순차예약."""
from solver.multigoal import diagnose
from solver.dp import goal_outcome

PORTS = [(0.03, 0.02), (0.05, 0.08), (0.08, 0.18)]


def test_single_goal_matches_dp():
    g = [{"label": "x", "target": 20_000_000, "horizon_months": 36, "priority": 1}]
    r = diagnose(3_000_000, 500_000, g, PORTS, imax=400)["goals"]
    ref = goal_outcome(3_000_000, 36, 20_000_000, PORTS, [500_000.0] * 36, imax=400)
    assert abs(r[0]["E_ratio"] - ref["E_ratio"]) < 1e-6


def test_priority_gets_more_than_lower():
    # 두 목표 동일 기한, 합쳐서 자금초과 → 상위 우선순위가 더 많이 채워짐.
    goals = [
        {"label": "high", "target": 15_000_000, "horizon_months": 36, "priority": 1},
        {"label": "low", "target": 15_000_000, "horizon_months": 36, "priority": 2},
    ]
    r = {g["label"]: g for g in diagnose(2_000_000, 600_000, goals, PORTS, imax=400)["goals"]}
    assert r["high"]["E_ratio"] >= r["low"]["E_ratio"] - 1e-9
    assert r["high"]["P_full"] >= r["low"]["P_full"] - 1e-9


def test_reservation_lowers_secondary():
    # 하위목표는 단독일 때보다 상위 예약 후 더 낮아야.
    goals = [
        {"label": "high", "target": 12_000_000, "horizon_months": 24, "priority": 1},
        {"label": "low", "target": 12_000_000, "horizon_months": 24, "priority": 2},
    ]
    res = {g["label"]: g for g in diagnose(1_000_000, 700_000, goals, PORTS, imax=400)["goals"]}
    solo = goal_outcome(1_000_000, 24, 12_000_000, PORTS, [700_000.0] * 24, imax=400)
    assert res["low"]["E_ratio"] <= solo["E_ratio"] + 1e-9


def test_priority_order_independent_of_input_order():
    goals = [
        {"label": "low", "target": 15_000_000, "horizon_months": 36, "priority": 2},
        {"label": "high", "target": 15_000_000, "horizon_months": 36, "priority": 1},
    ]
    r = {g["label"]: g for g in diagnose(2_000_000, 600_000, goals, PORTS, imax=400)["goals"]}
    assert r["high"]["E_ratio"] >= r["low"]["E_ratio"] - 1e-9
