# -*- coding: utf-8 -*-
import pytest
from v2.gen_verify import korean_number_to_int, extract_amounts, verify_paraphrase


@pytest.mark.parametrize("s,expected", [
    ("3천만", 30_000_000),
    ("삼천만", 30_000_000),
    ("500만", 5_000_000),
    ("오백만", 5_000_000),
    ("1억", 100_000_000),
    ("1억2천만", 120_000_000),
    ("80만", 800_000),
    ("3,000만", 30_000_000),
    ("30000000", 30_000_000),
])
def test_korean_number_to_int(s, expected):
    assert korean_number_to_int(s) == expected


def test_extract_amounts_mixed():
    txt = "전세 3천만원이랑 여행 500만원, 매달 80만원 저축, 12개월 안에"
    amts = extract_amounts(txt)
    assert 30_000_000 in amts and 5_000_000 in amts and 800_000 in amts
    assert 12 not in amts          # 기간 숫자는 금액 아님


def test_extract_amounts_comma_and_won():
    amts = extract_amounts("목표는 30000000원, 보유 3,000만원")
    assert 30_000_000 in amts


def test_verify_paraphrase_faithful():
    scenario = {"wealth": {"start": 5_000_000, "contrib": 800_000},
                "goals": [{"label": "travel", "target": 4_000_000, "horizon_months": 12, "priority": 1}],
                "expenses": []}
    txt = "지금 500만원 있고 매달 80만원 저축해서 1년 안에 여행자금 400만원 모으고 싶어요"
    r = verify_paraphrase(txt, scenario)
    assert r["ok"] and r["missing"] == []


def test_verify_paraphrase_detects_drift():
    scenario = {"wealth": {"start": 5_000_000, "contrib": 800_000},
                "goals": [{"label": "travel", "target": 4_000_000, "horizon_months": 12, "priority": 1}],
                "expenses": []}
    txt = "지금 500만원 있고 매달 80만원 저축해서 여행자금 900만원 모으고 싶어요"  # 400->900 드리프트
    r = verify_paraphrase(txt, scenario)
    assert not r["ok"] and 4_000_000 in r["missing"]
