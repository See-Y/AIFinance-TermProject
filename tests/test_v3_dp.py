# -*- coding: utf-8 -*-
"""TDD: 단일목표 부분충족 DP. 정답 검증 = 폐형식 + σ→0 + 몬테카를로 교차."""
import math
import numpy as np
from v3.gbwm_dp import goal_outcome, monthly_params

SQRT2 = math.sqrt(2.0)
def ncdf(x): return 0.5 * (1.0 + math.erf(x / SQRT2))


def closed_form(W0, T, G, mu, sig):
    """현금흐름 0, 단일 포트: W_T 로그정규. E[min(W_T,G)], P(W_T>=G) 해석해."""
    m, s = monthly_params(mu, sig)
    muY, sY = m * T, s * math.sqrt(T)
    d1 = (math.log(W0 / G) + muY) / sY
    d2 = -(math.log(W0 / G) + muY + sY * sY) / sY
    P_full = ncdf(d1)
    E_min = W0 * math.exp(muY + 0.5 * sY * sY) * ncdf(d2) + G * ncdf(d1)
    return E_min / G, P_full


def test_closed_form_single_portfolio():
    W0, T, G, mu, sig = 5_000_000, 36, 8_000_000, 0.05, 0.15
    out = goal_outcome(W0, T, G, [(mu, sig)], cashflow=[0.0] * T, imax=500)
    er_cf, pf_cf = closed_form(W0, T, G, mu, sig)
    assert abs(out["E_ratio"] - er_cf) < 0.02, (out["E_ratio"], er_cf)
    assert abs(out["P_full"] - pf_cf) < 0.02, (out["P_full"], pf_cf)


def test_sigma_to_zero_deterministic():
    # 거의 무위험: W_T = W0*exp(T*m). 명확한 마진으로 도달/미도달이 갈린다.
    # (격자 DP는 준-결정론에서 인공확산이 생기므로 knife-edge가 아닌 마진으로 검증.)
    W0, T = 10_000_000, 24
    WT = W0 * math.exp(monthly_params(0.05, 1e-4)[0] * T)        # ≈ 11.05M
    reach = goal_outcome(W0, T, WT * 0.7, [(0.05, 1e-4)], cashflow=[0.0] * T, imax=400)
    miss = goal_outcome(W0, T, WT * 1.4, [(0.05, 1e-4)], cashflow=[0.0] * T, imax=400)
    assert reach["P_full"] > 0.9 and reach["E_ratio"] > 0.95     # 목표<<자산 → 달성
    assert miss["P_full"] < 0.1                                  # 목표>>자산 → 미달
    assert abs(miss["E_ratio"] - WT / (WT * 1.4)) < 0.05         # 부분충족 ≈ 자산/목표


def test_monte_carlo_with_contributions():
    W0, T, G, mu, sig = 2_000_000, 36, 25_000_000, 0.06, 0.12
    contrib = [500_000.0] * T
    out = goal_outcome(W0, T, G, [(mu, sig)], cashflow=contrib, imax=500)
    m, s = monthly_params(mu, sig)
    rng = np.random.default_rng(0); N = 60_000
    w = np.full(N, float(W0))
    for t in range(T):
        w = (w + contrib[t]) * np.exp(rng.normal(m, s, N))
    er_mc = float(np.mean(np.minimum(w, G))) / G
    pf_mc = float(np.mean(w >= G))
    assert abs(out["E_ratio"] - er_mc) < 0.03, (out["E_ratio"], er_mc)
    assert abs(out["P_full"] - pf_mc) < 0.03, (out["P_full"], pf_mc)


def test_monotonic_in_wealth_and_goal():
    ports = [(0.05, 0.15)]
    a = goal_outcome(3_000_000, 24, 10_000_000, ports, imax=300)
    b = goal_outcome(6_000_000, 24, 10_000_000, ports, imax=300)
    assert b["E_ratio"] >= a["E_ratio"] and b["P_full"] >= a["P_full"]
    c = goal_outcome(6_000_000, 24, 20_000_000, ports, imax=300)
    assert c["E_ratio"] <= b["E_ratio"]


def test_dp_picks_better_portfolio():
    # 목표가 높으면 고위험 포트가 P_full을 올린다 → max가 그걸 고름.
    W0, T, G = 5_000_000, 36, 12_000_000
    lowrisk = goal_outcome(W0, T, G, [(0.03, 0.02)], imax=400)
    library = goal_outcome(W0, T, G, [(0.03, 0.02), (0.08, 0.20)], imax=400)
    assert library["P_full"] >= lowrisk["P_full"] - 1e-9
