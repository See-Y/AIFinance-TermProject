# -*- coding: utf-8 -*-
"""B(LLM)가 낸 JSON 스키마 검증 → 오류 메시지 리스트(자가수정 피드백·ER 판정용).
빈 리스트 = 유효(= to_dp.gold 실행 가능). 규칙: 타입·범위·우선순위유일·청년자격/한도·선호집합.
"""
from core import youth

ASSETS = {"deposit", "bond", "stock"}


def _isnum(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def schema_validate(schema):
    E = []
    if not isinstance(schema, dict):
        return ["schema가 dict가 아님"]

    goals = schema.get("goals")
    if not isinstance(goals, list) or not goals:
        E.append("goals: 1개 이상 필요")
    else:
        prios = []
        for i, g in enumerate(goals):
            if not isinstance(g, dict):
                E.append("goals[%d]: dict 아님" % i); continue
            if not (isinstance(g.get("label"), str) and g["label"]):
                E.append("goals[%d].label 누락" % i)
            if not (_isnum(g.get("target")) and g["target"] > 0):
                E.append("goals[%d].target>0 필요" % i)
            if not (_isnum(g.get("horizon_months")) and g["horizon_months"] > 0):
                E.append("goals[%d].horizon_months>0 필요" % i)
            if not isinstance(g.get("priority"), int) or isinstance(g.get("priority"), bool):
                E.append("goals[%d].priority 정수 필요" % i)
            else:
                prios.append(g["priority"])
        if len(prios) != len(set(prios)):
            E.append("goals.priority 중복")

    al = schema.get("assets_liquid", {})
    if not isinstance(al, dict):
        E.append("assets_liquid: dict 필요")
    else:
        for k, v in al.items():
            if not (_isnum(v) and v >= 0):
                E.append("assets_liquid.%s: 0이상 숫자" % k)

    prof = schema.get("profile", {})
    if isinstance(prof, dict):
        inc = prof.get("monthly_income", [])
        if not (isinstance(inc, list) and all(_isnum(x) and x >= 0 for x in inc)):
            E.append("profile.monthly_income: 0이상 숫자 리스트")

    for i, a in enumerate(schema.get("accounts_locked", []) or []):
        if not isinstance(a, dict):
            E.append("accounts_locked[%d]: dict" % i); continue
        prod = a.get("product")
        if prod not in youth.PRODUCTS:
            E.append("accounts_locked[%d].product '%s' 미존재" % (i, prod)); continue
        cap = youth.PRODUCTS[prod]["monthly_cap"]
        if a.get("tier") not in ("일반", "우대"):
            E.append("accounts_locked[%d].tier 일반/우대 필요" % i)
        for seg in (a.get("contributions", []) or []):
            amt = seg.get("amount") if isinstance(seg, dict) else None
            if not _isnum(amt) or amt < 0:
                E.append("accounts_locked[%d] 납입액 숫자 필요" % i)
            elif amt > cap:
                E.append("accounts_locked[%d] 납입 %s>한도 %s" % (i, amt, cap))
            for key in ("start", "end"):
                v = seg.get(key) if isinstance(seg, dict) else None
                if v is not None and not _isnum(v):
                    E.append("accounts_locked[%d] 납입.%s 숫자/누락만 허용" % (i, key))

    pa = schema.get("preferred_assets", []) or []
    if not isinstance(pa, list) or any(x not in ASSETS for x in pa):
        E.append("preferred_assets: deposit/bond/stock 부분집합만")

    if not isinstance(schema.get("cashflows", {}), dict):
        E.append("cashflows: dict 필요")
    return E
