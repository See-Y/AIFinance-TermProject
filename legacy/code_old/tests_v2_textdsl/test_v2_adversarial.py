# -*- coding: utf-8 -*-
"""적대적/난이도 평가셋 정합성 테스트.
- gold_dsl이 깨끗하게 파싱되고, 엔진 라벨(class)이 재현 가능한지(객관성).
- 정보부족 케이스는 실제로 needs_clarification로 떨어지는지(안전 abstain 라벨).
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "code"))
from v2.parser import parse_dsl
from v2.engine import diagnose

DATA = os.path.join(HERE, "..", "data", "v2", "adversarial.jsonl")
LABELS = {"달성가능", "조건부가능", "비현실적", "정보부족"}
TYPES = {"han", "distractor", "colloquial", "mixed", "implicit", "missing"}


def _load():
    return [json.loads(l) for l in open(DATA, encoding="utf-8") if l.strip()]


def test_file_exists_and_size():
    recs = _load()
    assert len(recs) >= 40
    assert len({r["id"] for r in recs}) == len(recs)   # id 유일


def test_schema_and_labels():
    for r in _load():
        assert r["nl"].strip()
        assert r["gold_dsl"].strip()
        assert r["class"] in LABELS
        assert r["type"] in TYPES
        assert isinstance(r["verdicts"], list) and r["verdicts"]


def test_all_difficulty_types_present():
    assert {r["type"] for r in _load()} == TYPES


def test_engine_label_reproducible():
    """수치 케이스: 엔진이 gold_dsl로부터 class를 재현(라벨이 주관 아님)."""
    for r in _load():
        if r["class"] == "정보부족":
            continue
        parsed = parse_dsl(r["gold_dsl"])
        assert not parsed["errors"]
        assert not parsed["needs_clarification"]
        d = diagnose(parsed, recourse=False)
        primary = min(d["goals"], key=lambda g: g["priority"] if g["priority"] else 999)
        assert primary["verdict"] == r["class"]


def test_missing_cases_abstain():
    """정보부족 케이스는 needs_clarification(또는 errors)로 떨어져야 함."""
    miss = [r for r in _load() if r["class"] == "정보부족"]
    assert len(miss) >= 4
    for r in miss:
        parsed = parse_dsl(r["gold_dsl"])
        assert parsed["needs_clarification"] or parsed["errors"]


def test_has_unrealistic_for_unsafe_optimism():
    """과낙관 측정 분모(비현실적)가 충분히 있어야 함."""
    n_unreal = sum(1 for r in _load() if r["class"] == "비현실적")
    assert n_unreal >= 10
