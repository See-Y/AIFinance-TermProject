# -*- coding: utf-8 -*-
"""3-arm 비교용 어댑터.
  A arm_plain : NL -> LLM이 판정 직접 출력(DSL·엔진 없음)
  B arm_direct: NL -> LLM이 파라미터 직접 추출 -> 엔진 (DSL/validator/자가수정 없음)
  C arm_ours  : NL -> DSL + validator + 자가수정 -> 엔진 (우리 시스템)
각 arm은 시나리오의 '최우선(priority 1) 목표' 판정 1개를 반환(셋 다 동일 단위로 비교).
"""
import re
import json
from v2.slm import make_translator
from v2.pipeline import process_and_diagnose
from v2.engine import diagnose

VERDICTS = ("달성가능", "조건부가능", "비현실적")


def parse_verdict(raw):
    for v in VERDICTS:
        if v in raw:
            return v
    if re.search(r"불가능|어렵|힘들|불가", raw):
        return "비현실적"
    if re.search(r"가능", raw):
        return "달성가능"
    return "비현실적"   # 파싱 실패 시 보수적


def _primary(diag):
    if not diag or not diag.get("goals"):
        return None
    g = min(diag["goals"], key=lambda x: x["priority"] if x["priority"] else 999)
    return g["verdict"]


# ---- Arm A: 순수 LLM 직접 판정 ----
PLAIN_PROMPT = ("너는 재무 상담가다. 아래 상황에서 가장 중요한(최우선) 목표의 달성 가능성을 "
                "한 단어로만 판정해라. 보기: 달성가능 / 조건부가능 / 비현실적. 설명 없이 단어 하나만.\n"
                "상황: %s\n판정:")


def arm_plain(text, generate_fn):
    return parse_verdict(generate_fn(PLAIN_PROMPT % text))


# ---- Arm B: LLM 파라미터 직접 추출 -> 엔진 ----
DIRECT_PROMPT = ('아래 상황에서 재무 파라미터를 JSON으로만 추출해라(설명 금지).\n'
                 '형식: {"start":정수원,"contrib":월정수원,'
                 '"goals":[{"target":정수원,"horizon":개월,"priority":정수}],"risk":"low|mid|high"}\n'
                 '상황: %s\nJSON:')


def _parse_json(raw):
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def _params_to_parsed(params):
    goals = []
    for g in params.get("goals", []) or []:
        goals.append({"label": g.get("label", "goal"), "target": g.get("target"),
                      "horizon_months": g.get("horizon"), "priority": g.get("priority", 1)})
    return {"goals": goals,
            "wealth": {"start": params.get("start", 0) or 0,
                       "contrib": params.get("contrib", 0) or 0},
            "risk": params.get("risk", "mid") if params.get("risk") in ("low", "mid", "high") else "mid",
            "expenses": [], "needs_clarification": []}


def arm_direct(text, generate_fn):
    params = _parse_json(generate_fn(DIRECT_PROMPT % text))
    if not params or not params.get("goals"):
        return "비현실적"   # 추출 실패 -> 보수적(검증·자가수정 없음의 한계)
    try:
        return _primary(diagnose(_params_to_parsed(params))) or "비현실적"
    except Exception:
        return "비현실적"


# ---- Arm C: 우리 시스템 ----
def arm_ours(text, generate_fn, youth=None):
    tr = make_translator(generate_fn)
    r = process_and_diagnose(text, tr, youth=youth)
    if r["status"] != "valid":
        return None   # 정보부족/소진 -> 별도 처리
    return _primary(r["diagnosis"])
