# -*- coding: utf-8 -*-
"""집계·통계: 조건별 SA/ER, factor/bucket별, McNemar(쌍대 SA), 부트스트랩 CI(SA 차이)."""
import math
import os

_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def summary(results, conditions=("A", "B_off", "B_on")):
    out = {}
    for c in conditions:
        rows = [r[c] for r in results if c in r]
        n = len(rows)
        if not n:
            out[c] = {"n": 0}; continue
        sa = sum(1 for x in rows if x.get("SA")) / n
        er = sum(1 for x in rows if x.get("exec_ok")) / n
        dEs = [x["mean_dE"] for x in rows if x.get("mean_dE") is not None]
        out[c] = {"n": n, "SA": sa, "ER": er, "mean_dE": (sum(dEs) / len(dEs) if dEs else None)}
    return out


def by_group(results, key, conditions=("A", "B_off", "B_on")):
    groups = {}
    for r in results:
        gk = r.get("bucket") if key == "bucket" else r.get("factor_tags", {}).get(key)
        groups.setdefault(gk, []).append(r)
    return {gk: summary(rows, conditions) for gk, rows in sorted(groups.items(), key=lambda kv: str(kv[0]))}


def mcnemar(results, cond_a, cond_b):
    """쌍대 SA 차이. b=#(A맞고 B틀림), c=#(A틀리고 B맞음). 연속성보정 χ²(1)→p."""
    b = c = 0
    for r in results:
        if cond_a in r and cond_b in r:
            a = bool(r[cond_a].get("SA")); bb = bool(r[cond_b].get("SA"))
            if a and not bb:
                b += 1
            elif bb and not a:
                c += 1
    n = b + c
    if n == 0:
        return {"b": 0, "c": 0, "stat": 0.0, "p": 1.0}
    stat = (abs(b - c) - 1) ** 2 / n
    p = math.erfc(math.sqrt(stat / 2.0)) if stat > 0 else 1.0
    return {"b": b, "c": c, "stat": stat, "p": p}


def bootstrap_ci_sa_diff(results, cond_a, cond_b, n_boot=2000, seed=0):
    """SA 차이(cond_b − cond_a)의 95% 부트스트랩 CI."""
    import numpy as np
    diffs0 = [int(bool(r[cond_b].get("SA"))) - int(bool(r[cond_a].get("SA")))
              for r in results if cond_a in r and cond_b in r]
    if not diffs0:
        return {"point": None, "lo": None, "hi": None}
    arr = np.array(diffs0, dtype=float)
    rng = np.random.default_rng(seed)
    boot = [arr[rng.integers(0, len(arr), len(arr))].mean() for _ in range(n_boot)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return {"point": float(arr.mean()), "lo": float(lo), "hi": float(hi)}


if __name__ == "__main__":
    import argparse, json
    ap = argparse.ArgumentParser(description="results.jsonl → 조건/복잡도별 SA·ER·McNemar·CI")
    ap.add_argument("--results", default=os.path.join(_DATA, "results.jsonl"))
    a = ap.parse_args()
    res = [json.loads(l) for l in open(a.results, encoding="utf-8") if l.strip()]
    print("== 조건별 ==")
    for c, v in summary(res).items():
        print(" ", c, v)
    print("== bucket별 ==")
    for k, v in by_group(res, "bucket").items():
        print(" ", k, {c: (d.get("SA") if isinstance(d, dict) else d) for c, d in v.items()})
    for fac in ["n_goals", "locked", "expenses", "incomes", "pref"]:
        print("== %s별 (SA) ==" % fac)
        for k, v in by_group(res, fac).items():
            print(" ", k, {c: (d.get("SA") if isinstance(d, dict) else d) for c, d in v.items()})
    print("McNemar A vs B_off:", mcnemar(res, "A", "B_off"))
    print("McNemar B_off vs B_on:", mcnemar(res, "B_off", "B_on"))
    print("부트스트랩 CI SA(B_off−A):", bootstrap_ci_sa_diff(res, "A", "B_off"))
