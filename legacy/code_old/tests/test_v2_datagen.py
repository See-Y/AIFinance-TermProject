# -*- coding: utf-8 -*-
import random
import pytest
from v2 import datagen
from v2.parser import parse_dsl
from v2.validator import validate
from v2.gen_verify import extract_amounts


def test_sample_scenario_structure():
    sc = datagen.sample_scenario(random.Random(0))
    assert 1 <= len(sc["goals"]) <= 3
    pris = [g["priority"] for g in sc["goals"]]
    assert len(set(pris)) == len(pris)           # 우선순위 유일
    assert sc["wealth"]["start"] >= 0


def test_to_dsl_parses_and_valid():
    for seed in range(20):
        sc = datagen.sample_scenario(random.Random(seed))
        dsl = datagen.to_dsl(sc)
        p = parse_dsl(dsl)
        assert p["errors"] == [], (seed, p["errors"])
        assert validate(p)["ok"], (seed, dsl)


def test_canonical_contains_all_amounts():
    sc = datagen.sample_scenario(random.Random(3))
    canon = datagen.to_canonical(sc)
    amts = extract_amounts(canon)
    gold = {g["target"] for g in sc["goals"]} | {sc["wealth"]["start"]}
    if sc["wealth"]["contrib"]:
        gold |= {sc["wealth"]["contrib"]}
    gold |= {e["amount"] for e in sc["expenses"]}
    assert gold.issubset(amts), (gold - amts, canon)


def test_label_verdicts():
    sc = datagen.sample_scenario(random.Random(1))
    vs = datagen.label_verdicts(sc)
    assert len(vs) == len(sc["goals"])
    assert all(v in ("달성가능", "조건부가능", "비현실적") for v in vs)


def test_generate_dataset_balanced():
    recs = datagen.generate_dataset(n_per_class=3, seed=0, max_tries=4000)
    from collections import Counter
    dist = Counter(r["class"] for r in recs)
    for c in ("달성가능", "조건부가능", "비현실적"):
        assert dist[c] >= 3, dist
    ids = [r["id"] for r in recs]
    assert len(set(ids)) == len(ids)
    for r in recs:
        assert validate(parse_dsl(r["gold_dsl"]))["ok"]
