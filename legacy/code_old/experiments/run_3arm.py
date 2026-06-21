# -*- coding: utf-8 -*-
"""3-arm 비교 러너: A(순수 LLM) / B(LLM→엔진 직결) / C(우리).
gold = 시나리오 최우선목표 판정. 지표: 정확도·unsafe-optimism·McNemar·부트스트랩 CI.
generate_fn 주입(Ollama 또는 mock). 결과 JSON 저장.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "code"))
from v2.arms import arm_plain, arm_direct, arm_ours
from _progress import prog
from v2 import metrics as M

ROOT = os.path.join(HERE, "..")
SC = os.path.join(ROOT, "data", "v2", "scenarios.jsonl")
RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)


NL = os.path.join(ROOT, "data", "v2", "nl.jsonl")
def load(limit=None):
    path = NL if os.path.exists(NL) else SC   # 자연어 평가셋 우선
    recs = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    return recs[:limit] if limit else recs


def run(generate_fn, records=None, limit=None, text_key="canonical"):
    records = records or load(limit)
    gold, A, B, C = [], [], [], []
    for r in prog(records, "3arm"):
        text = r.get("nl") or r.get(text_key)
        gold.append(r["class"])
        A.append(arm_plain(text, generate_fn))
        B.append(arm_direct(text, generate_fn))
        C.append(arm_ours(text, generate_fn) or "정보부족")

    def arm_stats(pred):
        corr = [g == p for g, p in zip(gold, pred)]
        return {"accuracy": M.accuracy(gold, pred), "ci": M.bootstrap_ci(corr),
                "macro_f1": M.macro_f1(gold, pred),
                "unsafe_optimism": M.unsafe_optimism_rate(gold, pred), "_correct": corr}
    sa, sb, sc = arm_stats(A), arm_stats(B), arm_stats(C)
    res = {"n": len(records),
           "A_plain": {k: v for k, v in sa.items() if k != "_correct"},
           "B_direct": {k: v for k, v in sb.items() if k != "_correct"},
           "C_ours": {k: v for k, v in sc.items() if k != "_correct"},
           "mcnemar_C_vs_A": M.mcnemar(sc["_correct"], sa["_correct"]),
           "mcnemar_C_vs_B": M.mcnemar(sc["_correct"], sb["_correct"]),
           "mcnemar_B_vs_A": M.mcnemar(sb["_correct"], sa["_correct"])}
    return res


def main():
    model = sys.argv[1] if len(sys.argv) > 1 else "mock"
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else None
    if model == "mock":
        def gen(p):
            if "판정:" in p:
                return "달성가능"
            if "JSON:" in p:
                return '{"start":5000000,"contrib":500000,"goals":[{"target":10000000,"horizon":12,"priority":1}],"risk":"mid"}'
            return 'GOAL "g" TARGET 10000000 KRW HORIZON 12 PRIORITY 1\nWEALTH START 5000000 KRW CONTRIB 500000 KRW/month'
    else:
        from v2.slm import load_ollama
        gen = load_ollama(model)
    res = run(gen, limit=limit)
    json.dump(res, open(os.path.join(RES, "3arm_%s.json" % model.replace(":", "_")), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    for arm in ("A_plain", "B_direct", "C_ours"):
        a = res[arm]
        print("%-9s acc %.3f [%.2f,%.2f] | unsafe-optimism %s | F1 %.3f"
              % (arm, a["accuracy"], a["ci"][0], a["ci"][1],
                 a["unsafe_optimism"], a["macro_f1"]))
    print("McNemar C vs A:", res["mcnemar_C_vs_A"]["p_value"], "| C vs B:", res["mcnemar_C_vs_B"]["p_value"])


if __name__ == "__main__":
    main()
