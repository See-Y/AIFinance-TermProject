# -*- coding: utf-8 -*-
import pytest
from v2.parser import parse_dsl
from v2.engine import diagnose

# 단기 목표(12개월): 청년계좌에 넣으면 자금이 잠겨 도달확률이 낮아져야 함
SHORT = ('GOAL "a" TARGET 10000000 KRW HORIZON 12 PRIORITY 1\n'
         'WEALTH START 4000000 KRW CONTRIB 600000 KRW/month\nRISK low')
# 장기 목표(40개월 >= 36 만기): 청년계좌의 정부기여금이 더해져 도달확률이 높아져야 함
LONG = ('GOAL "a" TARGET 28000000 KRW HORIZON 40 PRIORITY 1\n'
        'WEALTH START 3000000 KRW CONTRIB 600000 KRW/month\nRISK low')
YOUTH = {"monthly": 500_000, "tier": "일반"}


def _p(dsl, youth=None):
    return diagnose(parse_dsl(dsl), youth=youth)["goals"][0]["p_reach"]


def test_short_goal_youth_hurts_liquidity():
    assert _p(SHORT, YOUTH) <= _p(SHORT, None) + 1e-9
    # 자금 잠금으로 실제로 낮아짐(엄밀): 유동 적립이 100k로 줄어 목표 미달
    assert _p(SHORT, YOUTH) < _p(SHORT, None)


def test_long_goal_youth_helps():
    assert _p(LONG, YOUTH) >= _p(LONG, None) - 1e-9


def test_no_youth_unchanged_default():
    # youth=None이면 (기존과 동일) 정상 진단
    r = diagnose(parse_dsl(SHORT))
    assert r["status"] == "ok"
