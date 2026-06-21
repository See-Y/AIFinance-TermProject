# -*- coding: utf-8 -*-
"""SLM 어댑터: 문법 프롬프트 + DSL 추출 + 주입형 generate."""
import pytest
from v2.slm import build_prompt, extract_dsl, make_translator
from v2.pipeline import process

VALID = ('GOAL "a" TARGET 1000000 KRW HORIZON 12 PRIORITY 1\n'
         'WEALTH START 500000 KRW CONTRIB 100000 KRW/month')
BAD = 'GOAL "a" TARGET 1000 KRW HORIZON 999 PRIORITY 1\nWEALTH START 100 KRW'


def test_extract_dsl_strips_noise():
    raw = "다음과 같습니다:\n```\nGOAL \"a\" TARGET 100 KRW HORIZON 6 PRIORITY 1\nWEALTH START 50 KRW\n```\n설명 끝."
    out = extract_dsl(raw)
    assert out == 'GOAL "a" TARGET 100 KRW HORIZON 6 PRIORITY 1\nWEALTH START 50 KRW'


def test_build_prompt_contains_grammar_and_input():
    p = build_prompt("내년에 1000만원 모으고 싶어요")
    assert "GOAL" in p and "WEALTH" in p
    assert "내년에 1000만원" in p


def test_build_prompt_includes_feedback_on_retry():
    patches = [{"error_class": "RANGE", "invalid_token": "HORIZON 999",
                "constraint": "0<HORIZON<=120", "instruction": "기간을 범위 내로 정정하세요."}]
    p = build_prompt("x", patches)
    assert "기간을 범위 내로 정정" in p and "HORIZON 999" in p


def test_make_translator_with_fake_generate():
    translate = make_translator(lambda prompt: "```\n" + VALID + "\n```")
    assert translate("아무거나") == VALID


def test_end_to_end_with_fake_slm_self_correction():
    # 피드백 마커가 프롬프트에 있으면 VALID, 없으면 BAD를 내는 가짜 SLM
    def fake_gen(prompt):
        return VALID if "[오류 피드백]" in prompt else BAD
    translate = make_translator(fake_gen)
    r = process("내 목표", translate)
    assert r["status"] == "valid" and r["iters"] >= 1
