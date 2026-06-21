# -*- coding: utf-8 -*-
"""TDD: 데이터셋 오케스트레이션 (배치 생성 + ingest 조인/검증)."""
import json
from v3.casegen.generate import build_batches
from v3.casegen.ingest import ingest, parse_nl_file


def _recs(n):
    return [{"id": f"C{i}", "gold_schema": {"profile": {"age": 27, "monthly_income": [2500000]},
             "assets_liquid": {"cash": 1000000}, "accounts_locked": [], "cashflows": {"fixed_expenses": [], "fixed_incomes": [], "oneoff": []},
             "goals": [{"label": "비상금", "target": 6000000, "horizon_months": 12, "priority": 1}], "preferred_assets": []},
             "gold_Y": [{"label": "비상금", "priority": 1, "E_ratio": 1.0, "P_full": 1.0}],
             "factor_tags": {}, "style_tags": ["구어체"], "bucket": "feasible", "render_prompt": "x"} for i in range(n)]


def test_build_batches_chunks_15():
    recs = _recs(32)
    batches = build_batches(recs, chunk=15)
    assert len(batches) == 3                       # 15+15+2
    assert "JSONL" in batches[0] and "C0" in batches[0] and "비상금" in batches[0]
    assert "C30" in batches[2]


def test_parse_nl_robust(tmp_path):
    f = tmp_path / "b.jsonl"
    f.write_text('```json\n{"id":"A","nl":"가나다"}\n```\n쓸데없는 줄\n{"id":"B","nl":"라마바"}\n', encoding="utf-8")
    assert parse_nl_file(str(f)) == {"A": "가나다", "B": "라마바"}


def test_ingest_joins_reports(tmp_path):
    cases = _recs(2)
    cp = tmp_path / "cases.jsonl"
    cp.write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in cases), encoding="utf-8")
    nld = tmp_path / "nl_in"; nld.mkdir()
    (nld / "gptA.jsonl").write_text(
        json.dumps({"id": "C0", "nl": "안녕하세요"}, ensure_ascii=False) + "\n" +
        json.dumps({"id": "ZZ", "nl": "잉여"}, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "dataset.jsonl"
    st = ingest(str(cp), str(nld), str(out))
    assert st["total"] == 2 and st["matched"] == 1 and st["missing"] == 1 and st["extra"] == 1
    rows = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines()]
    assert rows[0]["id"] == "C0" and rows[0]["nl"] == "안녕하세요" and rows[0]["source"] == "gptA.jsonl"
    assert "gold_Y" in rows[0] and "bucket" in rows[0]


def test_ingest_merges_multiple_llms(tmp_path):
    cases = _recs(2)
    cp = tmp_path / "cases.jsonl"
    cp.write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in cases), encoding="utf-8")
    nld = tmp_path / "nl_in"; nld.mkdir()
    (nld / "a.jsonl").write_text(json.dumps({"id": "C0", "nl": "에이"}, ensure_ascii=False), encoding="utf-8")
    (nld / "b.jsonl").write_text(json.dumps({"id": "C1", "nl": "비이"}, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "dataset.jsonl"
    st = ingest(str(cp), str(nld), str(out))
    assert st["matched"] == 2 and st["missing"] == 0
