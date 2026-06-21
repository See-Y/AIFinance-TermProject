# -*- coding: utf-8 -*-
"""순차 다목표 도달확률 엔진 (+ 청년정책 유동성 반영).

diagnose(parsed, youth=None) -> {status, goals:[{label,priority,p_reach,verdict,recourse}], ...}
- 목표를 우선순위 순으로 처리. 상위 우선순위 목표를 마감 시점의 '부채'로 예약(현금흐름 매칭).
- 각 목표 도달확률을 backward DP로 계산 → 판정(0.90/0.50) → recourse.
- youth(청년정책): {"monthly", "tier", "product"} 주어지면 월적립 일부를 청년계좌로 라우팅.
  만기 이상 목표에만 정부지원 포함 만기수령액이 인플로우로 인정(만기 전 단기 목표엔 잠금).
단순화(문서화): 우선순위-순 예약은 lexicographic GBWM의 실용적 근사(완전 joint DP는 향후 과제).
"""
from v2 import config
from v2.assets import candidate_portfolios
from v2.dp import reach_probability
from v2 import youth as youth_mod

EXTEND_MAX = 48
CONTRIB_EXTRA_MAX = 1_000_000


def _thin(ports, k=12):
    if len(ports) <= k:
        return ports
    idx = [int(round(i * (len(ports) - 1) / (k - 1))) for i in range(k)]
    return [ports[i] for i in sorted(set(idx))]


def _verdict(p):
    if p >= config.REACH_THRESHOLD:
        return "달성가능"
    if p >= config.COND_THRESHOLD:
        return "조건부가능"
    return "비현실적"


def _outflows(expenses, reserved, horizon):
    """expenses + 예약(상위목표/청년인플로우)를 {정수월: 금액}으로(기한 이내만).
    음수 금액 = 인플로우(자금 유입)."""
    out = {}
    for e in expenses:
        if e["amount"] is None or e["due_months"] is None:
            continue
        m = int(round(e["due_months"]))
        if 0 <= m <= horizon:
            out[m] = out.get(m, 0.0) + e["amount"]
    for (amt, t) in reserved:
        m = int(round(t))
        if 0 <= m <= horizon:
            out[m] = out.get(m, 0.0) + amt
    return out


def _reach(W0, contrib, horizon, target, ports, expenses, reserved, gn=180, qn=5):
    out = _outflows(expenses, reserved, int(round(horizon)))
    return reach_probability(W0, contrib, horizon, target, ports, out, grid_n=gn, quad_n=qn)


def _recourse(W0, contrib, horizon, target, ports, expenses, reserved):
    rec = {}
    thr = config.REACH_THRESHOLD
    for d in range(1, EXTEND_MAX + 1):
        if _reach(W0, contrib, horizon + d, target, ports, expenses, reserved, gn=140) >= thr:
            rec["extend_months"] = d
            break
    hi = contrib + CONTRIB_EXTRA_MAX
    if _reach(W0, hi, horizon, target, ports, expenses, reserved, gn=140) >= thr:
        lo = contrib
        for _ in range(18):
            mid = (lo + hi) / 2
            if _reach(W0, mid, horizon, target, ports, expenses, reserved, gn=140) >= thr:
                hi = mid
            else:
                lo = mid
        inc = hi - contrib
        if inc > 1000:
            rec["extra_contrib"] = int(round(inc, -3))
    lo, hi = 0.0, target
    if _reach(W0, contrib, horizon, lo + 1, ports, expenses, reserved, gn=140) >= thr:
        for _ in range(20):
            mid = (lo + hi) / 2
            if _reach(W0, contrib, horizon, mid, ports, expenses, reserved, gn=140) >= thr:
                lo = mid
            else:
                hi = mid
        if lo < target - 1000:
            rec["lower_target"] = int(round(lo, -3))
    return rec


def diagnose(parsed, youth=None, recourse=True):
    if parsed.get("needs_clarification"):
        return {"status": "needs_clarification",
                "needs_clarification": parsed["needs_clarification"], "goals": []}

    W0 = parsed["wealth"]["start"]
    contrib = parsed["wealth"].get("contrib") or 0
    risk = parsed.get("risk", config.DEFAULT_RISK)
    ports = _thin(candidate_portfolios(risk))
    expenses = parsed.get("expenses", [])

    # 청년정책: 월적립 일부를 청년계좌로(잠금). 한도·잔여적립 반영.
    y_monthly, y_tier, y_prod, y_mat = 0, None, "future", None
    if youth and youth.get("monthly", 0) > 0:
        y_prod = youth.get("product", "future")
        cap = youth_mod.PRODUCTS[y_prod]["monthly_cap"]
        y_mat = youth_mod.PRODUCTS[y_prod]["maturity_months"]
        y_tier = youth.get("tier", "일반")
        y_monthly = min(youth["monthly"], cap, contrib)
    liquid = contrib - y_monthly

    goals = sorted(parsed["goals"], key=lambda g: (g["priority"] if g["priority"] is not None else 999))
    reserved = []   # (amount, month) 상위 우선순위 목표(현금흐름 매칭)
    results = []
    for g in goals:
        T, G = g["horizon_months"], g["target"]
        extra = list(reserved)
        Ti = int(round(T))
        c_in = contrib if y_monthly == 0 else liquid   # 기본 적립
        if y_monthly > 0 and T >= y_mat:
            # 만기까지 liquid, 만기 후 적립 복원 + 정부지원 포함 만기수령액 인플로우
            c_in = [liquid] * int(y_mat) + [contrib] * max(0, Ti - int(y_mat))
            mv = youth_mod.matured_value(y_monthly, y_mat, y_tier, y_prod)
            extra = extra + [(-mv, y_mat)]
        p = _reach(W0, c_in, T, G, ports, expenses, extra)
        v = _verdict(p)
        rec_contrib = liquid if y_monthly > 0 else contrib
        if v == "달성가능" or not recourse:
            rec = {}
        else:
            rec = _recourse(W0, rec_contrib, T, G, ports, expenses, extra)
        results.append({"label": g["label"], "priority": g["priority"],
                        "p_reach": round(p, 4), "verdict": v, "recourse": rec})
        reserved.append((G, T))
    return {"status": "ok", "goals": results, "needs_clarification": []}
