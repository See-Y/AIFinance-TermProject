# -*- coding: utf-8 -*-
"""DSL v2 파서: 다목표·우선순위. 텍스트 -> 구조화 dict.

반환:
  goals: [{label, target(int|None), horizon_months(float|None), priority(int|None)}]
  wealth: {start(int|None), contrib(int|None)}
  risk: "low"|"mid"|"high"
  expenses: [{label, amount(int|None), due_months(float|None)}]
  needs_clarification: [str]   # 예: "goal[0].target", "wealth.start"
  errors: [str]                # 구문 오류
"""
import re
from datetime import date
from v2 import config


def _amount(tok):
    if tok == "?":
        return None
    return int(tok)


def _timepoint(toks):
    s = " ".join(toks).strip()
    m = re.match(r"\+\s*(\d+)\s*months?", s)
    if m:
        return float(int(m.group(1)))
    m = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        y, mo, d = map(int, m.groups())
        delta = (date(y, mo, d) - config.TODAY).days
        return round(delta / config.DAYS_PER_MONTH, 2)
    return None


def _strip_label(tok):
    return tok.strip('"')


def parse_dsl(text):
    res = {"goals": [], "wealth": {"start": None, "contrib": 0},
           "risk": config.DEFAULT_RISK, "expenses": [],
           "needs_clarification": [], "errors": []}
    has_wealth = False
    gi = 0
    for raw in text.strip().splitlines():
        line = raw.strip()
        if not line:
            continue
        tok = line.split()
        up = [t.upper() for t in tok]
        kw = up[0]
        try:
            if kw == "GOAL":
                label = _strip_label(tok[1])
                target = _amount(tok[up.index("TARGET") + 1])
                htok = tok[up.index("HORIZON") + 1]
                horizon = None if htok == "?" else float(int(htok))
                ptok = tok[up.index("PRIORITY") + 1]
                priority = None if ptok == "?" else int(ptok)
                res["goals"].append({"label": label, "target": target,
                                     "horizon_months": horizon, "priority": priority})
                if target is None:
                    res["needs_clarification"].append("goal[%d].target" % gi)
                if horizon is None:
                    res["needs_clarification"].append("goal[%d].horizon" % gi)
                if priority is None:
                    res["needs_clarification"].append("goal[%d].priority" % gi)
                gi += 1
            elif kw == "WEALTH":
                has_wealth = True
                res["wealth"]["start"] = _amount(tok[up.index("START") + 1])
                if "CONTRIB" in up:
                    c = _amount(tok[up.index("CONTRIB") + 1])
                    res["wealth"]["contrib"] = 0 if c is None else c
                    if c is None:
                        res["needs_clarification"].append("wealth.contrib")
                if res["wealth"]["start"] is None:
                    res["needs_clarification"].append("wealth.start")
            elif kw == "RISK":
                lv = tok[1].lower()
                if lv in config.RISK_LEVELS:
                    res["risk"] = lv
                # RISK는 선택 항목: '?'·미상·오타면 에러 없이 기본값(mid) 유지
                # (SLM이 미언급 위험을 'RISK ?'로 흘려도 파이프라인이 죽지 않게)
            elif kw == "EXPENSE":
                label = _strip_label(tok[1])
                amount = _amount(tok[2])
                due = _timepoint(tok[up.index("DUE") + 1:])
                res["expenses"].append({"label": label, "amount": amount, "due_months": due})
            else:
                res["errors"].append("unknown statement: %s" % kw)
        except (IndexError, ValueError) as e:
            res["errors"].append("parse error in '%s': %s" % (line, e))

    if not has_wealth:
        res["needs_clarification"].append("wealth.start")
    res["needs_clarification"] = sorted(set(res["needs_clarification"]))
    return res
