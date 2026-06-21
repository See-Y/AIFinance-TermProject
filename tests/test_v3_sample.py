# -*- coding: utf-8 -*-
"""TDD: 시드 → 스키마 무작위 표집."""
import numpy as np
from v3.casegen.sample import sample_schema
from v3.casegen.to_dp import gold
from v2 import youth


def cell(n=2, locked=1, exp=2, pref="none"):
    return {"n_goals": n, "locked": locked, "expenses": exp, "pref": pref}


def test_deterministic_same_seed():
    a = sample_schema(cell(), np.random.default_rng(7))
    b = sample_schema(cell(), np.random.default_rng(7))
    assert a == b


def test_different_seed_differs():
    a = sample_schema(cell(), np.random.default_rng(1))
    b = sample_schema(cell(), np.random.default_rng(2))
    assert a != b


def test_factor_counts_match():
    s = sample_schema(cell(n=3, locked=2, exp=4), np.random.default_rng(1))
    assert len(s["goals"]) == 3
    assert len(s["accounts_locked"]) == 2
    assert len(s["cashflows"]["fixed_expenses"]) == 4


def test_priorities_unique_1_to_n():
    s = sample_schema(cell(n=4), np.random.default_rng(2))
    assert sorted(g["priority"] for g in s["goals"]) == [1, 2, 3, 4]


def test_runs_through_dp_validly():
    for seed in range(6):
        s = sample_schema(cell(n=2, locked=1, exp=2), np.random.default_rng(seed))
        r = gold(s, imax=250)["goals"]
        assert len(r) == 2
        assert all(0.0 <= g["E_ratio"] <= 1.0 and 0.0 <= g["P_full"] <= 1.0 for g in r)


def test_youth_cap_and_tier():
    s = sample_schema(cell(locked=1), np.random.default_rng(3))
    a = s["accounts_locked"][0]
    cap = youth.PRODUCTS[a["product"]]["monthly_cap"]
    assert a["tier"] in ("일반", "우대")
    for seg in a["contributions"]:
        assert 0 < seg["amount"] <= cap
        assert seg["end"] > seg["start"]


def test_preferred_modes():
    assert sample_schema(cell(pref="none"), np.random.default_rng(4))["preferred_assets"] == []
    allp = sample_schema(cell(pref="all"), np.random.default_rng(4))["preferred_assets"]
    assert set(allp) == {"deposit", "bond", "stock"}
    some = sample_schema(cell(pref="some"), np.random.default_rng(4))["preferred_assets"]
    assert 1 <= len(some) <= 2


def test_locked_zero_means_empty():
    s = sample_schema(cell(locked=0), np.random.default_rng(5))
    assert s["accounts_locked"] == []


def test_income_streams_factor():
    # incomes 미지정 → 본업1, 추가수입 없음
    s1 = sample_schema(cell(), np.random.default_rng(3))
    assert s1["cashflows"]["fixed_incomes"] == []
    # incomes=2 → 추가 수입원 1개(본업 제외)
    s2 = sample_schema({"n_goals": 1, "locked": 0, "expenses": 1, "incomes": 2, "pref": "none"},
                       np.random.default_rng(3))
    assert len(s2["cashflows"]["fixed_incomes"]) == 1
    assert s2["cashflows"]["fixed_incomes"][0]["amount"] > 0
