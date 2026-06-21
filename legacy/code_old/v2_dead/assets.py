# -*- coding: utf-8 -*-
"""자산 우주 + 효율적 프론티어 후보 포트폴리오.

placeholder 연환산 파라미터(config.ASSETS_ANNUAL). 추후 CMA(μ)+Ledoit-Wolf(Σ)로 교체.
candidate_portfolios(risk) -> [(mu_annual, sigma_annual)]  (위험예산 내 효율적 프론티어)
"""
import numpy as np
from v2 import config


def _cov(assets):
    n = len(assets)
    C = np.zeros((n, n))
    for i, a in enumerate(assets):
        for j, b in enumerate(assets):
            si = config.ASSETS_ANNUAL[a]["sigma"]
            sj = config.ASSETS_ANNUAL[b]["sigma"]
            if i == j:
                rho = 1.0
            else:
                rho = config.CORR.get((a, b), config.CORR.get((b, a), 0.0))
            C[i, j] = rho * si * sj
    return C


def _simplex(n, step=0.1):
    """n자산 가중치 격자(합=1, >=0)."""
    if n == 1:
        return [(1.0,)]
    out = []
    k = int(round(1.0 / step))
    if n == 2:
        for a in range(k + 1):
            out.append((a * step, (k - a) * step))
    elif n == 3:
        for a in range(k + 1):
            for b in range(k + 1 - a):
                out.append((a * step, b * step, (k - a - b) * step))
    return out


def candidate_portfolios(risk, step=0.1):
    assets = config.TRADABLE
    mu = np.array([config.ASSETS_ANNUAL[a]["mu"] for a in assets])
    C = _cov(assets)
    budget = config.RISK_SIGMA_BUDGET[risk]
    pts = []
    for w in _simplex(len(assets), step):
        w = np.array(w)
        m = float(w @ mu)
        s = float(np.sqrt(max(w @ C @ w, 0.0)))
        if s <= budget + 1e-12:
            pts.append((m, s))
    if not pts:
        # 최소분산이라도 하나는 보장(예금 100%)
        a = assets.index("deposit") if "deposit" in assets else 0
        s = config.ASSETS_ANNUAL[assets[a]]["sigma"]
        pts.append((config.ASSETS_ANNUAL[assets[a]]["mu"], s))
    # 효율적 프론티어: sigma 오름차순, 누적 최대 mu
    pts.sort(key=lambda x: (x[1], -x[0]))
    eff, best_mu = [], -1e9
    for m, s in pts:
        if m > best_mu + 1e-12:
            eff.append((round(m, 6), round(s, 6)))
            best_mu = m
    return eff
