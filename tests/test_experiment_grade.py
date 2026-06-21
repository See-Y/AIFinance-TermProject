# -*- coding: utf-8 -*-
from experiment.grade import grade_case

GOLD = [{"label": "전세", "E_ratio": 0.80, "P_full": 0.30},
        {"label": "여행", "E_ratio": 1.00, "P_full": 1.00}]


def test_exact_match_is_SA():
    r = grade_case(GOLD, GOLD)
    assert r["case_SA"] is True
    assert all(g["SA"] for g in r["goals"])


def test_within_tau():
    pred = [{"label": "전세", "E_ratio": 0.83, "P_full": 0.34},
            {"label": "여행", "E_ratio": 0.97, "P_full": 0.96}]
    assert grade_case(pred, GOLD, tau=0.05)["case_SA"] is True


def test_beyond_tau_fails():
    pred = [{"label": "전세", "E_ratio": 0.60, "P_full": 0.30},  # dE=0.20 > τ
            {"label": "여행", "E_ratio": 1.00, "P_full": 1.00}]
    r = grade_case(pred, GOLD, tau=0.05)
    assert r["case_SA"] is False


def test_missing_goal_is_fail():
    pred = [{"label": "전세", "E_ratio": 0.80, "P_full": 0.30}]   # 여행 누락
    r = grade_case(pred, GOLD)
    assert r["case_SA"] is False
    assert any(g["label"] == "여행" and not g["matched"] for g in r["goals"])


def test_over_optimism_sign():
    pred = [{"label": "전세", "E_ratio": 0.90, "P_full": 0.50},
            {"label": "여행", "E_ratio": 1.00, "P_full": 1.00}]
    r = grade_case(pred, GOLD)
    jeon = next(g for g in r["goals"] if g["label"] == "전세")
    assert jeon["over_E"] > 0 and jeon["over_P"] > 0   # 예측이 정답보다 낙관


def test_nonnumeric_pred_fails():
    pred = [{"label": "전세", "E_ratio": "몰라요", "P_full": None},
            {"label": "여행", "E_ratio": 1.0, "P_full": 1.0}]
    assert grade_case(pred, GOLD)["case_SA"] is False
