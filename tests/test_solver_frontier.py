# -*- coding: utf-8 -*-
"""TDD: 효율적 프론티어 (numpy-only, 심플렉스 열거)."""
import numpy as np
from solver.frontier import efficient_frontier

MU = np.array([0.03, 0.045, 0.08])      # deposit, bond, stock (테스트값)
SG = np.array([0.005, 0.05, 0.18])
SIGMA = np.diag(SG**2)
SIGMA[1, 2] = SIGMA[2, 1] = 0.2 * SG[1] * SG[2]   # bond-stock 상관 0.2


def test_returns_points_and_length():
    fr = efficient_frontier(MU, SIGMA, m=15)
    assert 2 <= len(fr) <= 15
    for mu, sg in fr:
        assert sg >= 0 and 0.02 <= mu <= 0.08 + 1e-9


def test_monotone_envelope():
    fr = efficient_frontier(MU, SIGMA, m=15)
    mus = [p[0] for p in fr]; sgs = [p[1] for p in fr]
    assert mus == sorted(mus)                      # μ 증가 정렬
    assert all(b >= a - 1e-9 for a, b in zip(sgs, sgs[1:]))  # σ 비감소(효율 envelope)


def test_single_asset_subset():
    fr = efficient_frontier(MU, SIGMA, allowed=[2], m=15)   # 주식만
    assert len(fr) == 1
    assert abs(fr[0][0] - 0.08) < 1e-9 and abs(fr[0][1] - 0.18) < 1e-9


def test_subset_caps_return():
    fr = efficient_frontier(MU, SIGMA, allowed=[0, 1], m=15)  # 예금+채권(주식 제외)
    assert max(p[0] for p in fr) <= 0.045 + 1e-9
