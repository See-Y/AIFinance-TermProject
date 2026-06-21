# -*- coding: utf-8 -*-
"""효율적 프론티어 — 기초자산(μ,Σ)에서 long-only 평균-분산 envelope를 뽑아
DP가 노드별로 고를 외생 포트폴리오 라이브러리 {(μ_k,σ_k)}를 만든다 (Das-Ostrov m≈15).

numpy-only: QP 솔버 대신 심플렉스(가중치 단순체) 열거 → Pareto-효율 envelope → μ 균등 m점.
preferred_assets는 allowed(자산 인덱스 부분집합)로 들어와 프론티어를 그 자산들로 제한한다.
"""
import itertools
import numpy as np


def _simplex_weights(n, step):
    """합=1, 비음수 가중치 격자 (n자산). step=0.05 → 촘촘."""
    k = int(round(1.0 / step))
    if n == 1:
        yield (1.0,)
        return
    for cut in itertools.combinations_with_replacement(range(k + 1), n - 1):
        pts = [0] + sorted(cut) + [k]
        w = tuple((pts[i + 1] - pts[i]) / k for i in range(n))
        yield w


def efficient_frontier(mu, Sigma, allowed=None, m=15, step=0.05):
    mu = np.asarray(mu, float)
    Sigma = np.asarray(Sigma, float)
    idx = list(range(len(mu))) if allowed is None else list(allowed)
    sub_mu = mu[idx]
    sub_S = Sigma[np.ix_(idx, idx)]

    # 후보 (μ,σ) 수집
    cand = []
    for w in _simplex_weights(len(idx), step):
        wv = np.array(w)
        pm = float(wv @ sub_mu)
        ps = float(np.sqrt(max(wv @ sub_S @ wv, 0.0)))
        cand.append((pm, ps))
    if len(idx) == 1:
        return [(float(sub_mu[0]), float(np.sqrt(sub_S[0, 0])))]

    # Pareto-효율: 같은/낮은 σ에서 더 높은 μ가 없으면 효율적 (상단 envelope)
    cand.sort(key=lambda p: (p[1], -p[0]))   # σ↑, μ↓
    eff = []
    best_mu = -1e18
    for pm, ps in cand:
        if pm > best_mu + 1e-12:             # σ 증가에 따라 μ가 새 최고면 효율점
            eff.append((pm, ps))
            best_mu = pm
    # 최소분산점 미만(좌하단 비효율 가지) 제거는 위 로직이 이미 처리
    eff.sort(key=lambda p: p[0])             # μ↑ 정렬

    if len(eff) <= m:
        return eff
    # μ 균등 m점 샘플
    mus = np.array([p[0] for p in eff])
    targets = np.linspace(mus[0], mus[-1], m)
    out, seen = [], set()
    for tgt in targets:
        j = int(np.argmin(np.abs(mus - tgt)))
        if j not in seen:
            seen.add(j); out.append(eff[j])
    return out
