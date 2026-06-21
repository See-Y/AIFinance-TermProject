# -*- coding: utf-8 -*-
"""B 조건 프롬프트: LLM이 상담글을 JSON 스키마로 형식화(autoformulation). 계산은 엔진(DP)이 한다."""
SCHEMA_SPEC = (
"{\n"
'  "profile": {"age": <int>, "monthly_income": [<원,int> ...]},\n'
'  "assets_liquid": {"cash": <원>, "stock": <원>, "bond": <원>},\n'
'  "accounts_locked": [{"product": "future|housing|leap", "tier": "일반|우대",\n'
'                       "balance_start": <원>, "contributions": [{"amount": <원/월>, "start": <개월>, "end": <개월|null>}]}],\n'
'  "cashflows": {\n'
'     "fixed_expenses": [{"label": "<>", "amount": <원/월 또는 [lo,hi]>}],\n'
'     "fixed_incomes":  [{"label": "<>", "amount": <원/월>}],\n'
'     "oneoff":         [{"label": "<>", "amount": <원, +지출/−유입>, "at_month": <개월>}]\n'
'  },\n'
'  "goals": [{"label": "<>", "target": <원>, "horizon_months": <int>, "priority": <int, 1=최고·유일>}],\n'
'  "preferred_assets": ["deposit"|"bond"|"stock" ...]  // 무지정이면 []\n'
"}")
_INSTR = (
"너는 한국 사회초년생의 재무 상담글을 아래 JSON 스키마로 '형식화'만 한다(판단·계산·설명 금지).\n"
"금액은 원 단위 정수(만=×1e4, 억=×1e8). 언급 안 된 항목은 비우거나 0/[]. 출력은 JSON만, 코드펜스 금지.\n\n"
"[스키마]\n" + SCHEMA_SPEC + "\n")


def prompt_b(nl, feedback=None):
    p = _INSTR + "\n[상담글]\n" + str(nl) + "\n"
    if feedback:
        p += "\n[직전 출력의 오류 — 고쳐서 다시 JSON만 출력]\n- " + "\n- ".join(feedback) + "\n"
    return p
