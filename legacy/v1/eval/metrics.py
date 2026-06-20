# -*- coding: utf-8 -*-
"""평가 지표 + 통계(부트스트랩 CI, McNemar). 외부 의존성: numpy만."""
import math
import numpy as np

VERDICTS = ["달성가능", "조건부가능", "비현실적", "정보부족"]


def accuracy(gold, pred):
    return float(np.mean([g == p for g, p in zip(gold, pred)]))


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
    return float(np.mean(f1s))


def confusion(gold, pred, labels=None):
    labels = labels or sorted(set(gold) | set(pred))
    idx = {l: i for i, l in enumerate(labels)}
    m = np.zeros((len(labels), len(labels)), int)
    for g, p in zip(gold, pred):
        m[idx[g], idx[p]] += 1
    return labels, m


def bootstrap_ci(correct, n_boot=10000, alpha=0.05, seed=0):
    """correct: 0/1 리스트. 정확도의 (lo, hi) 백분위 신뢰구간."""
    rng = np.random.default_rng(seed)
    arr = np.asarray(correct, float)
    if len(arr) == 0:
        return (0.0, 0.0)
    means = arr[rng.integers(0, len(arr), size=(n_boot, len(arr)))].mean(axis=1)
    return (float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2)))


def _binom_two_sided(k, n, p=0.5):
    """정확 이항검정 양측 p값."""
    from math import comb
    if n == 0:
        return 1.0
    probs = [comb(n, i) * p**i * (1 - p)**(n - i) for i in range(n + 1)]
    obs = probs[k]
    return float(min(1.0, sum(pr for pr in probs if pr <= obs + 1e-12)))


def mcnemar(correct_a, correct_b):
    """쌍대 비교. b만 틀림(b<a)=b_cnt, a만 틀림=c_cnt. 정확 이항검정 p."""
    b = sum(1 for x, y in zip(correct_a, correct_b) if x and not y)   # A 맞고 B 틀림
    c = sum(1 for x, y in zip(correct_a, correct_b) if (not x) and y) # A 틀리고 B 맞음
    n = b + c
    p = _binom_two_sided(min(b, c), n, 0.5) if n else 1.0
    return {"b_only_A_correct": b, "c_only_B_correct": c, "p_value": p}


def unsafe_optimism_rate(gold, pred):
    """gold=비현실적인데 pred=달성가능(또는 조건부)로 과낙관한 비율."""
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


# ---------------- 번역(슬롯) 지표 ----------------
SLOT_KEYS = ["goal_amount", "horizon", "have", "save", "risk", "expenses"]


def slots_of(parsed):
    return {
        "goal_amount": parsed["goal_amount"],
        "horizon": parsed["horizon_months"],
        "have": parsed["have"],
        "save": parsed["save"],
        "risk": parsed["risk"],
        "expenses": sorted((e["label"], e["amount"]) for e in parsed["expenses"]),
    }


def slot_accuracy(gold_parsed_list, pred_parsed_list):
    out = {k: 0 for k in SLOT_KEYS}
    exact = 0
    n = len(gold_parsed_list)
    for gp, pp in zip(gold_parsed_list, pred_parsed_list):
        g, p = slots_of(gp), slots_of(pp)
        ok_all = True
        for k in SLOT_KEYS:
            if g[k] == p[k]:
                out[k] += 1
            else:
                ok_all = False
        exact += ok_all
    return {k: out[k] / n for k in SLOT_KEYS}, exact / n
