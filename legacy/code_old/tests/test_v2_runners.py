# -*- coding: utf-8 -*-
"""3-arm·번역 러너 plumbing (mock generate)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "experiments"))
import run_3arm, run_translation


def _mock(p):
    if "판정:" in p:
        return "비현실적"
    if "JSON:" in p:
        return '{"start":2000000,"contrib":0,"goals":[{"target":20000000,"horizon":6,"priority":1}],"risk":"mid"}'
    return 'GOAL "g" TARGET 20000000 KRW HORIZON 6 PRIORITY 1\nWEALTH START 2000000 KRW'


def test_run_3arm_structure():
    res = run_3arm.run(_mock, limit=5)
    assert res["n"] == 5
    for arm in ("A_plain", "B_direct", "C_ours"):
        a = res[arm]
        assert 0 <= a["accuracy"] <= 1
        assert a["ci"][0] <= a["ci"][1]
        assert "macro_f1" in a
    assert "p_value" in res["mcnemar_C_vs_A"]


def test_run_translation_structure():
    res = run_translation.run(_mock, limit=5)
    assert res["n"] == 5
    assert 0 <= res["exact_match"] <= 1
    assert 0 <= res["dsl_valid_rate"] <= 1
    assert set(["goals", "start", "contrib", "risk", "expenses"]).issubset(res["slot_accuracy"])
