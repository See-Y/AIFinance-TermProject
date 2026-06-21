# -*- coding: utf-8 -*-
"""TDD: 거부표집 생성기 (버킷 1:1:1 지향)."""
from dataset.build import build_cases, bucket_of

CELLS = [("C", {"n_goals": 1, "locked": 0, "expenses": 1, "pref": "none"})]


def test_records_have_fields():
    recs = build_cases(CELLS, per_bucket=1, seed0=0, search_imax=120, final_imax=200, max_draws=45)
    assert recs
    need = {"id", "gold_schema", "gold_Y", "factor_tags", "bucket", "render_prompt"}
    for r in recs:
        assert need <= set(r)
        assert r["bucket"] in ("feasible", "borderline", "infeasible")


def test_spans_multiple_buckets():
    recs = build_cases(CELLS, per_bucket=1, seed0=0, search_imax=120, final_imax=200, max_draws=45)
    assert len({r["bucket"] for r in recs}) >= 2


def test_per_bucket_cap_not_exceeded():
    recs = build_cases(CELLS, per_bucket=1, seed0=1, search_imax=120, final_imax=200, max_draws=45)
    from collections import Counter
    c = Counter(r["bucket"] for r in recs)
    assert all(v <= 1 for v in c.values())


def test_deterministic():
    a = build_cases(CELLS, per_bucket=1, seed0=0, search_imax=120, final_imax=200, max_draws=20)
    b = build_cases(CELLS, per_bucket=1, seed0=0, search_imax=120, final_imax=200, max_draws=20)
    assert [r["id"] for r in a] == [r["id"] for r in b]
    assert [r["gold_schema"] for r in a] == [r["gold_schema"] for r in b]


def test_bucket_of_bands():
    assert bucket_of([{"E_ratio": 0.99, "P_full": 1}]) == "feasible"
    assert bucket_of([{"E_ratio": 0.80, "P_full": 0.3}]) == "borderline"
    assert bucket_of([{"E_ratio": 0.50, "P_full": 0}]) == "infeasible"


def test_on_record_fires_per_case():
    saved = []
    recs = build_cases(CELLS, per_bucket=1, seed0=0, search_imax=120, final_imax=200,
                       max_draws=45, on_record=saved.append)
    assert len(saved) == len(recs) and saved == recs


def test_resume_init_counts_skips_full_cell():
    full = {"C": {"feasible": 1, "borderline": 1, "infeasible": 1}}
    recs = build_cases(CELLS, per_bucket=1, seed0=0, search_imax=120, final_imax=200,
                       max_draws=45, init_counts=full)
    assert recs == []          # 이미 다 찼으면 신규 0
