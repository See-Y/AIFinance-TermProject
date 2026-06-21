# -*- coding: utf-8 -*-
"""자가수정 루프: validator 피드백 + rollback 버퍼 + 최대 N회.

self_correct(initial_dsl, regenerate, max_iters=3) -> dict
  regenerate(prev_dsl, patches) -> new_dsl   # 주입형(LLM 자리; 테스트는 가짜)
반환: {status, final_dsl, parsed, validation, history, iters}
  status: "valid" | "needs_clarification" | "exhausted"
rollback: 본 적 있는 후보 중 patch 수가 가장 적은 것을 best로 보존.
"""
from v2.parser import parse_dsl
from v2.validator import validate


def _evaluate(dsl):
    parsed = parse_dsl(dsl)
    val = validate(parsed)
    return parsed, val, len(val["patches"])


def _terminal(val, nerr):
    if nerr == 0 and not val["needs_clarification"]:
        return "valid"
    if nerr == 0 and val["needs_clarification"]:
        return "needs_clarification"
    return None


def self_correct(initial_dsl, regenerate, max_iters=3):
    cur_dsl = initial_dsl
    parsed, val, nerr = _evaluate(cur_dsl)
    best = {"dsl": cur_dsl, "parsed": parsed, "val": val, "nerr": nerr}
    history = [{"dsl": cur_dsl, "n_errors": nerr}]

    status = _terminal(val, nerr)
    iters = 0
    while status is None and iters < max_iters:
        iters += 1
        try:
            cand = regenerate(cur_dsl, val["patches"])
        except Exception:
            break  # 재생성 실패 -> best 반환(exhausted)
        cur_dsl = cand
        parsed, val, nerr = _evaluate(cand)
        history.append({"dsl": cand, "n_errors": nerr})
        if nerr < best["nerr"]:
            best = {"dsl": cand, "parsed": parsed, "val": val, "nerr": nerr}
        st = _terminal(val, nerr)
        if st is not None:
            status = st
            best = {"dsl": cand, "parsed": parsed, "val": val, "nerr": nerr}
            break

    if status is None:
        status = "exhausted"
    return {"status": status, "final_dsl": best["dsl"], "parsed": best["parsed"],
            "validation": best["val"], "history": history, "iters": iters}
