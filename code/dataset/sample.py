# -*- coding: utf-8 -*-
"""시드 → 스키마 무작위 표집. 모든 난수는 주입된 rng에서(재현).

표집 범위는 실제 한국 청년/사회초년생 통계로 근거화(2025~2026, 만원 단위):
- 월소득: 사회초년생 신입 평균 316만·중위 282만, 청년(19~34) 취업자 월 266만
  → 200~380만 표집. (정책브리핑 148940423; groupby.careers 2025)
- 1인가구 월 지출: 평균 122~170만. 서울 월세 50~100(원룸 60), 식비 50~70,
  관리비 15, 통신·교통 ~20, 생필품·구독 ~12. (dailypop 97796/97091; finmapnow 2026)
- 20대 금융자산 평균 3,625만(신한 보통사람 2024) → 유동자산 총 0~3,600만 표집.
- 주거: 청년 무주택 73%, 월세화. 전세/보증금은 자가부담분 가정(나머지 대출). (아주경제 2025)
※ 목표 금액범위 일부는 통계가 얇아 '가정'(주석 [가정]); 구조 다양성 확률은 통계 아님(조정가능).
"""
from core import youth

ASSETS = ["deposit", "bond", "stock"]
HORIZONS = [6, 12, 18, 24, 30, 36, 48, 60]          # [가정] 흔한 목표 기한(개월)
LOCK_PRODUCTS = ["future", "housing"]               # leap=2025 종료 → 제외

# label: (목표액 만원 lo, hi)  — 주거는 통계 근거, 그 외 [가정]
GOAL_BANK = {
    "전세보증금": (3000, 9000),     # 청년 자가부담분(나머지 버팀목 등 대출) 근거
    "내집마련종잣돈": (3000, 12000),
    "결혼자금": (2000, 6000),        # [가정]
    "자동차": (1500, 4000),          # [가정]
    "여행": (100, 800),              # [가정]
    "비상금": (300, 1500),           # 생활비 3~6개월분 근거
    "종잣돈": (1000, 5000),          # [가정]
    "학자금상환": (500, 3000),       # [가정]
}
# label: (월 만원 lo, hi, 범위표기 가능?) — 1인가구 지출통계 근거
EXPENSE_BANK = {
    "월세": (45, 90, False),         # 서울 원룸 60, 지역 50~100
    "생활비": (70, 120, True),       # 식비+생필품 등(월세 제외)
    "관리비": (10, 20, False),
    "통신": (5, 10, False),
    "교통": (8, 18, False),
    "보험": (5, 20, False),          # [가정]
    "구독": (1, 5, False),           # [가정]
}

# 부수입(본업 외) — [가정] 통계 얇음, 조정가능 (만원/월)
SIDE_INCOME = {"부수입": (20, 100), "알바": (30, 120), "투잡": (40, 150)}

# 구조 다양성 확률(통계 아님 — 입력 복잡도/추출난이도용 노브, 조정가능)
P_CONTRIB_CHANGE = 0.30             # 청년계좌 납입액 변경(증액/감액)
P_CONTRIB_STOP = 0.20              # 납입 중도 중단
P_EXPENSE_RANGE = 0.50            # 생활비를 범위로 표기
P_ONEOFF = 0.40                   # 일회성 현금흐름 존재
P_ONEOFF_INFLOW = 0.60           # 그중 유입(성과급) 비율


def _man(rng, lo, hi):
    return int(rng.integers(lo, hi + 1)) * 10_000


def _profile(rng):
    age = int(rng.integers(24, 35))                 # 정책 청년 19~34, 사회초년생 실질
    income = _man(rng, 200, 380)
    return {"age": age, "monthly_income": [income]}, age, income


def _liquid(rng):
    # 20대 금융자산 평균 ~3,625만 → 현금/주식/채권 합 0~3,600만(저편향 자연발생)
    return {"cash": _man(rng, 0, 2000), "stock": _man(rng, 0, 1200), "bond": _man(rng, 0, 400)}


def _locked(rng, k, age, income):
    out = []
    prods = list(rng.choice(LOCK_PRODUCTS, size=min(k, len(LOCK_PRODUCTS)), replace=False)) if k else []
    for prod in prods:
        prod = str(prod)
        cap = youth.PRODUCTS[prod]["monthly_cap"]
        mat = youth.PRODUCTS[prod]["maturity_months"]
        hh = int(rng.choice([120, 150, 180, 200, 250]))     # 가구 중위소득 %(자격판정용)
        elig = youth.eligibility(age, income * 12, hh, prod)
        tier = elig["tier"] or "일반"
        amax = min(50, cap // 10_000)
        a = _man(rng, 10, amax)
        if rng.random() < P_CONTRIB_CHANGE:
            k2 = int(rng.integers(6, mat - 6))
            contribs = [{"amount": a, "start": 0, "end": k2},
                        {"amount": _man(rng, 10, amax), "start": k2, "end": mat}]
        elif rng.random() < P_CONTRIB_STOP:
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
        if can_range and rng.random() < P_EXPENSE_RANGE:
            a = int(rng.integers(lo, hi - 1))
            out.append({"label": lab, "amount": [a * 10_000, (a + int(rng.integers(1, 3))) * 10_000]})
        else:
            out.append({"label": lab, "amount": _man(rng, lo, hi)})
    return out


def _incomes(rng, n_streams):
    """수입원 수(본업 포함). 본업은 profile에, 추가 수입원은 fixed_incomes로 (n-1개)."""
    extra = max(0, int(n_streams) - 1)
    labels = list(rng.choice(list(SIDE_INCOME), size=min(extra, len(SIDE_INCOME)), replace=False)) if extra else []
    out = []
    for lab in labels:
        lab = str(lab); lo, hi = SIDE_INCOME[lab]
        out.append({"label": lab, "amount": _man(rng, lo, hi)})
    return out


def _oneoff(rng):
    if rng.random() < P_ONEOFF:
        if rng.random() < P_ONEOFF_INFLOW:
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
            "fixed_incomes": _incomes(rng, factors.get("incomes", 1)),
            "oneoff": _oneoff(rng),
        },
        "goals": _goals(rng, factors.get("n_goals", 1)),
        "preferred_assets": _preferred(rng, factors.get("pref", "none")),
    }
