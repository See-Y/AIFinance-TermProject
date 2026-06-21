# -*- coding: utf-8 -*-
"""다목표 GBWM — 우선순위=중요도(lexicographic) 순차예약 (EXPERIMENT_PLAN §4).

상위 우선순위 목표의 비용을 그 기한에 '인출'로 예약 → 하위목표는 남은 자금으로 평가.
부분충족이므로 목표별 답 = {E_ratio, P_full}. ⚠️ 순차예약 근사(완전 joint DP는 향후).

  diagnose(W0, monthly_contrib, goals, ports, base_flows=None, imax=400)
    monthly_contrib : 스칼라 또는 리스트(월 순적립).
    base_flows      : {month: signed amount}  (+유입 예: 잠금만기 / −지출 일회).
    goals           : [{label, target, horizon_months, priority}, ...]
"""
from v3.gbwm_dp import goal_outcome


def _cashflow(monthly_contrib, base_flows, reserved, T):
    is_list = hasattr(monthly_contrib, "__len__")
    cf = []
    for t in range(T):
        c = (monthly_contrib[t] if is_list and t < len(monthly_contrib)
             else (monthly_contrib[-1] if is_list else monthly_contrib))
        c += base_flows.get(t, 0.0)          # +유입/−지출
        c -= reserved.get(t, 0.0)            # 상위목표 예약(인출)
        cf.append(float(c))
    return cf


def diagnose(W0, monthly_contrib, goals, ports, base_flows=None, imax=400, p_full="grid"):
    base_flows = base_flows or {}
    order = sorted(goals, key=lambda g: g.get("priority") or 999)
    reserved = {}
    results = []
    for g in order:
        T = int(round(g["horizon_months"])); G = float(g["target"])
        cf = _cashflow(monthly_contrib, base_flows, reserved, T)
        out = goal_outcome(W0, T, G, ports, cf, imax, p_full=p_full)
        results.append({"label": g["label"], "priority": g.get("priority"),
                        "horizon_months": T, "target": G, **out})
        reserved[T] = reserved.get(T, 0.0) + G    # 이 목표를 하위에 대해 예약
    return {"status": "ok", "goals": results}
