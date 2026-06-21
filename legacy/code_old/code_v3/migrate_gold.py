# -*- coding: utf-8 -*-
"""기존 평가셋의 text gold_dsl(GOAL/WEALTH/...) → v3 Plan(...) 소스로 1:1 변환.

목적: NL 입력·시나리오는 DSL 표면과 무관하므로 *재생성 불필요*. gold의 '형식'만
v3로 바꿔(의미 동일) v3 번역 평가(EM/슬롯)와 v3 파이프라인에 쓸 수 있게 한다.

동작: 각 레코드의 gold_dsl을 v2 파서로 구조화 → Plan(...) 소스 생성 → v3로 compile해
검증하고, 엔진 판정이 기존 class와 일치하는지 확인(정보부족 abstain은 제외).
산출: data/v2/*_v3.jsonl (원본 + gold_plan 필드 추가). 원본은 보존.
"""
import os
import sys
import json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, ".."))
from v2.parser import parse_dsl
from v3.compiler import compile_plan
from v3 import engine_v3

DATA = os.path.join(HERE, "..", "..", "data", "v2")
ENGINE_VERDICTS = ("달성가능", "조건부가능", "비현실적")


def parsed_to_plan_src(pr):
    flows = []
    c = pr["wealth"].get("contrib") or 0
    if c:
        flows.append("Contribution(%d)" % c)
    for e in pr.get("expenses", []):
        if e.get("amount") and e.get("due_months") is not None:
            flows.append('Expense(%r, %d, due="+%dm")'
                         % (e["label"], e["amount"], int(round(e["due_months"]))))
    goals = []
    for g in pr["goals"]:
        if None in (g["target"], g["horizon_months"], g["priority"]):
            return None
        goals.append('Goal(%r, target=%d, horizon=%d, priority=%d)'
                     % (g["label"], g["target"], int(round(g["horizon_months"])), g["priority"]))
    if not goals:
        return None
    return ("Plan(wealth=Wealth(start=%d), flows=[%s], goals=[%s], risk=%r)"
            % (pr["wealth"].get("start") or 0, ", ".join(flows), ", ".join(goals),
               pr.get("risk", "mid")))


def _primary(goals):
    g = min(goals, key=lambda x: x["priority"] if x["priority"] else 999)
    return g["verdict"]


def migrate_file(fn, write=True):
    path = os.path.join(DATA, fn)
    recs = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    ok = mism = skipped = 0
    out = []
    for r in recs:
        pr = parse_dsl(r["gold_dsl"])
        src = parsed_to_plan_src(pr)
        rec = dict(r)
        if src is None:
            skipped += 1
        else:
            res = compile_plan(src)
            if res.ok:
                ok += 1
                rec["gold_plan"] = src
                if r.get("class") in ENGINE_VERDICTS:
                    v = _primary(engine_v3.diagnose(res.engine_input)["goals"])
                    if v != r["class"]:
                        mism += 1
            else:
                skipped += 1
        out.append(rec)
    if write:
        op = os.path.join(DATA, fn.replace(".jsonl", "_v3.jsonl"))
        with open(op, "w", encoding="utf-8") as f:
            for r in out:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return {"n": len(recs), "compiled": ok, "skipped": skipped, "verdict_mismatch": mism}


def main():
    for fn in ["nl.jsonl", "adversarial.jsonl"]:
        if not os.path.exists(os.path.join(DATA, fn)):
            continue
        st = migrate_file(fn)
        print("%s: n=%d | Plan 변환 %d | 건너뜀 %d | 엔진판정 불일치 %d → %s"
              % (fn, st["n"], st["compiled"], st["skipped"], st["verdict_mismatch"],
                 fn.replace(".jsonl", "_v3.jsonl")))


if __name__ == "__main__":
    main()
