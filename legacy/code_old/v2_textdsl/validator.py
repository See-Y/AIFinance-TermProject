# -*- coding: utf-8 -*-
"""DSL v2 validator (L0 문법 / L1 타입·범위 / L2 정합) + error-patch.

validate(parsed) -> {"ok": bool, "patches": [patch...], "needs_clarification": [str]}
patch = {"error_class", "invalid_token", "constraint", "instruction"}
"""
from v2 import config


def _patch(ec, token, constraint, instruction):
    return {"error_class": ec, "invalid_token": token,
            "constraint": constraint, "instruction": instruction}


def validate(parsed):
    patches = []
    clar = list(parsed.get("needs_clarification", []))

    # L0 문법 오류
    for e in parsed.get("errors", []):
        patches.append(_patch("SYNTAX", e,
                              "프로그램은 GOAL/WEALTH/RISK/EXPENSE 문법을 따라야 함",
                              "구문 오류를 수정해 다시 생성하세요: %s" % e))

    goals = parsed.get("goals", [])
    wealth = parsed.get("wealth") or {}

    # 구조: 목표 1개 이상
    if len(goals) < 1:
        patches.append(_patch("STRUCTURE", "GOAL",
                              "GOAL >= 1 (목표가 최소 하나 필요)",
                              "사용자의 재무 목표를 GOAL 문으로 최소 하나 생성하세요."))

    # L1 목표별 타입·범위
    priorities = []
    for i, g in enumerate(goals):
        t = g.get("target")
        if t is not None and t <= 0:
            patches.append(_patch("RANGE", "TARGET %s" % t, "TARGET > 0",
                                  "목표 금액은 0보다 커야 합니다(goal[%d])." % i))
        h = g.get("horizon_months")
        if h is not None and not (0 < h <= config.HORIZON_MAX_MONTHS):
            patches.append(_patch("RANGE", "HORIZON %s" % int(h),
                                  "0 < HORIZON <= %d (months)" % config.HORIZON_MAX_MONTHS,
                                  "기한이 범위를 벗어났습니다(goal[%d]). 본 시스템은 단기(≤%d개월)만 "
                                  "지원합니다. 범위 내로 정정하거나 사용자에게 확인하세요."
                                  % (i, config.HORIZON_MAX_MONTHS)))
        p = g.get("priority")
        if p is not None:
            priorities.append(p)
            if p < 1:
                patches.append(_patch("RANGE", "PRIORITY %s" % p, "PRIORITY >= 1",
                                      "우선순위는 1 이상의 정수여야 합니다(goal[%d])." % i))

    # L2 정합: 우선순위 유일성
    dups = sorted({p for p in priorities if priorities.count(p) > 1})
    if dups:
        patches.append(_patch("CONFLICT", "PRIORITY %s" % dups,
                              "모든 목표의 우선순위는 서로 달라야 함(우선순위 유일성)",
                              "중복된 우선순위 %s 를 서로 다른 값으로 정정하세요." % dups))

    # 자금
    start = wealth.get("start")
    if start is not None and start < 0:
        patches.append(_patch("RANGE", "START %s" % start, "START >= 0",
                              "현재 보유자금은 음수가 될 수 없습니다."))
    c = wealth.get("contrib")
    if c is not None and c < 0:
        patches.append(_patch("RANGE", "CONTRIB %s" % c, "CONTRIB >= 0",
                              "월 저축액은 음수가 될 수 없습니다."))
    if c is not None and config.CONTRIB_MAX is not None and c > config.CONTRIB_MAX:
        patches.append(_patch("RANGE", "CONTRIB %s" % c,
                              "CONTRIB <= %d (월 저축 한도)" % config.CONTRIB_MAX,
                              "월 저축액이 한도(%d원)를 초과합니다. 한도 내로 정정하세요."
                              % config.CONTRIB_MAX))

    clar = sorted(set(clar))
    ok = (len(patches) == 0 and len(clar) == 0)
    return {"ok": ok, "patches": patches, "needs_clarification": clar}
