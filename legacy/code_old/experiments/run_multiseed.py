# -*- coding: utf-8 -*-
"""통합 평가 러너: 데이터셋(main/adv) × 다중시드 × (3-arm + 번역) 집계.

LLM 비결정성을 시드 여러 번(temperature>0)으로 잡아 평균±표준편차로 보고한다.
사용:
  python experiments/run_multiseed.py gemma4:12b main 5      # nl.jsonl, 5시드
  python experiments/run_multiseed.py gemma4:12b adv 5       # adversarial.jsonl, 5시드
  python experiments/run_multiseed.py gemma4:12b adv 1       # 단일(temperature=0, 결정론)
  python experiments/run_multiseed.py mock adv 3             # 모델 없이 파이프라인 점검
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "code"))
import run_3arm as A3
import run_translation as TR
from v2 import metrics as M
from _progress import stage

ROOT = os.path.join(HERE, "..")
RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)
PATHS = {"main": os.path.join(ROOT, "data", "v2", "nl.jsonl"),
         "adv": os.path.join(ROOT, "data", "v2", "adversarial.jsonl")}


def load_records(dataset):
    path = PATHS.get(dataset, dataset)
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def _mock_gen(p):
    if "판정:" in p:
        return "달성가능"
    if "JSON:" in p:
        return '{"start":5000000,"contrib":500000,"goals":[{"target":10000000,"horizon":12,"priority":1}],"risk":"mid"}'
    return 'GOAL "g" TARGET 10000000 KRW HORIZON 12 PRIORITY 1\nWEALTH START 5000000 KRW CONTRIB 500000 KRW/month'


def _flatten(arm_res, tr_res):
    """3-arm + 번역 결과 → 시드별 평탄 스칼라 dict."""
    f = {}
    for arm, key in (("A_plain", "A"), ("B_direct", "B"), ("C_ours", "C")):
        f["%s_acc" % key] = arm_res[arm]["accuracy"]
        f["%s_unsafe" % key] = arm_res[arm]["unsafe_optimism"] or 0.0
        f["%s_f1" % key] = arm_res[arm]["macro_f1"]
    f["tr_EM"] = tr_res["exact_match"]
    f["tr_validDSL"] = tr_res["dsl_valid_rate"]
    f["tr_EX"] = tr_res["execution_accuracy_verdict"]
    return f


def run(model, dataset="adv", seeds=1, temperature=None):
    records = load_records(dataset)
    if temperature is None:
        temperature = 0.0 if seeds == 1 else 0.7
    per_seed = []
    for s in range(seeds):
        stage("seed %d/%d (temp=%.1f)" % (s + 1, seeds, temperature))
        if model == "mock":
            gen = _mock_gen
        else:
            from v2.slm import load_ollama
            gen = load_ollama(model, temperature=temperature, seed=s)
        arm_res = A3.run(gen, records=records)
        tr_res = TR.run(gen, records=records)
        per_seed.append(_flatten(arm_res, tr_res))
    agg = M.agg_runs(per_seed)
    return {"model": model, "dataset": dataset, "n": len(records),
            "seeds": seeds, "temperature": temperature,
            "per_seed": per_seed, "agg": agg}


def main():
    model = sys.argv[1] if len(sys.argv) > 1 else "mock"
    dataset = sys.argv[2] if len(sys.argv) > 2 else "adv"
    seeds = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    res = run(model, dataset, seeds)
    tag = "%s_%s_s%d" % (model.replace(":", "_"), dataset, seeds)
    json.dump(res, open(os.path.join(RES, "ms_%s.json" % tag), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    a = res["agg"]
    print("== %s | dataset=%s | n=%d | seeds=%d | temp=%.1f =="
          % (model, dataset, res["n"], seeds, res["temperature"]))
    def line(name, acc, unsafe, f1):
        print("%-9s acc %.3f±%.3f | unsafe-optimism %.3f±%.3f | F1 %.3f"
              % (name, a[acc]["mean"], a[acc]["std"], a[unsafe]["mean"], a[unsafe]["std"], a[f1]["mean"]))
    line("A_plain", "A_acc", "A_unsafe", "A_f1")
    line("B_direct", "B_acc", "B_unsafe", "B_f1")
    line("C_ours", "C_acc", "C_unsafe", "C_f1")
    print("번역  EM %.3f±%.3f | DSL유효 %.3f±%.3f | 판정일치(EX) %.3f±%.3f"
          % (a["tr_EM"]["mean"], a["tr_EM"]["std"], a["tr_validDSL"]["mean"], a["tr_validDSL"]["std"],
             a["tr_EX"]["mean"], a["tr_EX"]["std"]))


if __name__ == "__main__":
    main()
