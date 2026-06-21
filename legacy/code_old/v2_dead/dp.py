# -*- coding: utf-8 -*-
"""단일목표 후향 도달확률 DP (Das/Ostrov 방식).

reach_probability(W0, contrib, horizon_months, target, portfolios, outflows=None)
  - contrib: 스칼라(월 일정) 또는 길이 T 리스트(월별 적립 스케줄).
  - wealth 격자 후향재귀로 V(t,W)=P(목표달성|상태) 계산, 각 상태서 포트폴리오 선택.
  - 월 수익은 로그정규; 가우스-에르미트 적분. outflows {month:amount} (음수=인플로우).
반환: P ∈ [0,1].
"""
import numpy as np
from numpy.polynomial.hermite_e import hermegauss


def _quad(n):
    z, w = hermegauss(n)
    return z, w / np.sqrt(2 * np.pi)


def reach_probability(W0, contrib, horizon_months, target, portfolios,
                      outflows=None, grid_n=300, quad_n=7):
    T = int(round(horizon_months))
    G = float(target)
    outflows = outflows or {}
    if T <= 0:
        return 1.0 if W0 >= G else 0.0

    is_list = hasattr(contrib, "__len__")

    def ct(t):
        if not is_list:
            return contrib
        if t < len(contrib):
            return contrib[t]
        return contrib[-1] if len(contrib) else 0.0

    tot_in = sum(ct(t) for t in range(T)) + sum(v for v in outflows.values() if v < 0) * -1
    Wmax = max(G, W0 + tot_in) * 3.0 + 1.0
    Wgrid = np.linspace(0.0, Wmax, grid_n)

    zk, pk = _quad(quad_n)
    growths = []
    for mu_a, sig_a in portfolios:
        mu_m = (1.0 + mu_a) ** (1.0 / 12.0) - 1.0
        s = sig_a / np.sqrt(12.0)
        m = np.log(1.0 + mu_m) - 0.5 * s * s
        growths.append(np.exp(m + s * zk))

    V = (Wgrid >= G).astype(float)
    for t in range(T - 1, -1, -1):
        c = ct(t) - float(outflows.get(t, 0.0))
        Wnet = np.clip(Wgrid + c, 0.0, None)
        best = np.zeros_like(Wgrid)
        for g in growths:
            Wnext = Wnet[:, None] * g[None, :]
            Vnext = np.interp(Wnext.ravel(), Wgrid, V).reshape(Wnext.shape)
            ev = Vnext @ pk
            np.maximum(best, ev, out=best)
        V = best
    return float(np.interp(W0, Wgrid, V))
