# -*- coding: utf-8 -*-
"""다중시드 집계(agg_runs) + 통합 러너(run_multiseed) 점검 — mock 기반."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "code"))
sys.path.insert(0, os.path.join(HERE, "..", "experiments"))
from v2 import metrics as M


def test_agg_runs_mean_std():
    runs = [{"x": 0.8, "y": 1.0}, {"x": 0.6, "y": 1.0}, {"x": 0.7, "y": 1.0}]
    agg = M.agg_runs(runs)
    assert abs(agg["x"]["mean"] - 0.7) < 1e-9
    assert agg["x"]["std"] > 0          # 변동 있음
    assert agg["y"]["std"] == 0.0       # 동일값 → std 0
    assert agg["x"]["vals"] == [0.8, 0.6, 0.7]


def test_agg_runs_single():
    agg = M.agg_runs([{"x": 0.5}])
    assert agg["x"]["mean"] == 0.5
    assert agg["x"]["std"] == 0.0


def test_run_multiseed_mock_adv():
    import run_multiseed
    res = run_multiseed.run("mock", dataset="adv", seeds=2)
    assert res["n"] >= 40
    assert len(res["per_seed"]) == 2
    a = res["agg"]
    for k in ("A_acc", "B_acc", "C_acc", "A_unsafe", "C_unsafe", "tr_EM", "tr_EX", "tr_validDSL"):
        assert k in a
        assert 0.0 <= a[k]["mean"] <= 1.0
    # mock은 결정론 → 시드 간 std 0
    assert a["A_acc"]["std"] == 0.0


def test_run_multiseed_mock_main_smoke():
    import run_multiseed
    res = run_multiseed.run("mock", dataset="main", seeds=1)
    assert res["n"] >= 100        # nl.jsonl 300
    assert "C_acc" in res["agg"]
