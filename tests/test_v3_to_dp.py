# -*- coding: utf-8 -*-
"""TDD: 스키마→DP 내림 + 잠금 동작."""
from v3.casegen.to_dp import lower, gold


def _locked_schema(horizon):
    return {"profile": {"age": 28, "monthly_income": [2_000_000]},
            "assets_liquid": {"cash": 1_000_000, "stock": 0, "bond": 0},
            "accounts_locked": [{"product": "future", "tier": "일반", "balance_start": 0,
                                 "contributions": [{"amount": 500_000, "start": 0, "end": 36}]}],
            "cashflows": {"fixed_expenses": [], "fixed_incomes": [], "oneoff": []},
            "goals": [{"label": "g", "target": 44_000_000, "horizon_months": horizon, "priority": 1}],
            "preferred_assets": []}


def _liquid_schema(horizon):
    s = _locked_schema(horizon)
    s["accounts_locked"] = []                      # 같은 50만을 유동으로 유지
    s["profile"]["monthly_income"] = [2_000_000]
    s["cashflows"]["fixed_incomes"] = []           # income 2.0M 전액 유동저축
    return s


def test_maturity_lump_present_at_maturity():
    _, _, bf, _, _ = lower(_locked_schema(40))
    assert bf.get(35, 0) > 0                        # 만기(36) 직전 인덱스에 수령액


def test_lock_penalizes_short_goal():
    # 만기(36) 전 24개월 목표: 잠긴 돈을 못 써 유동보다 불리.
    locked = gold(_locked_schema(24), imax=500)["goals"][0]
    liquid = gold(_liquid_schema(24), imax=500)["goals"][0]
    assert liquid["E_ratio"] >= locked["E_ratio"] - 1e-9
    assert liquid["E_ratio"] > locked["E_ratio"]   # 실제로 더 나음


def test_preferred_stock_only_single_portfolio():
    s = _liquid_schema(36); s["preferred_assets"] = ["stock"]
    W0, contrib, bf, goals, ports = lower(s)
    assert len(ports) == 1 and abs(ports[0][1] - 0.18) < 1e-6
