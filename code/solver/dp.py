# -*- coding: utf-8 -*-
"""단일목표 부분충족 DP — 원전 Das-Ostrov (Dynamic Portfolio Allocation in GBWM, CMS 2020).

원전식: GBM(식2), 정규-pdf 전이 정규화(식6), 후향 Bellman max_k(식7).
월 스텝 + 로그격자 + 부분충족(terminal V=min(W,G)).
출력: {E_ratio = E[min(W_T,G)]/G, P_full = P(W_T>=G | E_ratio-최적정책)}.

  goal_outcome(W0, T, G, ports, cashflow=None, imax=400, p_full="grid")
    p_full: "grid"(격자 2패스) | "mc"(최적정책 몬테카를로, bias 없음) | "skip"/None(P_full=None; 검색용)
"""
import math
import numpy as np


def monthly_params(mu_a, sig_a):
    """연 (μ,σ) → 월 로그수익 (드리프트 m, 변동 s)."""
    m = (mu_a - 0.5 * sig_a * sig_a) / 12.0
    s = sig_a / math.sqrt(12.0)
    return m, max(s, 1e-9)


def _grid(W0, T, G, params, cashflow, imax):
    max_m = max(m for m, _ in params)
    max_s = max(s for _, s in params)
    tot_in = sum(c for c in cashflow if c > 0)
    top = max(G, W0 + max(tot_in, 0.0))
    Wmax = top * math.exp(T * max_m + 3.0 * max_s * math.sqrt(T)) + G
    Wmin = max(1.0, min(W0, G) * 1e-4)
    logW = np.linspace(math.log(Wmin), math.log(Wmax), imax)
    return np.exp(logW), logW


def _trans_rows(logW, logbase, m, s):
    """전이행렬 M[i,j]=φ((logW[j]-logbase[i]-m)/s), j에 정규화 (식6).
    σ가 격자간격보다 좁아 pdf가 underflow하면(준-결정론) 타깃 평균을 양옆 2노드에 선형분배(질량보존)."""
    Z = (logW[None, :] - logbase[:, None] - m) / s
    pdf = np.exp(-0.5 * np.clip(Z * Z, 0.0, 1400.0))
    ssum = pdf.sum(axis=1)
    bad = ssum <= 1e-290
    if bad.any():
        tgt = logbase[bad] + m
        idx = np.clip(np.searchsorted(logW, tgt) - 1, 0, len(logW) - 2)
        lo = logW[idx]; hi = logW[idx + 1]
        wh = np.clip((tgt - lo) / (hi - lo), 0.0, 1.0)
        rb = np.where(bad)[0]
        pdf[bad] = 0.0
        pdf[rb, idx] = 1.0 - wh
        pdf[rb, idx + 1] = wh
        ssum = pdf.sum(axis=1)
    return pdf / ssum[:, None]


def _mc_pfull(W0, T, G, params, cashflow, Wgrid, logW, policy, n_paths=100000, seed=0):
    """E_ratio-최적정책 하 P(W_T>=G)를 몬테카를로로 (격자 이산화 bias 없이)."""
    rng = np.random.default_rng(seed)
    m_arr = np.array([m for m, _ in params])
    s_arr = np.array([s for _, s in params])
    w = np.full(int(n_paths), float(W0))
    for t in range(T):
        idx = np.clip(np.searchsorted(logW, np.log(np.clip(w, 1e-9, None))), 0, len(Wgrid) - 1)
        k = policy[t][idx]
        base = np.clip(w + cashflow[t], 0.0, None)
        z = rng.standard_normal(int(n_paths))
        w = base * np.exp(m_arr[k] + s_arr[k] * z)
    return float(np.mean(w >= G))


def goal_outcome(W0, T, G, ports, cashflow=None, imax=400, p_full="grid", mc_paths=100000):
    T = int(T); G = float(G)
    if T <= 0:
        pf = 1.0 if W0 >= G else 0.0
        return {"E_ratio": min(W0, G) / G, "P_full": (None if p_full in (None, "skip") else pf)}
    cashflow = [0.0] * T if cashflow is None else [float(c) for c in cashflow]
    if len(cashflow) < T:
        cashflow = cashflow + [cashflow[-1] if cashflow else 0.0] * (T - len(cashflow))
    params = [monthly_params(mu, sg) for mu, sg in ports]
    Wgrid, logW = _grid(W0, T, G, params, cashflow, imax)

    # 패스1: E[min(W_T,G)] 최대화 + 노드별 최적 포트(policy)
    V = np.minimum(Wgrid, G)
    policy = np.zeros((T, len(Wgrid)), dtype=np.int16)
    for t in range(T - 1, -1, -1):
        base = Wgrid + cashflow[t]
        ok = base > 0
        logbase = np.where(ok, np.log(np.clip(base, 1e-9, None)), -1e18)
        best = np.full(len(Wgrid), -1.0)
        bestk = np.zeros(len(Wgrid), dtype=np.int16)
        for k, (m, s) in enumerate(params):
            ev = _trans_rows(logW, logbase, m, s) @ V
            ev = np.where(ok, ev, 0.0)
            take = ev > best
            best = np.where(take, ev, best)
            bestk = np.where(take, k, bestk)
        V = best
        policy[t] = bestk
    E_ratio = max(0.0, min(float(np.interp(W0, Wgrid, V)) / G, 1.0))

    if p_full in (None, "skip"):
        return {"E_ratio": E_ratio, "P_full": None}
    if p_full == "mc":
        pf = _mc_pfull(W0, T, G, params, cashflow, Wgrid, logW, policy, mc_paths)
        return {"E_ratio": E_ratio, "P_full": max(0.0, min(pf, 1.0))}

    # 패스2(격자): 같은 policy 고정 → P(W_T>=G)
    V2 = (Wgrid >= G).astype(float)
    for t in range(T - 1, -1, -1):
        base = Wgrid + cashflow[t]
        ok = base > 0
        logbase = np.where(ok, np.log(np.clip(base, 1e-9, None)), -1e18)
        newV = np.zeros(len(Wgrid))
        for k, (m, s) in enumerate(params):
            rows = np.where(policy[t] == k)[0]
            if rows.size == 0:
                continue
            ev = _trans_rows(logW, logbase[rows], m, s) @ V2
            newV[rows] = np.where(ok[rows], ev, 0.0)
        V2 = newV
    P_full = max(0.0, min(float(np.interp(W0, Wgrid, V2)), 1.0))
    return {"E_ratio": E_ratio, "P_full": P_full}
