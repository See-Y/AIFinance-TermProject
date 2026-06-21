# -*- coding: utf-8 -*-
"""적대적/난이도 평가셋 빌드: 손으로 쓴 (nl, gold_dsl, type)에 엔진이 verdict 라벨링.

- gold_dsl은 깨끗한 DSL(의도된 수치만). NL은 한글수사·방해숫자·구어·혼합표기·암시기간·정보부족.
- verdict 라벨은 '내 주관'이 아니라 엔진(diagnose)이 부여 → 객관성 유지.
- round-trip(rt_ok)은 정보용 플래그(구어 등 일부러 어려운 표면형은 실패할 수 있음; 필터 아님).
출력: data/v2/adversarial.jsonl (run_eval/run_3arm/run_translation이 소비).
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "code"))
from v2.parser import parse_dsl
from v2.engine import diagnose
from v2.gen_verify import verify_paraphrase

ROOT = os.path.join(HERE, "..")
SRC = os.path.join(ROOT, "data", "v2", "adversarial_src.jsonl")
OUT = os.path.join(ROOT, "data", "v2", "adversarial.jsonl")


def _scenario_of(parsed):
    """parsed → verify_paraphrase용 scenario(금액 보존 확인). ?(None)은 제외."""
    goals = [{"target": g.get("target")} for g in parsed.get("goals", []) if g.get("target")]
    return {"goals": goals, "wealth": parsed.get("wealth", {}), "expenses": parsed.get("expenses", [])}


def label(rec):
    parsed = parse_dsl(rec["gold_dsl"])
    if parsed.get("errors") or parsed.get("needs_clarification"):
        cls, verdicts = "정보부족", ["정보부족"]
    else:
        d = diagnose(parsed, recourse=False)
        if d["status"] != "ok":
            cls, verdicts = "정보부족", ["정보부족"]
        else:
            verdicts = [g["verdict"] for g in d["goals"]]
            primary = min(d["goals"], key=lambda g: g["priority"] if g["priority"] else 999)
            cls = primary["verdict"]
    rt = verify_paraphrase(rec["nl"], _scenario_of(parsed))["ok"] if cls != "정보부족" else None
    return {"id": rec["id"], "type": rec["type"], "class": cls, "nl": rec["nl"],
            "gold_dsl": rec["gold_dsl"], "verdicts": verdicts, "rt_ok": rt,
            "note": rec.get("note", "")}


def build():
    src = [json.loads(l) for l in open(SRC, encoding="utf-8") if l.strip()]
    out = [label(r) for r in src]
    with open(OUT, "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return out


def main():
    out = build()
    from collections import Counter
    by_class = Counter(r["class"] for r in out)
    by_type = Counter(r["type"] for r in out)
    rt = Counter(r["rt_ok"] for r in out)
    print("적대적 평가셋 %d건 → %s" % (len(out), OUT))
    print("  class:", dict(by_class))
    print("  type :", dict(by_type))
    print("  rt_ok:", dict(rt), "(구어/한글수사 표면형은 False 가능, 정보용)")


if __name__ == "__main__":
    main()
