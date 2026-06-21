# -*- coding: utf-8 -*-
"""엔진 환경 파라미터 캘리브레이션 (option B: 부분 실제 캘리브레이션).

목적: placeholder로 손으로 찍던 (mu, sigma, corr)를 근거 있는 값으로 교체한다.
  - mu(기대수익) : 공표 CMA/공식 고시에서 '인용'한 상수(아래 CMA_MU). 과거평균을 쓰지 않는다
                   (Chopra-Ziemba: mu 추정오차가 결과를 지배 → 보수적 공표값이 안전).
  - Sigma(공분산): 실제 KOSPI(주식) + 국고채 ETF(채권) 월수익률에 **Ledoit-Wolf 수축** 적용.
                   표본공분산은 노이즈가 커 불안정 → 안정 타깃으로 수축해 신뢰도↑.

산출물: data/calibrated_params.json  (config.py가 있으면 자동 로드, 없으면 placeholder 유지)

실행(네트워크 되는 사용자 머신에서):
    pip install finance-datareader scikit-learn pandas numpy
    PYTHONPATH=code python3 -m core.calibrate
    # 채권 ETF 티커를 바꾸려면:  PYTHONPATH=code python3 -m core.calibrate --bond 152380 --years 10

주의: 시장데이터 다운로드가 필요하므로 인터넷 연결이 있는 환경에서 실행한다.
"""
import os
import sys
import json
import argparse
from datetime import date

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "data", "calibrated_params.json")

# ───────────────────────────────────────────────────────────────────────────
# 1) mu: 공표 CMA / 공식 고시에서 인용한 '연환산 기대수익률'(KRW, 명목).
#    ※ 제출 전 각 값의 1차 출처를 보고서 References에 확정 인용할 것.
#    아래는 합리적 기본값(2025~2026 한국 기준). 필요시 수정.
CMA_MU = {
    # 자산        : (mu_annual, 출처_메모)
    "deposit": (0.030, "한국은행 기준금리/시중 1년 정기예금 금리 수준(2025-26)"),
    "youth":   (0.060, "청년미래적금 정부기여+비과세 반영 실효수익(youth.py PRODUCTS)"),
    "bond":    (0.032, "국고채 10년 만기수익률 수준(2025-26, 기획재정부/KOFIA)"),
    "stock":   (0.075, "신흥국/한국 주식 장기 기대수익(JPM 2026 LTCMA EM equity ~7.7% 등)"),
}

# 유동성 만기(개월): 청년계좌만 장기잠금. dp/engine이 현금흐름 매칭에 사용.
LIQUIDITY_MONTHS = {"deposit": 0, "youth": 60, "bond": 0, "stock": 0}

# 위험 자산(실데이터 Sigma 추정 대상). deposit/youth는 무위험 근사(sigma=0).
RISKY = ["bond", "stock"]

# 기본 데이터 소스 티커(FinanceDataReader 기준)
DEFAULT_TICKERS = {
    "stock": "KS11",     # KOSPI 지수
    "bond": "148070",    # KOSEF 국고채10년 ETF (채권 총수익 프록시; --bond로 교체 가능)
}


def _download_monthly_returns(tickers, years):
    """FinanceDataReader로 월말 종가 → 월 단순수익률 DataFrame. 실패 시 안내."""
    try:
        import FinanceDataReader as fdr
        import pandas as pd
    except ImportError:
        sys.exit("[설치 필요] pip install finance-datareader pandas scikit-learn")

    start = f"{date.today().year - years}-01-01"
    series = {}
    for name, tk in tickers.items():
        df = fdr.DataReader(tk, start)
        if df is None or df.empty or "Close" not in df:
            sys.exit(f"[다운로드 실패] {name}({tk}) 데이터를 못 받았습니다. 티커를 확인하세요.")
        m = df["Close"].resample("ME").last()
        series[name] = m
    px = pd.concat(series, axis=1).dropna()
    rets = px.pct_change().dropna()
    return rets  # columns = RISKY 순서가 아닐 수 있음 → 호출부에서 정렬


def _ledoit_wolf(returns_2d):
    """월수익률 행렬(LedoitWolf) → (수축공분산, 표본공분산, 수축강도)."""
    from sklearn.covariance import LedoitWolf
    lw = LedoitWolf().fit(returns_2d)
    sample = np.cov(returns_2d, rowvar=False)
    return lw.covariance_, sample, float(lw.shrinkage_)


def calibrate(bond_ticker=None, years=10):
    tickers = dict(DEFAULT_TICKERS)
    if bond_ticker:
        tickers["bond"] = bond_ticker

    print(f"[1/4] 시장데이터 다운로드 (최근 {years}년, 월수익률): {tickers}")
    rets = _download_monthly_returns(tickers, years)
    rets = rets[RISKY]                       # 열 순서 고정: [bond, stock]
    n_obs = len(rets)
    print(f"      관측치 {n_obs}개월  ({rets.index.min().date()} ~ {rets.index.max().date()})")

    print("[2/4] Ledoit-Wolf 공분산 수축 추정")
    R = rets.values
    lw_cov_m, samp_cov_m, shrink = _ledoit_wolf(R)
    lw_cov_a = lw_cov_m * 12.0               # 월→연 환산
    samp_cov_a = samp_cov_m * 12.0
    sig_lw = np.sqrt(np.diag(lw_cov_a))      # [bond, stock] 연 변동성
    sig_samp = np.sqrt(np.diag(samp_cov_a))
    rho_lw = lw_cov_a[0, 1] / (sig_lw[0] * sig_lw[1])
    rho_samp = samp_cov_a[0, 1] / (sig_samp[0] * sig_samp[1])
    cond_lw = float(np.linalg.cond(lw_cov_a))
    cond_samp = float(np.linalg.cond(samp_cov_a))

    print("[3/4] 파라미터 조립 (mu=CMA 인용, sigma/corr=Ledoit-Wolf)")
    assets_annual = {}
    for a in ("deposit", "youth", "bond", "stock"):
        mu = CMA_MU[a][0]
        if a in RISKY:
            sig = float(sig_lw[RISKY.index(a)])
        else:
            sig = 0.0                        # 무위험 근사
        assets_annual[a] = {"mu": round(mu, 6),
                            "sigma": round(sig, 6),
                            "liquidity_months": LIQUIDITY_MONTHS[a]}
    corr = {"bond,stock": round(float(rho_lw), 6)}

    params = {
        "_meta": {
            "method": "mu=CMA(인용 상수), Sigma=Ledoit-Wolf shrinkage on real monthly returns",
            "generated": str(date.today()),
            "tickers": tickers,
            "n_months": int(n_obs),
            "shrinkage_intensity": round(shrink, 4),
            "mu_sources": {a: CMA_MU[a][1] for a in CMA_MU},
        },
        "ASSETS_ANNUAL": assets_annual,
        "TRADABLE": ["deposit", "bond", "stock"],
        "CORR": corr,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(params, f, ensure_ascii=False, indent=2)

    # ── 리포트 ──────────────────────────────────────────────────────────
    print("[4/4] 저장 완료 →", os.path.relpath(OUT, os.path.join(HERE, "..", "..")))
    print("\n================ 캘리브레이션 리포트 ================")
    print(f"수축강도(shrinkage) = {shrink:.3f}  (0=표본공분산, 1=완전수축)")
    print(f"조건수(condition number): 표본 {cond_samp:.1f} → 수축 {cond_lw:.1f}  (작을수록 안정)")
    print("                 표본(raw)     →   Ledoit-Wolf")
    print(f"  채권 sigma      {sig_samp[0]:.4f}      →   {sig_lw[0]:.4f}")
    print(f"  주식 sigma      {sig_samp[1]:.4f}      →   {sig_lw[1]:.4f}")
    print(f"  상관(bond,stock){rho_samp:+.3f}        →   {rho_lw:+.3f}")
    print("  mu(연, CMA 인용):", {a: assets_annual[a]["mu"] for a in assets_annual})
    print("\n다음 단계: gold 라벨 재생성 → 실험 실행 (config가 이 파일을 자동 로드).")
    print("====================================================")
    return params


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--bond", default=None, help="채권 ETF 티커(기본 148070 KOSEF 국고채10년)")
    ap.add_argument("--years", type=int, default=10, help="추정에 쓸 과거 연수(기본 10)")
    args = ap.parse_args()
    calibrate(bond_ticker=args.bond, years=args.years)
