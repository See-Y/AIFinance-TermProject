# -*- coding: utf-8 -*-
import json
import numpy as np
from dataset.sample import sample_schema
from dataset.gold import gold as gold_fn
from experiment.run import run_case, run_experiment
from experiment.analyze import summary, by_group, mcnemar, bootstrap_ci_sa_diff

IMAX = 200


def _case(seed=1):
    s = sample_schema({"n_goals": 1, "locked": 0, "expenses": 1, "incomes": 1, "pref": "none"},
                      np.random.default_rng(seed))
    g = gold_fn(s, imax=IMAX, p_full="mc")["goals"]
    gold_Y = [{"label": x["label"], "E_ratio": x["E_ratio"], "P_full": x["P_full"]} for x in g]
    return s, {"id": "T%d" % seed, "nl": "상담글", "gold_Y": gold_Y,
               "bucket": "feasible", "factor_tags": {"n_goals": 1}}


def test_run_case_perfect_both():
    s, case = _case()
    def gen(prompt):
        if "스키마" in prompt:                      # B: 같은 스키마 채움 → 같은 gold
            return json.dumps(s, ensure_ascii=False)
        return json.dumps({"goals": case["gold_Y"]}, ensure_ascii=False)  # A: 정답 echo
    row = run_case(case, gen, imax=IMAX)
    assert row["A"]["SA"] is True
    assert row["B_off"]["exec_ok"] is True and row["B_off"]["SA"] is True
    assert row["B_on"]["SA"] is True


def test_run_case_A_wrong_B_right():
    s, case = _case(seed=2)
    def gen(prompt):
        if "스키마" in prompt:
            return json.dumps(s, ensure_ascii=False)
        return json.dumps({"goals": [{"label": case["gold_Y"][0]["label"],
                                      "E_ratio": 0.0, "P_full": 0.0}]}, ensure_ascii=False)  # A 엉터리
    row = run_case(case, gen, imax=IMAX)
    # A는 틀릴 수 있고(정답이 0이 아니면), B는 맞음
    assert row["B_off"]["SA"] is True


def test_run_experiment_list():
    s, case = _case(seed=3)
    gen = lambda p: (json.dumps(s, ensure_ascii=False) if "스키마" in p
                     else json.dumps({"goals": case["gold_Y"]}, ensure_ascii=False))
    res = run_experiment([case, case], gen, imax=IMAX)
    assert len(res) == 2 and "A" in res[0] and "B_off" in res[0]


def test_summary_and_groups():
    results = [
        {"bucket": "feasible", "factor_tags": {"n_goals": 1},
         "A": {"SA": True, "exec_ok": True, "mean_dE": 0.0},
         "B_off": {"SA": True, "exec_ok": True, "mean_dE": 0.0}},
        {"bucket": "infeasible", "factor_tags": {"n_goals": 2},
         "A": {"SA": False, "exec_ok": True, "mean_dE": 0.3},
         "B_off": {"SA": True, "exec_ok": True, "mean_dE": 0.0}},
    ]
    s = summary(results, ("A", "B_off"))
    assert s["A"]["SA"] == 0.5 and s["B_off"]["SA"] == 1.0
    g = by_group(results, "bucket", ("A", "B_off"))
    assert set(g.keys()) == {"feasible", "infeasible"}


def test_mcnemar_and_bootstrap():
    # A 틀리고 B 맞는 케이스 4개, 반대 0개 → B가 유의하게 우세
    results = [{"A": {"SA": False}, "B_off": {"SA": True}} for _ in range(4)] + \
              [{"A": {"SA": True}, "B_off": {"SA": True}} for _ in range(6)]
    mc = mcnemar(results, "A", "B_off")
    assert mc["c"] == 4 and mc["b"] == 0
    ci = bootstrap_ci_sa_diff(results, "A", "B_off")
    assert ci["point"] == 0.4 and ci["lo"] is not None


def test_on_result_fires_per_case():
    s, case = _case(seed=7)
    gen = lambda p: (json.dumps(s, ensure_ascii=False) if "스키마" in p
                     else json.dumps({"goals": case["gold_Y"]}, ensure_ascii=False))
    saved = []
    res = run_experiment([case, case], gen, imax=IMAX, on_result=saved.append)
    assert len(saved) == 2 and saved == res


def test_done_ids_reads_results(tmp_path):
    from experiment.run import _done_ids
    p = tmp_path / "results.jsonl"
    p.write_text(json.dumps({"id": "R1"}) + "\n" + json.dumps({"id": "R2"}) + "\n", encoding="utf-8")
    assert _done_ids(str(p)) == {"R1", "R2"}
    assert _done_ids(str(tmp_path / "nope.jsonl")) == set()


def test_b_on_reuses_when_b_off_ok():
    s, case = _case(seed=3)
    calls = {"n": 0}
    def gen(p):
        calls["n"] += 1
        return (json.dumps(s, ensure_ascii=False) if "스키마" in p
                else json.dumps({"goals": case["gold_Y"]}, ensure_ascii=False))
    row = run_case(case, gen, imax=IMAX)
    assert row["B_off"]["exec_ok"] and row["B_on"]["exec_ok"]
    assert calls["n"] == 2          # A + B_off만 (B_on은 재사용, gen 추가호출 X)


def test_run_experiment_workers_parallel():
    s, case = _case(seed=4)
    gen = lambda p: (json.dumps(s, ensure_ascii=False) if "스키마" in p
                     else json.dumps({"goals": case["gold_Y"]}, ensure_ascii=False))
    res = run_experiment([case, case, case], gen, imax=IMAX, workers=3)
    assert len(res) == 3 and all("B_off" in r for r in res)
