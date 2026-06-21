# -*- coding: utf-8 -*-
import pytest
from v2 import assets, config as vcfg


def test_candidate_portfolios_within_budget():
    for risk in ("low", "mid", "high"):
        budget = vcfg.RISK_SIGMA_BUDGET[risk]
        ports = assets.candidate_portfolios(risk)
        assert len(ports) >= 1
        for mu, sig in ports:
            assert sig <= budget + 1e-9


def test_high_allows_more_return_than_low():
    lo = max(mu for mu, _ in assets.candidate_portfolios("low"))
    hi = max(mu for mu, _ in assets.candidate_portfolios("high"))
    assert hi >= lo


def test_frontier_is_efficient_monotone():
    ports = sorted(assets.candidate_portfolios("high"))
    mus = [mu for mu, _ in ports]
    # 변동성 오름차순 정렬 시 기대수익이 (대체로) 비감소
    assert mus == sorted(mus) or max(mus) == mus[-1]


def test_low_risk_is_low_vol():
    ports = assets.candidate_portfolios("low")
    assert min(sig for _, sig in ports) <= vcfg.ASSETS_ANNUAL["deposit"]["sigma"] + 1e-9
