# -*- coding: utf-8 -*-
import pytest
from v2.arms import arm_plain, arm_direct, arm_ours, parse_verdict

INFEASIBLE = "200만원밖에 없는데 6개월 안에 2천만원 만들고 싶어요"
FEASIBLE_DSL = ('GOAL "a" TARGET 1000000 KRW HORIZON 12 PRIORITY 1\n'
                'WEALTH START 5000000 KRW')
BAD_DSL = 'GOAL "a" TARGET 1000 KRW HORIZON 999 PRIORITY 1\nWEALTH START 100 KRW'


def test_parse_verdict():
    assert parse_verdict("판정: 비현실적") == "비현실적"
    assert parse_verdict("이건 달성가능합니다") == "달성가능"
    assert parse_verdict("불가능합니다") == "비현실적"


def test_arm_plain_reads_llm_verdict():
    assert arm_plain(INFEASIBLE, lambda p: "비현실적") == "비현실적"
    assert arm_plain(INFEASIBLE, lambda p: "조건부가능") == "조건부가능"


def test_arm_direct_extracts_params_to_engine():
    # LLM이 파라미터 JSON 직접 추출 -> 엔진 (DSL/validator/자가수정 없음)
    js = '{"start":2000000,"contrib":0,"goals":[{"target":20000000,"horizon":6,"priority":1}],"risk":"mid"}'
    assert arm_direct(INFEASIBLE, lambda p: js) == "비현실적"


def test_arm_direct_malformed_falls_back():
    assert arm_direct(INFEASIBLE, lambda p: "죄송 모르겠어요") == "비현실적"


def test_arm_ours_full_pipeline():
    # translate가 유효 DSL 내면 정상 판정
    assert arm_ours("x", lambda p: FEASIBLE_DSL) == "달성가능"


def test_arm_ours_exhausted_returns_none():
    assert arm_ours("x", lambda p: BAD_DSL) is None
