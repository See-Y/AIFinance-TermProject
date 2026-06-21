# -*- coding: utf-8 -*-
"""평가 지표 + 통계 (v2, 다목표 스키마). 의존: numpy."""
import numpy as np

VERDICTS = ["달성가능", "조건부가능", "비현실적", "정보부족"]


def accuracy(gold, pred):
    return float(np.mean([g == p for g, p in zip(gold, pred)])) if gold else 0.0


def macro_f1(gold, pred, labels=None):
    labels = labels or sorted(set(gold) | set(pred))
    f1s = []
    for lab in labels:
        tp = sum(g == lab and p == lab for g, p in zip(gold, pred))
        fp = sum(g != lab and p == lab for g, p in zip(gold, pred))
        fn = sum(g == lab and p != lab for g, p in zip(gold, pred))
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * prec * rec / (prec + rec) if prec + rec else 0.0)
    return float(np.mean(f1s)) if f1s else 0.0


def confusion(gold, pred, labels=None):
    labels = labels or sorted(set(gold) | set(pred))
    idx = {l: i for i, l in enumerate(labels)}
    m = np.zeros((len(labels), len(labels)), int)
    for g, p in zip(gold, pred):
        m[idx[g], idx[p]] += 1
    return labels, m


def bootstrap_ci(correct, n_boot=10000, alpha=0.05, seed=0):
    rng = np.random.default_rng(seed)
    arr = np.asarray(correct, float)
    if len(arr) == 0:
        return (0.0, 0.0)
    means = arr[rng.integers(0, len(arr), size=(n_boot, len(arr)))].mean(axis=1)
    return (float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2)))


def _binom_two_sided(k, n, p=0.5):
    from math import comb
    if n == 0:
        return 1.0
    probs = [comb(n, i) * p**i * (1 - p)**(n - i) for i in range(n + 1)]
    obs = probs[k]
    return float(min(1.0, sum(pr for pr in probs if pr <= obs + 1e-12)))


def mcnemar(correct_a, correct_b):
    b = sum(1 for x, y in zip(correct_a, correct_b) if x and not y)
    c = sum(1 for x, y in zip(correct_a, correct_b) if (not x) and y)
    n = b + c
    p = _binom_two_sided(min(b, c), n, 0.5) if n else 1.0
    return {"b_only_A_correct": b, "c_only_B_correct": c, "p_value": p}


def unsafe_optimism_rate(gold, pred):
    """gold=비현실적인데 pred=달성가능/조건부로 과낙관한 비율."""
    den = sum(1 for g in gold if g == "비현실적")
    if den == 0:
        return None
    num = sum(1 for g, p in zip(gold, pred) if g == "비현실적" and p in ("달성가능", "조건부가능"))
    return num / den


def over_conservatism_rate(gold, pred):
    den = sum(1 for g in gold if g == "달성가능")
    if den == 0:
        return None
    num = sum(1 for g, p in zip(gold, pred) if g == "달성가능" and p == "비현실적")
    return num / den


# ---------------- 다중시드 집계 ----------------
def agg_runs(runs, keys=None):
    """시드별 스칼라 지표 dict 리스트 -> {key: {mean, std, vals}}.
    std는 표본표준편차(ddof=1, n>=2). LLM 비결정성 보고용.
    """
    if not runs:
        return {}
    keys = keys or [k for k, v in runs[0].items() if isinstance(v, (int, float))]
    out = {}
    for k in keys:
        vals = [float(r[k]) for r in runs if k in r and isinstance(r[k], (int, float))]
        if not vals:
            continue
        mean = float(np.mean(vals))
        std = float(np.std(vals, ddof=1)) if len(vals) >= 2 else 0.0
        out[k] = {"mean": mean, "std": std, "vals": vals}
    return out


# ---------------- 번역(슬롯) 지표 — v2 다목표 ----------------
SLOT_KEYS = ["goals", "start", "contrib", "risk", "expenses"]


def slots_of(parsed):
    goals = sorted((g.get("priority"), g.get("target"), g.get("horizon_months"))
                   for g in parsed.get("goals", []))
    exp = sorted((e.get("label"), e.get("amount")) for e in parsed.get("expenses", []))
    w = parsed.get("wealth", {})
    return {"goals": tuple(goals), "start": w.get("start"), "contrib": w.get("contrib"),
            "risk": parsed.get("risk"), "expenses": tuple(exp)}


def slot_accuracy(gold_parsed_list, pred_parsed_list):
    hit = {k: 0 for k in SLOT_KEYS}
    exact = 0
    n = len(gold_parsed_list)
    for gp, pp in zip(gold_parsed_list, pred_parsed_list):
        g, p = slots_of(gp), slots_of(pp)
        ok = True
        for k in SLOT_KEYS:
            if g[k] == p[k]:
                hit[k] += 1
            else:
                ok = False
        exact += ok
    return ({k: hit[k] / n for k in SLOT_KEYS} if n else {k: 0.0 for k in SLOT_KEYS},
            exact / n if n else 0.0)
