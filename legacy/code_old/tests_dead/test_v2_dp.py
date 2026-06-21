# -*- coding: utf-8 -*-
import pytest
from v2.dp import reach_probability

DET = [(0.0, 0.0)]      # 결정론 포트폴리오: 월수익 0, 변동성 0
RISKY = [(0.08, 0.18)]  # 위험 포트폴리오


def test_deterministic_savings_reach():
    # 100만 + 10만*12 = 220만 >= 200만 -> P≈1
    p = reach_probability(1_000_000, 100_000, 12, 2_000_000, DET)
    assert p > 0.98


def test_deterministic_savings_short():
    # 220만 < 300만 -> P≈0
    p = reach_probability(1_000_000, 100_000, 12, 3_000_000, DET)
    assert p < 0.02


def test_already_enough():
    p = reach_probability(5_000_000, 0, 6, 3_000_000, RISKY)
    assert p > 0.98


def test_monotonic_in_contrib():
    a = reach_probability(2_000_000, 100_000, 24, 5_000_000, RISKY)
    b = reach_probability(2_000_000, 300_000, 24, 5_000_000, RISKY)
    assert b >= a


def test_monotonic_in_horizon():
    a = reach_probability(2_000_000, 100_000, 12, 6_000_000, RISKY)
    b = reach_probability(2_000_000, 100_000, 36, 6_000_000, RISKY)
    assert b >= a


def test_decreasing_in_goal():
    a = reach_probability(2_000_000, 200_000, 24, 6_000_000, RISKY)
    b = reach_probability(2_000_000, 200_000, 24, 9_000_000, RISKY)
    assert b <= a


def test_outflow_reduces_reach():
    base = reach_probability(5_000_000, 100_000, 12, 5_500_000, DET)
    withexp = reach_probability(5_000_000, 100_000, 12, 5_500_000, DET,
                                outflows={6: 1_000_000})
    assert withexp <= base
    assert base > 0.98 and withexp < 0.5


def test_probability_in_unit_interval():
    p = reach_probability(1_000_000, 50_000, 18, 4_000_000, RISKY)
    assert 0.0 <= p <= 1.0
