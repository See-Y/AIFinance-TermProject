# -*- coding: utf-8 -*-
"""gold-first 데이터셋 생성·export·round-trip 자기검증."""
import json, os, time
from collections import Counter
from v2 import datagen
from v2.gen_verify import verify_paraphrase

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "data", "v2")


def build(n_per_class=100, seed=42):
    os.makedirs(OUT, exist_ok=True)
    t = time.time()
    recs = datagen.generate_dataset(n_per_class=n_per_class, seed=seed, max_tries=40000)
    dt = time.time() - t

    # scenarios.jsonl
    with open(os.path.join(OUT, "scenarios.jsonl"), "w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    # paraphrase_input.jsonl (외부 LLM 입력용: id + canonical)
    with open(os.path.join(OUT, "paraphrase_input.jsonl"), "w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps({"id": r["id"], "canonical": r["canonical"]}, ensure_ascii=False) + "\n")

    # round-trip 자기검증(canonical은 모든 금액 보존되어야 -> 100% 기대)
    npass = sum(verify_paraphrase(r["canonical"], r["scenario"])["ok"] for r in recs)

    cls = Counter(r["class"] for r in recs)
    ng = Counter(len(r["scenario"]["goals"]) for r in recs)
    pg = Counter(v for r in recs for v in r["verdicts"])
    print("생성 %d건 (%.1fs)" % (len(recs), dt))
    print("primary-goal class 분포:", dict(cls))
    print("목표 개수 분포:", dict(ng))
    print("per-goal 판정 분포:", dict(pg))
    print("round-trip 자기검증 통과: %d/%d (%.1f%%)" % (npass, len(recs), 100 * npass / len(recs)))
    print("저장:", os.path.relpath(os.path.join(OUT, "scenarios.jsonl"), ROOT),
          "/", os.path.relpath(os.path.join(OUT, "paraphrase_input.jsonl"), ROOT))
    return recs


if __name__ == "__main__":
    build()
