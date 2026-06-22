# -*- coding: utf-8 -*-
import json
import numpy as np
from experiment.run_a import run_a
from experiment.run_b import run_b
from dataset.sample import sample_schema


def _schema(seed=1, **f):
    base = {"n_goals": 1, "locked": 0, "expenses": 1, "incomes": 1, "pref": "none"}
    base.update(f)
    return sample_schema(base, np.random.default_rng(seed))


def test_run_a_parses_goals():
    gen = lambda p: '{"goals":[{"label":"전세","E_ratio":0.8,"P_full":0.3},{"label":"여행","E_ratio":1.0,"P_full":1.0}]}'
    r = run_a("상담글", gen)
    assert r["answer"][0]["label"] == "전세" and r["answer"][0]["E_ratio"] == 0.8
    assert len(r["answer"]) == 2


def test_run_a_lenient_codefence():
    gen = lambda p: '```json\n{"goals":[{"label":"x","E_ratio":0.5,"P_full":0.1}]}\n```'
    assert len(run_a("nl", gen)["answer"]) == 1


def test_run_a_garbage_yields_empty():
    gen = lambda p: "죄송합니다 잘 모르겠어요"
    assert run_a("nl", gen)["answer"] == []


def test_run_b_valid_schema_runs_dp():
    s = _schema()
    gen = lambda p: json.dumps(s, ensure_ascii=False)
    r = run_b("nl", gen, imax=200)
    assert r["exec_ok"] is True
    assert r["answer"][0]["E_ratio"] is not None and r["answer"][0]["P_full"] is not None


def test_run_b_parse_fail_no_correct():
    gen = lambda p: "그냥 횡설수설 JSON 아님"
    r = run_b("nl", gen, self_correct=False, imax=200)
    assert r["exec_ok"] is False and r["answer"] is None


def test_run_b_invalid_schema_caught():
    s = _schema(); s["goals"] = []      # 유효성 실패
    gen = lambda p: json.dumps(s, ensure_ascii=False)
    r = run_b("nl", gen, self_correct=False, imax=200)
    assert r["exec_ok"] is False
    assert any("goals" in e for e in r["errors"])


def test_run_b_self_correct_recovers():
    s = _schema(seed=5)
    seq = ["깨진 출력 (JSON 아님)", json.dumps(s, ensure_ascii=False)]
    def gen(p):
        return seq.pop(0)
    r = run_b("nl", gen, self_correct=True, max_iter=3, imax=200)
    assert r["exec_ok"] is True and r["iters"] == 1


def test_run_b_self_correct_exhausts():
    seq = ["엉터리"] * 10
    def gen(p):
        return seq.pop(0)
    r = run_b("nl", gen, self_correct=True, max_iter=3, imax=200)
    assert r["exec_ok"] is False and r["iters"] == 3


def test_run_b_handles_null_start_no_crash():
    s = _schema(seed=1, locked=1)
    if s["accounts_locked"]:
        s["accounts_locked"][0]["contributions"][0]["start"] = None   # LLM이 null 준 상황
    gen = lambda p: json.dumps(s, ensure_ascii=False)
    r = run_b("nl", gen, imax=200)
    assert r["exec_ok"] is True            # 크래시 없이 실행
