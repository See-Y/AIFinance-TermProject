# -*- coding: utf-8 -*-
"""외부 LLM paraphrase 인제스트 + round-trip 검증 필터.

ingest_paraphrases(paraphrases, scenarios_by_id) -> (accepted, rejected)
  paraphrases: [{"id": base_id, "utterance": 한국어}]
  scenarios_by_id: {base_id: scenario_record(scenario/gold_dsl/verdicts)}
검증 통과(번호보존)분만 accepted. gold_dsl·verdicts를 자연어 인스턴스에 부착.
"""
from v2.gen_verify import verify_paraphrase


def ingest_paraphrases(paraphrases, scenarios_by_id):
    accepted, rejected = [], []
    for p in paraphrases:
        sid = p["id"]
        sc = scenarios_by_id.get(sid)
        if sc is None:
            rejected.append({"base_id": sid, "input": p.get("utterance", ""),
                             "verify": {"ok": False, "missing": [], "reason": "unknown id"}})
            continue
        v = verify_paraphrase(p["utterance"], sc["scenario"])
        rec = {"base_id": sid, "input": p["utterance"],
               "gold_dsl": sc["gold_dsl"], "verdicts": sc["verdicts"], "verify": v}
        (accepted if v["ok"] else rejected).append(rec)
    return accepted, rejected
