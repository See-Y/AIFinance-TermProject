# -*- coding: utf-8 -*-
"""DSL v2 검증 상수."""
from datetime import date

TODAY = date(2026, 6, 12)
DAYS_PER_MONTH = 30.44

HORIZON_MAX_MONTHS = 120        # 0 < HORIZON <= 120
CONTRIB_MAX = None              # 월 저축 상한(None=무제한; 정책상품 한도 적용 시 설정)
RISK_LEVELS = ("low", "mid", "high")
DEFAULT_RISK = "mid"

# ---- 엔진(환경) 파라미터 ----
# 연환산 (mu, sigma, 유동성 만기[개월]). 청년계좌는 ~5년(60개월) 잠금.
# 아래는 fallback PLACEHOLDER. calibrate.py 실행 시 data/v2/calibrated_params.json이
# 생성되고, 하단 로더가 자동 반영(mu=CMA 인용, Sigma=Ledoit-Wolf). 파일 없으면 placeholder 유지.
ASSETS_ANNUAL = {
    "deposit": {"mu": 0.035, "sigma": 0.005, "liquidity_months": 0},
    "youth":   {"mu": 0.060, "sigma": 0.000, "liquidity_months": 60},
    "bond":    {"mu": 0.045, "sigma": 0.050, "liquidity_months": 0},
    "stock":   {"mu": 0.080, "sigma": 0.180, "liquidity_months": 0},
}
# 거래 프론티어 구성 자산(청년계좌는 잠금이라 제외; 엔진 레벨 유동성으로 별도 처리)
TRADABLE = ["deposit", "bond", "stock"]
CORR = {("bond", "stock"): 0.2}     # 명시 안 된 쌍은 0

RISK_SIGMA_BUDGET = {"low": 0.02, "mid": 0.08, "high": 0.18}

REACH_THRESHOLD = 0.90              # P>=0.90 달성가능
COND_THRESHOLD = 0.50              # 0.50<=P<0.90 조건부, P<0.50 비현실적

CALIBRATED = False                  # calibrated_params.json 로드 성공 시 True


def _load_calibrated():
    """data/v2/calibrated_params.json이 있으면 ASSETS_ANNUAL/TRADABLE/CORR를 덮어쓴다."""
    global ASSETS_ANNUAL, TRADABLE, CORR, CALIBRATED
    import os
    import json
    path = os.path.join(os.path.dirname(__file__), "..", "..",
                        "data", "v2", "calibrated_params.json")
    if not os.path.exists(path):
        return
    try:
        with open(path, encoding="utf-8") as f:
            p = json.load(f)
    except Exception:
        return
    if "ASSETS_ANNUAL" in p:
        ASSETS_ANNUAL = p["ASSETS_ANNUAL"]
    if "TRADABLE" in p:
        TRADABLE = p["TRADABLE"]
    if "CORR" in p:
        CORR = {tuple(k.split(",")): v for k, v in p["CORR"].items()}
    CALIBRATED = True


_load_calibrated()
