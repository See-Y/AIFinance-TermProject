# -*- coding: utf-8 -*-
"""스키마(gold) → DP 입력 → gold Y*  (EXPERIMENT_PLAN §6.3 step2).

규약(부호):
  - fixed_expenses.amount > 0 = 월 지출(차감). [lo,hi]면 중앙값.
  - fixed_incomes.amount  > 0 = 월 추가수입(가산).
  - oneoff.amount: +지출 / −유입  (스키마 표기) → DP base_flows로 부호반전.
  - accounts_locked: 납입기간 동안 유동 현금흐름에서 차감(계좌로 잠김),
                     만기월에 matured_value_path 인플로우(만기≤horizon인 목표만 사용 가능).
시장(μ,Σ)=config 가정값(placeholder; calibrate가 교체). bond-stock corr=0.10 가정.
"""
import numpy as np
from core import config, youth
from solver.frontier import efficient_frontier
from solver.multigoal import diagnose

ASSETS = ["deposit", "bond", "stock"]


def market():
    """config(=calibrate 산출 또는 placeholder)에서 μ·σ·상관을 모두 읽어 (μ벡터, Σ)를 만든다."""
    mu = np.array([config.ASSETS_ANNUAL[a]["mu"] for a in ASSETS])
    sg = np.array([config.ASSETS_ANNUAL[a]["sigma"] for a in ASSETS])
    n = len(ASSETS)
    C = np.eye(n)
    for i in range(n):
        for j in range(i + 1, n):
            r = config.CORR.get((ASSETS[i], ASSETS[j]))
            if r is None:
                r = config.CORR.get((ASSETS[j], ASSETS[i]), 0.0)
            C[i, j] = C[j, i] = r
    return mu, np.outer(sg, sg) * C


def ports_for(preferred, m=15):
    mu, Sig = market()
    allowed = None
    if preferred:
        idx = [ASSETS.index(a) for a in preferred if a in ASSETS]
        allowed = idx or None
    return efficient_frontier(mu, Sig, allowed=allowed, m=m)


def _active(item, t):
    s = int(item.get("start", 0) or 0)
    e = item.get("end", None)
    return s <= t and (e is None or t < int(e))


def _exp_amt(e):
    a = e["amount"]
    return (a[0] + a[1]) / 2.0 if isinstance(a, (list, tuple)) else a


def lower(schema):
    """스키마 → (W0, monthly_contrib[list], base_flows{month:+inflow}, goals, ports)."""
    W0 = float(sum(schema.get("assets_liquid", {}).values()))
    goals = schema["goals"]
    maxT = max(int(g["horizon_months"]) for g in goals)
    income = float(sum(schema.get("profile", {}).get("monthly_income", []) or [0]))

    contrib = []
    for t in range(maxT):
        c = income
        for e in schema.get("cashflows", {}).get("fixed_expenses", []):
            if _active(e, t):
                c -= _exp_amt(e)
        for inc in schema.get("cashflows", {}).get("fixed_incomes", []):
            if _active(inc, t):
                c += inc["amount"]
        for a in schema.get("accounts_locked", []):
            mat = youth.PRODUCTS[a["product"]]["maturity_months"]
            cap = youth.PRODUCTS[a["product"]]["monthly_cap"]
            if t < mat:
                for seg in a.get("contributions", []):
                    if _active(seg, t):
                        c -= min(seg["amount"], cap)
        contrib.append(c)

    base_flows = {}
    for o in schema.get("cashflows", {}).get("oneoff", []):
        m = int(o["at_month"])
        base_flows[m] = base_flows.get(m, 0.0) - float(o["amount"])   # +지출/−유입 → +inflow 부호반전
    for a in schema.get("accounts_locked", []):
        mat = youth.PRODUCTS[a["product"]]["maturity_months"]
        mv = youth.matured_value_path(a.get("balance_start", 0.0),
                                      a.get("contributions", []), a.get("tier", "일반"), a["product"])
        idx = mat - 1                       # 만기 직전 스텝에 유입(만기≤horizon 목표만 포함됨)
        base_flows[idx] = base_flows.get(idx, 0.0) + mv

    ports = ports_for(schema.get("preferred_assets") or [])
    return W0, contrib, base_flows, goals, ports


def gold(schema, imax=1000, p_full="grid"):
    """스키마 → 목표별 gold Y* = {E_ratio, P_full}."""
    W0, contrib, base_flows, goals, ports = lower(schema)
    return diagnose(W0, contrib, goals, ports, base_flows=base_flows, imax=imax, p_full=p_full)
