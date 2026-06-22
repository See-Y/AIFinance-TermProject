# -*- coding: utf-8 -*-
import json
from dataset.collect import parse_text, collect
from dataset.ingest import ingest

SAMPLE = ('{"id":"g1L0E1I1n-f1","nl":"안녕하세여 33살이고 월급 315만!"} '
          '{"id":"g1L0E1I1n-i1","nl":"33세 직장인입니다."}\n'
          '{"id":"g1L0E1I1n-f2","nl":"나이 26. 월소득 312만."}')


def test_parse_space_separated_multiline():
    d = parse_text(SAMPLE)
    assert set(d) == {"g1L0E1I1n-f1", "g1L0E1I1n-i1", "g1L0E1I1n-f2"}
    assert d["g1L0E1I1n-f1"].startswith("안녕")


def test_parse_ignores_junk_and_order():
    t = '잡담 {"id":"B","nl":"비"} 중간말 {"id":"A","nl":"가"} 끝'
    assert parse_text(t) == {"B": "비", "A": "가"}


def test_parse_skips_missing_or_empty():
    t = '{"id":"X"} {"id":"Y","nl":"  "} {"id":"Z","nl":"zz"}'
    assert parse_text(t) == {"Z": "zz"}


def test_collect_adds_new(tmp_path):
    nld = str(tmp_path / "nl_in")
    added, skipped, path = collect('{"id":"A","nl":"가"}', nld, "s")
    assert added == {"A": "가"} and skipped == 0
    added2, _, _ = collect('{"id":"B","nl":"나"}', nld, "s")
    assert added2 == {"B": "나"}
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    assert {r["id"] for r in rows} == {"A", "B"}


def test_model_labeled_and_filename(tmp_path):
    nld = str(tmp_path / "nl_in")
    added, skipped, path = collect('{"id":"A","nl":"가"}', nld, "Gemini Pro 3.1")
    assert path.endswith("Gemini_Pro_3.1.jsonl")
    rec = json.loads(open(path, encoding="utf-8").readline())
    assert rec["model"] == "Gemini Pro 3.1"


def test_other_model_skips_existing_ids(tmp_path):
    nld = str(tmp_path / "nl_in")
    collect('{"id":"A","nl":"가A"}', nld, "modelA")                     # A는 modelA가 함
    added, skipped, _ = collect('{"id":"A","nl":"가B"} {"id":"B","nl":"나B"}', nld, "modelB")
    assert added == {"B": "나B"} and skipped == 1                       # A 무시, B만 추가
    # 강제 덮어쓰기
    added_o, _, _ = collect('{"id":"A","nl":"가C"}', nld, "modelC", overwrite=True)
    assert added_o == {"A": "가C"}


def test_ingest_keeps_first_model(tmp_path):
    nld = str(tmp_path / "nl_in")
    collect('{"id":"A","nl":"가A"}', nld, "modelA")
    collect('{"id":"B","nl":"나B"}', nld, "modelB")                     # A는 이미 있어 skip되어 modelB엔 B만
    cases = tmp_path / "cases.jsonl"
    cases.write_text("\n".join(json.dumps({"id": i, "gold_schema": {}, "gold_Y": [],
                                           "factor_tags": {}, "bucket": "feasible"}, ensure_ascii=False)
                               for i in ("A", "B")), encoding="utf-8")
    out = tmp_path / "dataset.jsonl"
    ingest(str(cases), nld, str(out))
    rows = {json.loads(l)["id"]: json.loads(l) for l in open(out, encoding="utf-8")}
    assert rows["A"]["source"] == "modelA" and rows["B"]["source"] == "modelB"
