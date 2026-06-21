# -*- coding: utf-8 -*-
"""A 러너: 순수 LLM 직접 추정. gen은 주입형(prompt->str). 테스트는 mock, 실제는 Ollama."""
from experiment.prompt_a import prompt_a
from experiment.parse import extract_json


def run_a(nl, gen):
    raw = gen(prompt_a(nl))
    obj = extract_json(raw)
    goals = obj.get("goals") if isinstance(obj, dict) else (obj if isinstance(obj, list) else None)
    ans = []
    if isinstance(goals, list):
        for g in goals:
            if isinstance(g, dict):
                ans.append({"label": g.get("label"), "E_ratio": g.get("E_ratio"), "P_full": g.get("P_full")})
    return {"answer": ans, "raw": raw}
