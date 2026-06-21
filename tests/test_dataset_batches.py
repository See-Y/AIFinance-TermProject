# -*- coding: utf-8 -*-
import json
from dataset.batches import pending, emit, build_batches


def _cases(tmp_path, ids):
    p = tmp_path / "cases.jsonl"
    p.write_text("\n".join(json.dumps({"id": i, "gold_schema": {"goals": []},
                                       "gold_Y": [], "factor_tags": {}, "bucket": "feasible"})
                           for i in ids), encoding="utf-8")
    return str(p)


def test_pending_excludes_nl(tmp_path):
    cases = _cases(tmp_path, ["A", "B", "C"])
    nl = tmp_path / "nl_in"; nl.mkdir()
    (nl / "x.jsonl").write_text(json.dumps({"id": "A", "nl": "x"}, ensure_ascii=False), encoding="utf-8")
    p = pending(cases, str(nl), str(tmp_path / "render"))
    assert {c["id"] for c in p} == {"B", "C"}


def test_emit_idempotent(tmp_path):
    cases = _cases(tmp_path, ["A", "B", "C"])
    nl = tmp_path / "nl_in"; nl.mkdir()
    render = str(tmp_path / "render")
    w1 = emit(cases, str(nl), render, chunk=10)
    assert len(w1) == 1                       # 1 배치(3건)
    w2 = emit(cases, str(nl), render, chunk=10)
    assert w2 == []                           # 이미 배치됨 → 새 emit 없음


def test_emit_continues_after_new_cases(tmp_path):
    cases = _cases(tmp_path, ["A", "B"])
    nl = tmp_path / "nl_in"; nl.mkdir()
    render = str(tmp_path / "render")
    emit(cases, str(nl), render, chunk=10)            # batch_01 (A,B)
    _cases(tmp_path, ["A", "B", "C", "D"])            # 케이스 증가
    w = emit(cases, str(nl), render, chunk=10)        # C,D만 새 배치
    assert len(w) == 1 and "batch_02" in w[0]


def test_build_batches_strings():
    recs = [{"id": "X%d" % i, "gold_schema": {"goals": []}} for i in range(7)]
    bs = build_batches(recs, chunk=3)
    assert len(bs) == 3 and "JSONL" in bs[0]
