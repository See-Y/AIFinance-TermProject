# -*- coding: utf-8 -*-
"""DP 정답 독립검증 (EXPERIMENT_PLAN §8.2): ① 폐형식 ② 몬테카를로 ③ 수렴 ④ 민감도.
실행: PYTHONPATH=code python3 -m solver.validate
"""
import math
import numpy as np
from solver.dp import goal_outcome, monthly_params

SQRT2 = math.sqrt(2.0)
def ncdf(x): return 0.5 * (1.0 + math.erf(x / SQRT2))


def closed_form(W0, T, G, mu, sig):
    m, s = monthly_params(mu, sig)
    muY, sY = m * T, s * math.sqrt(T)
    d1 = (math.log(W0 / G) + muY) / sY
    d2 = -(math.log(W0 / G) + muY + sY * sY) / sY
    return (W0 * math.exp(muY + 0.5 * sY * sY) * ncdf(d2) + G * ncdf(d1)) / G, ncdf(d1)


def mc(W0, T, G, mu, sig, contrib, N=80_000, seed=0):
    m, s = monthly_params(mu, sig)
    rng = np.random.default_rng(seed)
    w = np.full(N, float(W0))
    for t in range(T):
        w = (w + contrib[t]) * np.exp(rng.normal(m, s, N))
    return float(np.mean(np.minimum(w, G))) / G, float(np.mean(w >= G))


def main():
    print("=" * 68)
    print("① 폐형식 vs DP  (현금흐름0·단일포트, 로그정규 해석해)")
    print(f"{'case':<26}{'E_ratio DP/CF':<22}{'P_full DP/CF':<20}")
    for (W0, T, G, mu, sig) in [(5e6,36,8e6,0.05,0.15),(8e6,60,20e6,0.06,0.18),(10e6,24,9e6,0.04,0.08)]:
        d = goal_outcome(W0,T,G,[(mu,sig)],[0.0]*T,imax=600); cf=closed_form(W0,T,G,mu,sig)
        print(f"W0={W0/1e6:.0f}M T={T} G={G/1e6:.0f}M   "
              f"{d['E_ratio']:.3f}/{cf[0]:.3f}  Δ{abs(d['E_ratio']-cf[0]):.3f}   "
              f"{d['P_full']:.3f}/{cf[1]:.3f}  Δ{abs(d['P_full']-cf[1]):.3f}")

    print("=" * 68)
    print("② 몬테카를로 vs DP  (월적립 포함, N=80k)")
    for (W0,T,G,mu,sig,c) in [(2e6,36,25e6,0.06,0.12,500_000),(0,48,30e6,0.07,0.16,500_000),(3e6,24,10e6,0.05,0.10,300_000)]:
        contrib=[float(c)]*T
        d=goal_outcome(W0,T,G,[(mu,sig)],contrib,imax=600); mm=mc(W0,T,G,mu,sig,contrib)
        print(f"W0={W0/1e6:.0f}M T={T} G={G/1e6:.0f}M c={c/1e4:.0f}만   "
              f"E_ratio {d['E_ratio']:.3f}/{mm[0]:.3f} Δ{abs(d['E_ratio']-mm[0]):.3f}   "
              f"P_full {d['P_full']:.3f}/{mm[1]:.3f} Δ{abs(d['P_full']-mm[1]):.3f}")

    print("=" * 68)
    print("③ 격자 수렴 (imax↑ → 답 안정?)")
    W0,T,G,ports,contrib=2e6,36,25e6,[(0.04,0.06),(0.08,0.18)],[500_000.0]*36
    prev=None
    for imax in [150,300,600,1200]:
        d=goal_outcome(W0,T,G,ports,contrib,imax=imax)
        ch="" if prev is None else f"  Δvs이전 E={abs(d['E_ratio']-prev[0]):.4f} P={abs(d['P_full']-prev[1]):.4f}"
        print(f"imax={imax:<5} E_ratio={d['E_ratio']:.4f} P_full={d['P_full']:.4f}{ch}")
        prev=(d['E_ratio'],d['P_full'])

    print("=" * 68)
    print("④ 민감도 μ/σ ±20% (결론 방향 불변?)")
    base=[(0.04,0.06),(0.07,0.16)]
    for tag,scale_mu,scale_sg in [("base",1,1),("μ+20%",1.2,1),("μ−20%",0.8,1),("σ+20%",1,1.2),("σ−20%",1,0.8)]:
        ports=[(mu*scale_mu,sg*scale_sg) for mu,sg in base]
        d=goal_outcome(2e6,36,25e6,ports,[500_000.0]*36,imax=600)
        print(f"{tag:<8} E_ratio={d['E_ratio']:.3f} P_full={d['P_full']:.3f}")
    print("=" * 68)


if __name__ == "__main__":
    main()
