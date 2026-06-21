# -*- coding: utf-8 -*-
"""NL->DSL 번역 평가 러너: gold DSL vs SLM DSL. 슬롯정확도·EM·DSL유효율·판정일치(EX)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "code"))
from v2.slm import make_translator
from v2.parser import parse_dsl
from v2.engine import diagnose
from v2 import metrics as M
from _progress import prog

ROOT = os.path.join(HERE, "..")
SC = os.path.join(ROOT, "data", "v2", "scenarios.jsonl")
RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)


NL = os.path.join(ROOT, "data", "v2", "nl.jsonl")
def load(limit=None):
    path = NL if os.path.exists(NL) else SC   # 자연어 평가셋 우선
    recs = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    return recs[:limit] if limit else recs


def _primary(parsed):
    d = diagnose(parsed, recourse=False)
    if d["status"] != "ok":
        return "정보부족"
    g = min(d["goals"], key=lambda x: x["priority"] if x["priority"] else 999)
    return g["verdict"]


def run(generate_fn, records=None, limit=None, text_key="canonical"):
    records = records or load(limit)
    translate = make_translator(generate_fn)
    gold_parsed, pred_parsed = [], []
    valid = 0
    ex_hit = 0
    for r in prog(records, "translate"):
        text = r.get("nl") or r.get(text_key)
        gp = parse_dsl(r["gold_dsl"])
        pd = parse_dsl(translate(text))
        gold_parsed.append(gp); pred_parsed.append(pd)
        if "GOAL" in r["gold_dsl"] and not pd["errors"] and pd["goals"]:
            valid += 1
        if _primary(gp) == _primary(pd):
            ex_hit += 1
    slot_acc, exact = M.slot_accuracy(gold_parsed, pred_parsed)
    n = len(records)
    return {"n": n, "exact_match": exact, "dsl_valid_rate": valid / n if n else 0,
            "execution_accuracy_verdict": ex_hit / n if n else 0, "slot_accuracy": slot_acc}


def main():
    model = sys.argv[1] if len(sys.argv) > 1 else "mock"
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else None
    if model == "mock":
        gen = lambda p: 'GOAL "g" TARGET 10000000 KRW HORIZON 12 PRIORITY 1\nWEALTH START 5000000 KRW'
    else:
        from v2.slm import load_ollama
        gen = load_ollama(model)
    res = run(gen, limit=limit)
    json.dump(res, open(os.path.join(RES, "translation_%s.json" % model.replace(":", "_")), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("번역 평가 n=%d | EM %.3f | DSL유효 %.3f | 판정일치(EX) %.3f"
          % (res["n"], res["exact_match"], res["dsl_valid_rate"], res["execution_accuracy_verdict"]))
    print("슬롯 정확도:", res["slot_accuracy"])


if __name__ == "__main__":
    main()
