# -*- coding: utf-8 -*-
"""TDD: 청년계좌 만기값을 '실제 납입경로'에서 계산 (잔액 + 세그먼트, 증액/감액/중단)."""
from core import youth as Y


def test_regression_constant_equals_old():
    # 잔액0 + 만기까지 일정 납입 = 기존 matured_value (회귀)
    mat = Y.PRODUCTS["future"]["maturity_months"]
    new = Y.matured_value_path(0, [{"amount": 400_000, "start": 0, "end": mat}], "일반", "future")
    old = Y.matured_value(400_000, mat, "일반", "future")
    assert abs(new - old) < 1.0


def test_increase_between_constants():
    mat = Y.PRODUCTS["future"]["maturity_months"]
    lo = Y.matured_value_path(0, [{"amount": 300_000, "start": 0, "end": mat}], "일반", "future")
    hi = Y.matured_value_path(0, [{"amount": 500_000, "start": 0, "end": mat}], "일반", "future")
    mix = Y.matured_value_path(0, [{"amount": 300_000, "start": 0, "end": 18},
                                   {"amount": 500_000, "start": 18, "end": mat}], "일반", "future")
    assert lo < mix < hi


def test_stop_early_less_than_full():
    mat = Y.PRODUCTS["future"]["maturity_months"]
    full = Y.matured_value_path(0, [{"amount": 500_000, "start": 0, "end": mat}], "일반", "future")
    stop = Y.matured_value_path(0, [{"amount": 500_000, "start": 0, "end": 18}], "일반", "future")
    assert stop < full and stop > 0


def test_balance_start_adds_grown():
    mat = Y.PRODUCTS["future"]["maturity_months"]
    base = Y.matured_value_path(0, [{"amount": 300_000, "start": 0, "end": mat}], "일반", "future")
    withbal = Y.matured_value_path(5_000_000, [{"amount": 300_000, "start": 0, "end": mat}], "일반", "future")
    assert withbal > base + 5_000_000          # 잔액이 이자까지 붙어 성장


def test_monthly_cap_enforced():
    mat = Y.PRODUCTS["future"]["maturity_months"]
    cap = Y.PRODUCTS["future"]["monthly_cap"]
    over = Y.matured_value_path(0, [{"amount": cap * 3, "start": 0, "end": mat}], "일반", "future")
    atcap = Y.matured_value_path(0, [{"amount": cap, "start": 0, "end": mat}], "일반", "future")
    assert abs(over - atcap) < 1.0             # 한도 초과분 무시


def test_housing_no_gov_match():
    mat = Y.PRODUCTS["housing"]["maturity_months"]
    v = Y.matured_value_path(0, [{"amount": 400_000, "start": 0, "end": mat}], "일반", "housing")
    fv_only = Y._annuity_fv(400_000, mat, Y.PRODUCTS["housing"]["base_annual"])
    assert abs(v - fv_only) < 1.0              # 현금매칭 0 → 원리금만


def test_usable_locked_before_maturity():
    segs = [{"amount": 400_000, "start": 0, "end": 36}]
    assert Y.usable_value_for_goal_path(0, segs, 12, "일반", "future") == 0.0      # 만기 전 잠금
    assert Y.usable_value_for_goal_path(0, segs, 40, "일반", "future") > 0.0       # 만기 후 사용


def test_path_null_start_end_treated_as_full():
    mat = Y.PRODUCTS["future"]["maturity_months"]
    v = Y.matured_value_path(0, [{"amount": 300_000, "start": None, "end": None}], "일반", "future")
    full = Y.matured_value_path(0, [{"amount": 300_000, "start": 0, "end": mat}], "일반", "future")
    assert abs(v - full) < 1.0
