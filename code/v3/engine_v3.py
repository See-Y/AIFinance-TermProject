# -*- coding: utf-8 -*-
"""DSL v3 진단 엔진 어댑터: compile된 engine_input -> 목표별 도달확률·판정.

v2의 dp(후향 도달확률 DP)·assets(프론티어)·config(임계값)를 재사용하되, v3의 일반
월별 현금흐름(contrib 리스트 + outflows dict)을 직접 받는다. 순차 다목표(우선순위) 예약은
v2 engine과 동일 논리.
"""
from v2 import config
from v2 import dp as dpmod
from v2.assets import candidate_portfolios


def _thin(ports, k=12):
    if len(ports) <= k:
        return ports
    idx = [int(round(i * (len(ports) - 1) / (k - 1))) for i in range(k)]
    return [ports[i] for i in sorted(set(idx))]


def _ports(risk, constraints):
    ports = candidate_portfolios(risk)
    cap = None
    for kind, val in (constraints or []):
        if kind == "max_vol":
            cap = val if cap is None else min(cap, val)
        elif kind == "no_stock":
            c = config.ASSETS_ANNUAL["bond"]["sigma"]
            cap = c if cap is None else min(cap, c)
        elif kind == "liquid_only":
            c = config.ASSETS_ANNUAL["deposit"]["sigma"]
            cap = c if cap is None else min(cap, c)
    if cap is not None:
        filt = [(m, s) for (m, s) in ports if s <= cap + 1e-9]
        ports = filt or [min(ports, key=lambda x: x[1])]
    return _thin(ports)


def _verdict(p):
    if p >= config.REACH_THRESHOLD:
        return "달성가능"
    if p >= config.COND_THRESHOLD:
        return "조건부가능"
    return "비현실적"


def diagnose(engine_input):
    W0 = engine_input["wealth_start"]
    contrib = engine_input["contrib"]
    base_out = dict(engine_input["outflows"])
    ports = _ports(engine_input["risk"], engine_input["constraints"])
    goals = sorted(engine_input["goals"], key=lambda g: g["priority"] if g["priority"] else 999)
    reserved = []
    results = []
    for g in goals:
        T = int(round(g["horizon_months"]))
        G = g["target"]
        out = dict(base_out)
        for (amt, t) in reserved:
            out[t] = out.get(t, 0.0) + amt        # 상위 우선순위 목표를 부채로 예약
        p = dpmod.reach_probability(W0, contrib, T, G, ports, out, grid_n=180, quad_n=5)
        results.append({"label": g["label"], "priority": g["priority"],
                        "p_reach": round(p, 4), "verdict": _verdict(p)})
        reserved.append((G, T))
    return {"status": "ok", "goals": results}
