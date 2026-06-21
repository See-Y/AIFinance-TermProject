# -*- coding: utf-8 -*-
import json
import os
from dataset.collect import parse_text, collect

# LLM이 한 줄에 공백으로 붙여 주는 실제 형식(순서 섞임)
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


def test_collect_writes_and_merges(tmp_path):
    nld = str(tmp_path / "nl_in")
    parsed, path = collect('{"id":"A","nl":"가"}', nld, "s")
    assert parsed == {"A": "가"}
    collect('{"id":"B","nl":"나"}', nld, "s")          # 두 번째 붙여넣기 → 병합
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    assert {r["id"] for r in rows} == {"A", "B"}


def test_model_labeled_and_filename(tmp_path):
    nld = str(tmp_path / "nl_in")
    parsed, path = collect('{"id":"A","nl":"가"}', nld, "Gemini Pro 3.1")
    assert path.endswith("Gemini_Pro_3.1.jsonl")          # 공백 → 안전 파일명
    rec = json.loads(open(path, encoding="utf-8").readline())
    assert rec["model"] == "Gemini Pro 3.1"               # 레코드에 모델 라벨


def test_ingest_carries_model(tmp_path):
    from dataset.ingest import ingest
    cases = tmp_path / "cases.jsonl"
    cases.write_text(json.dumps({"id": "A", "gold_schema": {}, "gold_Y": [],
                                 "factor_tags": {}, "bucket": "feasible"}, ensure_ascii=False), encoding="utf-8")
    nld = str(tmp_path / "nl_in")
    collect('{"id":"A","nl":"가"}', nld, "gemma4:12b")
    out = tmp_path / "dataset.jsonl"
    ingest(str(cases), nld, str(out))
    row = json.loads(open(out, encoding="utf-8").readline())
    assert row["source"] == "gemma4:12b"                  # 모델이 source로 라벨링
