# -*- coding: utf-8 -*-
"""전체 플로우: 입력 -> (translate) -> 파싱 -> validator -> 자가수정.
translate는 주입형(지금은 mock, 나중에 SLM). 엔진 연결은 제외.
"""
import pytest
from v2.pipeline import process, run_dataset

VALID = ('GOAL "a" TARGET 1000000 KRW HORIZON 12 PRIORITY 1\n'
         'WEALTH START 500000 KRW CONTRIB 100000 KRW/month')
BAD = ('GOAL "a" TARGET 1000000 KRW HORIZON 240 PRIORITY 1\n'   # horizon out of range
       'WEALTH START 500000 KRW')
NEED = ('GOAL "a" TARGET ? KRW HORIZON 12 PRIORITY 1\n'
        'WEALTH START 500000 KRW')


def test_process_valid():
    r = process("내 재무 목표", lambda text, patches=None: VALID)
    assert r["status"] == "valid"
    assert r["input"] == "내 재무 목표"
    assert r["parsed"]["goals"][0]["target"] == 1000000
    assert "validation" in r and r["validation"]["ok"]


def test_process_fix_on_retry():
    def tr(text, patches=None):
        return VALID if patches else BAD     # 첫 시도 BAD, 피드백 받으면 VALID
    r = process("x", tr)
    assert r["status"] == "valid" and r["iters"] >= 1


def test_process_needs_clarification():
    r = process("x", lambda text, patches=None: NEED)
    assert r["status"] == "needs_clarification"
    assert "goal[0].target" in r["parsed"]["needs_clarification"]


def test_process_exhausted():
    r = process("x", lambda text, patches=None: BAD, max_iters=2)
    assert r["status"] == "exhausted"
    assert r["iters"] == 2


def test_translate_receives_text_and_patches():
    seen = {}
    def tr(text, patches=None):
        seen["text"] = text
        if patches is not None:
            seen["patches"] = patches
        return VALID if patches else BAD
    process("내 문장", tr)
    assert seen["text"] == "내 문장"
    assert seen.get("patches")            # 재시도 시 patches 전달됨


def test_run_dataset_batch():
    recs = [{"input": "a"}, {"input": "b"}, {"input": "c"}]
    out = run_dataset(recs, lambda text, patches=None: VALID)
    assert len(out) == 3
    assert all(o["status"] == "valid" for o in out)
    assert [o["input"] for o in out] == ["a", "b", "c"]


def test_result_has_full_flow_fields():
    r = process("x", lambda text, patches=None: VALID)
    for k in ("input", "status", "final_dsl", "parsed", "validation", "history", "iters"):
        assert k in r
