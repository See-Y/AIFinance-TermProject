# -*- coding: utf-8 -*-
import pytest
from core import youth


def test_eligibility_woodae():
    e = youth.eligibility(25, 30_000_000, 150)
    assert e["eligible"] and e["tier"] == "우대"


def test_eligibility_ilban():
    e = youth.eligibility(25, 50_000_000, 180)
    assert e["eligible"] and e["tier"] == "일반"


def test_ineligible_income_too_high():
    assert not youth.eligibility(25, 70_000_000, 200)["eligible"]


def test_ineligible_age():
    assert not youth.eligibility(40, 30_000_000, 100)["eligible"]


def test_matured_value_includes_gov_match():
    monthly, months = 500_000, 36
    principal = monthly * months
    mv = youth.matured_value(monthly, months, "일반")
    assert mv > principal                      # 이자 + 정부기여금
    assert youth.matured_value(monthly, months, "우대") > mv   # 우대(12%) > 일반(6%)


def test_early_termination_less_than_matured():
    monthly = 500_000
    et = youth.early_termination_value(monthly, 12)
    mv = youth.matured_value(monthly, 36, "일반")
    assert et < mv                              # 정부기여금 환수 + 비과세 상실


def test_usable_value_locked_before_maturity():
    # 만기(36개월) 전 목표에는 자금 미인정(잠금), 만기 이상이면 만기수령액
    assert youth.usable_value_for_goal(500_000, 12, "일반") == 0.0
    assert youth.usable_value_for_goal(500_000, 36, "일반") > 0.0


def test_monthly_cap_500k():
    assert youth.PRODUCTS["future"]["monthly_cap"] == 500_000
    assert youth.PRODUCTS["future"]["maturity_months"] == 36
