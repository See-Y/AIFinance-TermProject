# -*- coding: utf-8 -*-
"""B 러너: LLM→JSON 스키마→검증(→자가수정)→DP. gen은 주입형(prompt->str)."""
from v3.exp.prompt_b import prompt_b
from v3.exp.parse import extract_json
from v3.exp.schema_validate import schema_validate
from v3.casegen.to_dp import gold


def run_b(nl, gen, self_correct=False, max_iter=3, imax=800):
    raw = gen(prompt_b(nl))
    schema = extract_json(raw)
    errs = ["JSON 파싱 실패"] if schema is None else schema_validate(schema)
    iters = 0
    while self_correct and errs and iters < max_iter:
        iters += 1
        raw = gen(prompt_b(nl, feedback=errs))
        schema = extract_json(raw)
        errs = ["JSON 파싱 실패"] if schema is None else schema_validate(schema)
    if errs:
        return {"exec_ok": False, "errors": errs, "answer": None, "iters": iters, "schema": schema}
    goals = gold(schema, imax=imax, p_full="mc")["goals"]
    ans = [{"label": g["label"], "E_ratio": g["E_ratio"], "P_full": g["P_full"]} for g in goals]
    return {"exec_ok": True, "answer": ans, "iters": iters, "schema": schema, "errors": []}
