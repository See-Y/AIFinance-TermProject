# -*- coding: utf-8 -*-
"""시드 → 스키마 무작위 표집 (EXPERIMENT_PLAN §6.2). 모든 난수는 주입된 rng에서.

sample_schema(factors, rng) -> schema dict
  factors = {n_goals, locked, expenses, pref}  (pref ∈ {none, some, all})
현실 범위(한국 청년)에서 표집. 금액 단위=원(만원 단위로 반올림).
"""
from v2 import youth

ASSETS = ["deposit", "bond", "stock"]
HORIZONS = [6, 12, 18, 24, 30, 36, 48, 60]
LOCK_PRODUCTS = ["future", "housing"]

# label: (목표액 만원 lo, hi)
GOAL_BANK = {"전세": (2000, 9000), "내집마련": (2000, 10000), "결혼자금": (1000, 5000),
             "자동차": (1000, 3000), "여행": (100, 800), "비상금": (300, 1000),
             "종잣돈": (1000, 5000), "학자금상환": (500, 2000)}
# label: (월 만원 lo, hi, 범위표기 가능?)
EXPENSE_BANK = {"월세": (40, 80, False), "생활비": (60, 110, True), "통신": (4, 10, False),
                "보험": (8, 20, False), "구독": (1, 5, False), "교통": (5, 15, False),
                "학자금": (20, 50, False)}


def _man(rng, lo, hi):
    """[lo,hi] 만원에서 정수 추첨 → 원."""
    return int(rng.integers(lo, hi + 1)) * 10_000


def _profile(rng):
    age = int(rng.integers(24, 35))
    income = _man(rng, 180, 400)
    return {"age": age, "monthly_income": [income]}, age, income


def _liquid(rng):
    return {"cash": _man(rng, 0, 2000), "stock": _man(rng, 0, 1000), "bond": _man(rng, 0, 500)}


def _locked(rng, k, age, income):
    out = []
    prods = list(rng.choice(LOCK_PRODUCTS, size=min(k, len(LOCK_PRODUCTS)), replace=False)) if k else []
    for prod in prods:
        prod = str(prod)
        cap = youth.PRODUCTS[prod]["monthly_cap"]
        mat = youth.PRODUCTS[prod]["maturity_months"]
        hh = int(rng.choice([120, 150, 200, 250]))
        elig = youth.eligibility(age, income * 12, hh, prod)
        tier = elig["tier"] or "일반"
        amax = min(50, cap // 10_000)
        a = _man(rng, 10, amax)
        if rng.random() < 0.3:               # 납입 변경(증액/감액)
            k2 = int(rng.integers(6, mat - 6))
            a2 = _man(rng, 10, amax)
            contribs = [{"amount": a, "start": 0, "end": k2},
                        {"amount": a2, "start": k2, "end": mat}]
        elif rng.random() < 0.2:             # 중도 중단
            contribs = [{"amount": a, "start": 0, "end": int(rng.integers(6, mat))}]
        else:
            contribs = [{"amount": a, "start": 0, "end": mat}]
        out.append({"product": prod, "tier": tier,
                    "balance_start": _man(rng, 0, 500), "contributions": contribs})
    return out


def _expenses(rng, k):
    out = []
    labels = list(rng.choice(list(EXPENSE_BANK), size=min(k, len(EXPENSE_BANK)), replace=False)) if k else []
    for lab in labels:
        lab = str(lab); lo, hi, can_range = EXPENSE_BANK[lab]
        if can_range and rng.random() < 0.5:
            a = int(rng.integers(lo, hi - 1))
            out.append({"label": lab, "amount": [a * 10_000, (a + int(rng.integers(1, 3))) * 10_000]})
        else:
            out.append({"label": lab, "amount": _man(rng, lo, hi)})
    return out


def _oneoff(rng):
    if rng.random() < 0.4:
        if rng.random() < 0.6:               # 성과급 유입(−)
            return [{"label": "성과급", "amount": -_man(rng, 50, 500), "at_month": int(rng.choice([6, 12, 24]))}]
        return [{"label": "큰지출", "amount": _man(rng, 100, 800), "at_month": int(rng.choice([6, 12, 18]))}]
    return []


def _goals(rng, n):
    labels = list(rng.choice(list(GOAL_BANK), size=n, replace=False))
    prios = list(range(1, n + 1)); rng.shuffle(prios)
    goals = []
    for i, lab in enumerate(labels):
        lab = str(lab); lo, hi = GOAL_BANK[lab]
        goals.append({"label": lab, "target": _man(rng, lo, hi),
                      "horizon_months": int(rng.choice(HORIZONS)), "priority": int(prios[i])})
    return goals


def _preferred(rng, mode):
    if mode == "all":
        return list(ASSETS)
    if mode == "some":
        kk = int(rng.integers(1, 3))
        return [str(x) for x in rng.choice(ASSETS, size=kk, replace=False)]
    return []


def sample_schema(factors, rng):
    profile, age, income = _profile(rng)
    return {
        "profile": profile,
        "assets_liquid": _liquid(rng),
        "accounts_locked": _locked(rng, factors.get("locked", 0), age, income),
        "cashflows": {
            "fixed_expenses": _expenses(rng, factors.get("expenses", 0)),
            "fixed_incomes": [],
            "oneoff": _oneoff(rng),
        },
        "goals": _goals(rng, factors.get("n_goals", 1)),
        "preferred_assets": _preferred(rng, factors.get("pref", "none")),
    }
