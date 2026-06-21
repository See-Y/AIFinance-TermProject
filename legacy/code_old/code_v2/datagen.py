# -*- coding: utf-8 -*-
"""gold-first 데이터셋 생성기 (OVERNIGHT식).

문법/템플릿으로 (gold DSL, canonical 한국어 발화) 생성 → 정답 보장. 엔진으로 판정 라벨(계층화용).
LLM paraphrase는 외부(다른 모델)에서 수행, gen_verify로 round-trip 검증.
"""
import random
from v2.parser import parse_dsl
from v2.engine import diagnose

_LABELS = ["travel", "jeonse", "emergency", "seed", "car", "wedding", "tuition"]
_W0 = [1_000_000, 2_000_000, 3_000_000, 5_000_000, 7_000_000, 10_000_000, 15_000_000]
_CONTRIB = [0, 200_000, 300_000, 500_000, 700_000, 1_000_000]
_TARGET = [3_000_000, 5_000_000, 8_000_000, 10_000_000, 15_000_000, 20_000_000, 30_000_000]
_HORIZON = [3, 6, 12, 18, 24, 36]
_RISK = ["low", "mid", "high", None]


def won_to_korean(w):
    if w >= 10 ** 8 and w % 10 ** 8 == 0:
        return "%d억원" % (w // 10 ** 8)
    if w >= 10 ** 7 and w % 10 ** 7 == 0:
        return "%d천만원" % (w // 10 ** 7)
    return "%d만원" % (w // 10 ** 4)


def sample_scenario(rng):
    n = rng.choices([1, 2, 3], weights=[0.5, 0.35, 0.15])[0]
    labels = rng.sample(_LABELS, n)
    pris = list(range(1, n + 1))
    rng.shuffle(pris)
    goals = [{"label": labels[i],
              "target": rng.choice(_TARGET),
              "horizon_months": rng.choice(_HORIZON),
              "priority": pris[i]} for i in range(n)]
    expenses = []
    if rng.random() < 0.3:
        expenses.append({"label": "expense",
                         "amount": rng.choice([1_000_000, 2_000_000, 3_000_000]),
                         "due_months": rng.choice([3, 6, 12])})
    return {"wealth": {"start": rng.choice(_W0), "contrib": rng.choice(_CONTRIB)},
            "goals": goals, "expenses": expenses, "risk": rng.choice(_RISK)}


def to_dsl(sc):
    lines = []
    for g in sc["goals"]:
        lines.append('GOAL "%s" TARGET %d KRW HORIZON %d PRIORITY %d'
                     % (g["label"], g["target"], int(g["horizon_months"]), g["priority"]))
    w = sc["wealth"]
    wl = "WEALTH START %d KRW" % w["start"]
    if w.get("contrib"):
        wl += " CONTRIB %d KRW/month" % w["contrib"]
    lines.append(wl)
    if sc.get("risk"):
        lines.append("RISK %s" % sc["risk"])
    for e in sc["expenses"]:
        lines.append('EXPENSE "%s" %d KRW DUE +%d months'
                     % (e["label"], e["amount"], int(e["due_months"])))
    return "\n".join(lines)


def to_canonical(sc):
    """딱딱한 1:1 한국어(canonical utterance). 모든 금액 포함(round-trip 가능)."""
    parts = ["현재 보유 자금은 %s이다." % won_to_korean(sc["wealth"]["start"])]
    if sc["wealth"].get("contrib"):
        parts.append("매달 %s 저축할 수 있다." % won_to_korean(sc["wealth"]["contrib"]))
    for g in sc["goals"]:
        parts.append("목표는 %s를 %d개월 안에 모으는 것이고 우선순위는 %d이다."
                     % (won_to_korean(g["target"]), int(g["horizon_months"]), g["priority"]))
    for e in sc["expenses"]:
        parts.append("%d개월 뒤 %s 지출이 있다." % (int(e["due_months"]), won_to_korean(e["amount"])))
    if sc.get("risk"):
        kr = {"low": "안전 선호", "mid": "보통", "high": "공격적"}[sc["risk"]]
        parts.append("위험 성향은 %s이다." % kr)
    return " ".join(parts)


def label_verdicts(sc):
    res = diagnose(parse_dsl(to_dsl(sc)), recourse=False)
    return [g["verdict"] for g in res["goals"]]


def _scenario_class(sc):
    """계층화 기준 = 우선순위 1 목표의 판정."""
    res = diagnose(parse_dsl(to_dsl(sc)), recourse=False)
    primary = min(res["goals"], key=lambda g: g["priority"] if g["priority"] else 999)
    return primary["verdict"]


def generate_dataset(n_per_class=100, seed=0, max_tries=20000,
                     classes=("달성가능", "조건부가능", "비현실적")):
    rng = random.Random(seed)
    buckets = {c: [] for c in classes}
    recs = []
    cid = 0
    tries = 0
    while tries < max_tries and any(len(buckets[c]) < n_per_class for c in classes):
        tries += 1
        sc = sample_scenario(rng)
        cls = _scenario_class(sc)
        if cls not in buckets or len(buckets[cls]) >= n_per_class:
            continue
        cid += 1
        rid = "S%04d" % cid
        rec = {"id": rid, "class": cls, "scenario": sc,
               "gold_dsl": to_dsl(sc), "canonical": to_canonical(sc),
               "verdicts": label_verdicts(sc)}
        buckets[cls].append(rid)
        recs.append(rec)
    return recs
