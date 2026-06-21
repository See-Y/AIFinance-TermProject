# -*- coding: utf-8 -*-
"""파이프라인 -> 엔진 연결: 검증된 DSL을 진단까지."""
import pytest
from v2.pipeline import process_and_diagnose

VALID = ('GOAL "travel" TARGET 4000000 KRW HORIZON 12 PRIORITY 2\n'
         'GOAL "jeonse" TARGET 30000000 KRW HORIZON 36 PRIORITY 1\n'
         'WEALTH START 5000000 KRW CONTRIB 800000 KRW/month\nRISK low')
BAD = 'GOAL "a" TARGET 1000 KRW HORIZON 999 PRIORITY 1\nWEALTH START 100 KRW'
NEED = 'GOAL "a" TARGET ? KRW HORIZON 12 PRIORITY 1\nWEALTH START 500000 KRW'


def test_valid_gets_diagnosis():
    r = process_and_diagnose("목표", lambda t, p=None: VALID)
    assert r["status"] == "valid"
    assert r["diagnosis"] is not None
    assert r["diagnosis"]["status"] == "ok"
    labels = {g["label"] for g in r["diagnosis"]["goals"]}
    assert labels == {"travel", "jeonse"}
    for g in r["diagnosis"]["goals"]:
        assert g["verdict"] in ("달성가능", "조건부가능", "비현실적")


def test_needs_clarification_no_diagnosis():
    r = process_and_diagnose("x", lambda t, p=None: NEED)
    assert r["status"] == "needs_clarification" and r["diagnosis"] is None


def test_exhausted_no_diagnosis():
    r = process_and_diagnose("x", lambda t, p=None: BAD, max_iters=2)
    assert r["status"] == "exhausted" and r["diagnosis"] is None


def test_youth_passthrough_to_engine():
    r = process_and_diagnose("목표", lambda t, p=None: VALID,
                             youth={"monthly": 500000, "tier": "일반"})
    assert r["diagnosis"]["status"] == "ok"
