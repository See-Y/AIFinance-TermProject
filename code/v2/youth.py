# -*- coding: utf-8 -*-
"""한국 청년 자산형성 정책상품 모델 (2026 기준).

- 청년미래적금(future): 2026.6 신규. 3년(36개월) 만기, 월 최대 50만원, 정부기여금 매칭
  (일반 6% / 우대 12%), 이자 비과세. 중도해지 시 정부기여금 환수 + 세제혜택 제한
  (특별중도해지 사유 제외). 가입: 만 19~34세, 소득·가구중위 요건.
- 청년도약계좌(leap): 2025 종료(기존 가입자 유지). 5년(60개월) 만기, 월 최대 70만원.
- 청년주택드림청약통장(housing): 2024~ (청년우대형 청약저축 후속). 우대금리형 + 소득공제 +
  청약자격. 정부 '현금매칭'은 없음(미래적금·도약계좌와 결정적 차이). 청약통장은 법적 만기가
  없어 엔진의 유동성-잠금 모델을 위해 대표 보유기간을 '가정'으로 둔다(한계로 명시).

유동성 제약(엔진 반영): 만기 전에는 정부기여금·비과세 혜택이 보장되지 않으므로(중도해지=환수),
**만기 이상 horizon의 목표에만 정부지원 포함 자금이 인정**된다(보수적). 만기 전 단기 목표에는
해당 자금이 잠겨 목표 충당에 쓸 수 없는 것으로 본다.

출처: 금융위원회·국토교통부 보도자료, 서민금융진흥원, 취급은행 고시(§docs 문서에 URL).
수치는 2026년 기준 조사값이며 최종 인용 전 공식 고시 재확인 필요.
"""

TAX_RATE = 0.154   # 이자소득세(비과세 혜택 상실 시 적용)

PRODUCTS = {
    "future": {   # 청년미래적금 (2026.6 신규)
        "name": "청년미래적금",
        "maturity_months": 36,
        "monthly_cap": 500_000,
        "match": {"일반": 0.06, "우대": 0.12},      # 정부기여금 = 납입액 × 매칭비율
        "tax_free": True,
        "age": (19, 34),
        "income_limit": {"우대": 36_000_000, "일반": 60_000_000},
        "household_pct": {"우대": 150, "일반": 200},  # 기준 중위소득 %
        "base_annual": 0.035,                        # 계좌 기본 이자율(placeholder)
    },
    "leap": {     # 청년도약계좌 (2025 종료, 기존 가입자)
        "name": "청년도약계좌",
        "maturity_months": 60,
        "monthly_cap": 700_000,
        "match": {"일반": 0.03, "우대": 0.06},
        "tax_free": True,
        "age": (19, 34),
        "income_limit": {"우대": 24_000_000, "일반": 75_000_000},
        "household_pct": {"우대": 250, "일반": 250},
        "base_annual": 0.035,
    },
    "housing": {  # 청년 주택드림 청약통장 (2024~, 청년우대형 청약저축 후속). 출처: 국토부/취급은행 2026 고시.
        "name": "청년주택드림청약통장",
        # ★ 청약통장은 법적 만기가 없다. 엔진의 '유동성 잠금' 모델을 위해 대표 보유기간을 가정한다
        #    (목표 성격에 따라 조정 가능한 가정 — 보고서에 한계로 명시).
        "maturity_months": 24,
        "monthly_cap": 1_000_000,            # 월 납입 한도(2026: 기존 50만 → 100만 확대)
        "match": {"일반": 0.0, "우대": 0.0},  # ★ 정부 '현금매칭' 없음 (미래적금·도약계좌와 다른 점)
        "tax_free": True,                    # 이자소득 비과세(무주택 세대주 요건)
        "age": (19, 34),
        "income_limit": {"우대": 50_000_000, "일반": 50_000_000},  # 연소득 5,000만원 이하
        "household_pct": {"우대": 9999, "일반": 9999},  # 가구중위% 미적용(순자산 ~3.8억 요건은 별도 판단)
        "base_annual": 0.045,                # 우대금리 최대 4.5%(전환 후 납입분)
        # 참고(엔진 미반영 혜택): 소득공제 연 납입액 40%·최대 300만원(연 750만 납입 시 최대),
        #   주택드림 대출(최저 ~2%대) 연계. → 현금흐름 엔진으로 가치화 불가 = 한계로 명시.
    },
}


def eligibility(age, income, household_pct, product="future"):
    """가입 자격 + 우대/일반 구분."""
    p = PRODUCTS[product]
    lo, hi = p["age"]
    if not (lo <= age <= hi):
        return {"eligible": False, "tier": None}
    if income <= p["income_limit"]["우대"] and household_pct <= p["household_pct"]["우대"]:
        return {"eligible": True, "tier": "우대"}
    if income <= p["income_limit"]["일반"] and household_pct <= p["household_pct"]["일반"]:
        return {"eligible": True, "tier": "일반"}
    return {"eligible": False, "tier": None}


def _annuity_fv(C, months, annual):
    i = (1.0 + annual) ** (1.0 / 12.0) - 1.0
    if abs(i) < 1e-15:
        return C * months
    return C * (((1.0 + i) ** months - 1.0) / i)


def matured_value(monthly, months, tier, product="future"):
    """만기까지 보유 시 수령액 = 적립 원리금(비과세) + 정부기여금."""
    p = PRODUCTS[product]
    fv = _annuity_fv(monthly, months, p["base_annual"])   # 비과세이므로 이자 과세 없음
    gov = p["match"][tier] * monthly * months
    return fv + gov


def early_termination_value(monthly, months_held, product="future"):
    """중도해지 수령액 = 원금 + 이자(과세). 정부기여금 환수(미지급)."""
    p = PRODUCTS[product]
    fv = _annuity_fv(monthly, months_held, p["base_annual"])
    principal = monthly * months_held
    interest = fv - principal
    return principal + interest * (1.0 - TAX_RATE)


def usable_value_for_goal(monthly, horizon_months, tier, product="future"):
    """목표(horizon)에 쓸 수 있는 청년계좌 자금.
    만기 이상이면 정부지원 포함 만기수령액, 만기 전이면 잠금(0, 보수적)."""
    p = PRODUCTS[product]
    if horizon_months >= p["maturity_months"]:
        return matured_value(monthly, p["maturity_months"], tier, product)
    return 0.0


# ---- 납입 경로(스케줄) 기반 만기값 (2026-06 확장) -------------------------------
# accounts_locked 항목: {product, tier, balance_start, contributions:[{amount,start,end}]}
#   - 납입액이 시간에 따라 변함(증액/감액/중단) + 기존 잔액 반영.
#   - start/end는 '계좌 개설 기준 상대 월'(0=개설월), [start, end) 반열림. end=None → 만기.
#   - 겹치는 세그먼트는 뒤가 우선(스케줄 변경 의미). 월 납입은 monthly_cap으로 절단.

def _contrib_array(segments, mat, cap):
    c = [0.0] * mat
    for seg in (segments or []):
        a = min(float(seg["amount"]), cap)
        s = max(0, int(seg.get("start", 0)))
        e = seg.get("end", None)
        e = mat if e is None else min(mat, int(e))
        for t in range(s, max(s, e)):
            c[t] = a
    return c


def matured_value_path(balance_start, segments, tier, product="future"):
    """만기 보유 시 수령액 = 기존잔액 성장 + 납입경로 원리금(비과세) + 정부매칭(한도 내 납입액)."""
    p = PRODUCTS[product]
    mat = p["maturity_months"]
    cap = p["monthly_cap"]
    i = (1.0 + p["base_annual"]) ** (1.0 / 12.0) - 1.0
    c = _contrib_array(segments, mat, cap)
    fv_contrib = sum(c[t] * (1.0 + i) ** (mat - 1 - t) for t in range(mat))
    fv_balance = float(balance_start) * (1.0 + i) ** mat
    gov = p["match"][tier] * sum(c)
    return fv_balance + fv_contrib + gov


def usable_value_for_goal_path(balance_start, segments, horizon_months, tier, product="future"):
    """목표(horizon)에 쓸 수 있는 청년계좌 자금: 만기 이상이면 만기수령액, 만기 전이면 잠금(0)."""
    p = PRODUCTS[product]
    if horizon_months >= p["maturity_months"]:
        return matured_value_path(balance_start, segments, tier, product)
    return 0.0
