# -*- coding: utf-8 -*-
"""엔진 실험 v2 (CPU): E3 현금흐름 ablation · E4 MPT 효율 · E5 민감도.
gold 시나리오(data/v2/scenarios.jsonl) 기반. 결과 JSON 저장 + 요약 출력.
"""
import json, os, sys, importlib, copy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "code"))
from v2 import config, assets
from v2.parser import parse_dsl
from v2 import engine as eng

ROOT = os.path.join(HERE, "..")
SC = os.path.join(ROOT, "data", "v2", "scenarios.jsonl")
RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)


def load():
    return [json.loads(l) for l in open(SC, encoding="utf-8") if l.strip()]


def _primary_verdict(parsed):
    d = eng.diagnose(parsed, recourse=False)
    if d["status"] != "ok":
        return None
    g = min(d["goals"], key=lambda x: x["priority"] if x["priority"] else 999)
    return g["verdict"]


def _strip_expense(dsl):
    return "\n".join(l for l in dsl.splitlines() if not l.strip().upper().startswith("EXPENSE"))


def exp_E3(recs):
    we = [r for r in recs if "EXPENSE" in r["gold_dsl"]]
    full = [_primary_verdict(parse_dsl(r["gold_dsl"])) for r in we]
    nocf = [_primary_verdict(parse_dsl(_strip_expense(r["gold_dsl"]))) for r in we]
    changed = sum(a != b for a, b in zip(full, nocf))
    unsafe = sum(1 for a, b in zip(full, nocf) if a == "비현실적" and b in ("달성가능", "조건부가능"))
    den = sum(1 for a in full if a == "비현실적")
    return {"n_with_expense": len(we), "changed_rate": changed / len(we) if we else 0,
            "noCF_unsafe_optimism": (unsafe / den) if den else None}


def exp_E4():
    # 효율적 프론티어: 목표수익별 최소분산 vs 전액주식 변동성
    mu = np.array([config.ASSETS_ANNUAL[a]["mu"] for a in config.TRADABLE])
    C = assets._cov(config.TRADABLE)
    stock_sigma = config.ASSETS_ANNUAL["stock"]["sigma"]
    pts = []
    for w in assets._simplex(len(config.TRADABLE), 0.05):
        w = np.array(w); pts.append((float(w @ mu), float(np.sqrt(max(w @ C @ w, 0)))))
    # 목표수익 5%에서 최소분산
    band = [s for m, s in pts if abs(m - 0.05) < 0.003]
    minvar5 = min(band) if band else None
    return {"frontier_minvar_at_5pct": minvar5, "all_stock_sigma": stock_sigma,
            "sigma_reduction": (stock_sigma - minvar5) if minvar5 else None}


def exp_E5(recs, subsample=120):
    base_recs = recs[:subsample]
    base = [_primary_verdict(parse_dsl(r["gold_dsl"])) for r in base_recs]
    out = {}
    scenarios = {
        "stock_mu_-20%": {"MU_field": None},  # placeholder; patch below
    }
    def run_patch(patch):
        saved = {k: copy.deepcopy(getattr(config, k)) for k in patch}
        for k, v in patch.items():
            setattr(config, k, v)
        importlib.reload(assets); importlib.reload(eng)
        pred = [_primary_verdict(parse_dsl(r["gold_dsl"])) for r in base_recs]
        for k, v in saved.items():
            setattr(config, k, v)
        importlib.reload(assets); importlib.reload(eng)
        return pred
    patches = {
        "stock_mu_-20%": {"ASSETS_ANNUAL": {**config.ASSETS_ANNUAL,
                          "stock": {**config.ASSETS_ANNUAL["stock"], "mu": config.ASSETS_ANNUAL["stock"]["mu"] * 0.8}}},
        "stock_sigma_+20%": {"ASSETS_ANNUAL": {**config.ASSETS_ANNUAL,
                            "stock": {**config.ASSETS_ANNUAL["stock"], "sigma": config.ASSETS_ANNUAL["stock"]["sigma"] * 1.2}}},
        "budget_mid_0.05": {"RISK_SIGMA_BUDGET": {**config.RISK_SIGMA_BUDGET, "mid": 0.05}},
    }
    for name, patch in patches.items():
        pred = run_patch(patch)
        ch = sum(a != b for a, b in zip(base, pred)) / len(base)
        out[name] = round(ch, 3)
    return {"subsample": len(base_recs), "verdict_change_rate": out}


def main():
    import sys
    def _s(m): sys.stderr.write('>>> ' + m + '\n'); sys.stderr.flush()
    recs = load()
    _s('E3 cashflow ablation...'); e3 = exp_E3(recs)
    _s('E4 MPT efficiency...'); e4 = exp_E4()
    _s('E5 sensitivity (subsample, reloads)...'); e5 = exp_E5(recs)
    res = {"E3_cashflow_ablation": e3, "E4_mpt_efficiency": e4, "E5_sensitivity": e5}
    json.dump(res, open(os.path.join(RES, "engine_v2.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    e3, e4, e5 = res["E3_cashflow_ablation"], res["E4_mpt_efficiency"], res["E5_sensitivity"]
    print("E3 현금흐름 ablation: 지출포함 %d건 | 판정변동 %.2f | noCF unsafe-optimism %s"
          % (e3["n_with_expense"], e3["changed_rate"], e3["noCF_unsafe_optimism"]))
    print("E4 MPT 효율: 5%% 목표수익 최소분산 σ=%.3f vs 전액주식 %.3f (절감 %.3f)"
          % (e4["frontier_minvar_at_5pct"], e4["all_stock_sigma"], e4["sigma_reduction"]))
    print("E5 민감도(판정 변동률):", e5["verdict_change_rate"])
    print("저장: experiments/results/engine_v2.json")


if __name__ == "__main__":
    main()
