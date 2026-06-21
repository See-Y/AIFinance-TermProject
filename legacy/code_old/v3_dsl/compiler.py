# -*- coding: utf-8 -*-
"""DSL v3 컴파일러: 소스(파이썬 임베디드 DSL) -> typed IR -> 엔진 입력.

절대 LLM 코드를 실행하지 않는다(exec/eval 미사용). ast로 파싱하고 노드를 직접 '해석'해
dataclass IR을 만든 뒤, 시맨틱 검사와 lowering(시간축→월별 현금흐름)을 수행한다.

compile_plan(src) -> CompileResult(ok, plan, engine_input, diagnostics)
"""
import ast
import re
from dataclasses import dataclass, field
from datetime import date

from v2 import config as v2config
from v2 import youth as youth_mod
from v3 import nodes as N
from v3.diagnostics import Diagnostic, did_you_mean


# ───────────────────────── 결과 컨테이너 ─────────────────────────
@dataclass
class CompileResult:
    ok: bool
    plan: object = None
    engine_input: dict = None
    diagnostics: list = field(default_factory=list)

    def feedback(self):
        return "\n".join(d.format() for d in self.diagnostics)


# ───────────────────────── P1: 파싱 ─────────────────────────
def parse(src):
    try:
        return ast.parse(src, mode="exec"), []
    except SyntaxError as e:
        return None, [Diagnostic("SYNTAX", "error", "program",
                                 "구문 오류: %s" % e.msg, loc=(e.lineno, e.offset),
                                 fix="줄 %s의 파이썬 구문을 수정하세요" % e.lineno)]


# ───────────────────────── P2: AST allowlist ─────────────────────────
_ALLOWED = (ast.Module, ast.Expr, ast.Assign, ast.Name, ast.Load, ast.Store,
            ast.Constant, ast.Call, ast.keyword, ast.List, ast.Tuple,
            ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.UnaryOp, ast.USub)


def check_allowlist(tree):
    diags = []
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED):
            loc = (getattr(node, "lineno", None), getattr(node, "col_offset", None))
            diags.append(Diagnostic("DISALLOWED_NODE", "error", type(node).__name__,
                                    "허용되지 않은 구문(%s). 임포트·속성호출·루프·람다 등은 금지"
                                    % type(node).__name__, loc=loc,
                                    fix="정의된 생성자(Plan/Goal/...)와 숫자·문자 리터럴만 사용"))
    return diags


# ───────────────────────── P3: 해석(비실행) → IR ─────────────────────────
def _loc(node):
    return (getattr(node, "lineno", None), getattr(node, "col_offset", None))


def _eval(node, env, diags):
    """허용 표현식만 해석. 절대 실행(eval/exec) 아님 — 우리가 노드를 직접 읽는다."""
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in env:
            return env[node.id]
        diags.append(Diagnostic("UNKNOWN_NAME", "error", node.id,
                                "정의되지 않은 이름 '%s'" % node.id, loc=_loc(node),
                                fix="상수로 먼저 정의하거나 숫자 리터럴 사용"))
        return None
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        v = _eval(node.operand, env, diags)
        return -v if isinstance(v, (int, float)) else None
    if isinstance(node, ast.BinOp):
        a = _eval(node.left, env, diags)
        b = _eval(node.right, env, diags)
        if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
            return None
        if isinstance(node.op, ast.Add):
            return a + b
        if isinstance(node.op, ast.Sub):
            return a - b
        if isinstance(node.op, ast.Mult):
            return a * b
        return None
    if isinstance(node, (ast.List, ast.Tuple)):
        return [_eval(e, env, diags) for e in node.elts]
    if isinstance(node, ast.Call):
        return _eval_call(node, env, diags)
    diags.append(Diagnostic("DISALLOWED_NODE", "error", type(node).__name__,
                            "해석 불가 표현식(%s)" % type(node).__name__, loc=_loc(node)))
    return None


def _eval_call(node, env, diags):
    if not isinstance(node.func, ast.Name):
        diags.append(Diagnostic("DISALLOWED_NODE", "error", "call",
                                "함수 호출 형태가 허용되지 않음", loc=_loc(node)))
        return None
    fname = node.func.id
    # 단위 헬퍼: 만(800) / 억(1)
    if fname in N.UNIT_HELPERS:
        if node.args:
            v = _eval(node.args[0], env, diags)
            return v * N.UNIT_HELPERS[fname] if isinstance(v, (int, float)) else None
        return None
    if fname not in N.NODES:
        sug = did_you_mean(fname, N.NODES)
        diags.append(Diagnostic("UNKNOWN_CALL", "error", fname,
                                "정의되지 않은 노드 '%s'" % fname, loc=_loc(node),
                                suggestions=sug,
                                signature=N.signature(sug[0]) if sug else "",
                                fix="정의된 노드명으로 정정"))
        return None
    cls = N.NODES[fname]
    names = N.field_names(cls)
    kwargs = {}
    for i, a in enumerate(node.args):           # 위치 인자
        if i < len(names):
            kwargs[names[i]] = _eval(a, env, diags)
    for kw in node.keywords:                    # 키워드 인자
        if kw.arg in names:
            kwargs[kw.arg] = _eval(kw.value, env, diags)
        else:
            sug = did_you_mean(kw.arg, names)
            diags.append(Diagnostic("UNKNOWN_KEYWORD", "error", "%s.%s" % (fname, kw.arg),
                                    "'%s'는 %s의 인자가 아님" % (kw.arg, fname), loc=_loc(node),
                                    suggestions=sug, signature=N.signature(fname),
                                    fix="시그니처의 인자명을 사용"))
    missing = [r for r in N.required_fields(cls) if r not in kwargs]
    if missing:
        diags.append(Diagnostic("MISSING_SLOT", "error", fname,
                                "필수 인자 누락: %s" % ", ".join(missing), loc=_loc(node),
                                signature=N.signature(fname), fix="누락 인자를 채우세요"))
        return None
    try:
        return cls(**kwargs)
    except TypeError as e:
        diags.append(Diagnostic("TYPE", "error", fname, "인자 오류: %s" % e, loc=_loc(node),
                                signature=N.signature(fname)))
        return None


def interp(tree):
    diags = []
    env = {}
    plan = None
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign):
            val = _eval(stmt.value, env, diags)
            for t in stmt.targets:
                if isinstance(t, ast.Name):
                    env[t.id] = val
        elif isinstance(stmt, ast.Expr):
            val = _eval(stmt.value, env, diags)
            if isinstance(val, N.Plan):
                plan = val
    if plan is None and not any(d.code == "SYNTAX" for d in diags):
        diags.append(Diagnostic("MISSING_SLOT", "error", "Plan",
                                "최상위 Plan(...) 호출이 없습니다", suggestions=["Plan"],
                                signature=N.signature("Plan"), fix="전체를 Plan(...)으로 감싸세요"))
    return plan, diags


# ───────────────────────── P3.5: 시맨틱 검사 ─────────────────────────
def semantic(plan):
    diags = []
    if not isinstance(plan, N.Plan):
        return diags
    goals = plan.goals or []
    if len(goals) < 1:
        diags.append(Diagnostic("MISSING_SLOT", "error", "Plan.goals",
                                "목표(Goal)가 최소 하나 필요", fix="Goal(...)을 추가"))
    pris = []
    for i, g in enumerate(goals):
        if not isinstance(g, N.Goal):
            continue
        if g.target is not None and g.target <= 0:
            diags.append(Diagnostic("RANGE", "error", 'Goal "%s".target' % g.label,
                                    "목표 금액은 0보다 커야 함", fix="target>0"))
        if g.horizon is not None and not (0 < g.horizon <= v2config.HORIZON_MAX_MONTHS):
            diags.append(Diagnostic("RANGE", "error", 'Goal "%s".horizon' % g.label,
                                    "기한은 1~%d개월" % v2config.HORIZON_MAX_MONTHS,
                                    fix="범위 내로(단기 전용)"))
        if g.priority is not None:
            pris.append(g.priority)
            if g.priority < 1:
                diags.append(Diagnostic("RANGE", "error", 'Goal "%s".priority' % g.label,
                                        "우선순위는 1 이상", fix="priority>=1"))
    dups = sorted({p for p in pris if pris.count(p) > 1})
    if dups:
        diags.append(Diagnostic("DUP_PRIORITY", "error", "goals",
                                "우선순위 중복: %s" % dups, fix="서로 다른 정수로"))
    if isinstance(plan.wealth, N.Wealth) and plan.wealth.start is not None and plan.wealth.start < 0:
        diags.append(Diagnostic("RANGE", "error", "Wealth.start", "보유자금은 음수 불가", fix="start>=0"))
    for a in (plan.accounts or []):
        if not isinstance(a, N.Account):
            continue
        if a.product not in youth_mod.PRODUCTS:
            sug = did_you_mean(a.product, youth_mod.PRODUCTS)
            diags.append(Diagnostic("INELIGIBLE", "error", "Account.product",
                                    "알 수 없는 상품 '%s'" % a.product, suggestions=sug,
                                    fix="future/leap/housing 중 하나"))
            continue
        cap = youth_mod.PRODUCTS[a.product]["monthly_cap"]
        if a.monthly is not None and a.monthly > cap:
            diags.append(Diagnostic("CAP_EXCEEDED", "error", "Account.monthly",
                                    "월 납입 %s > 한도 %s" % (a.monthly, cap),
                                    fix="상품 월한도 이내로"))
    return diags


# ───────────────────────── 시점(Time) 정규화 ─────────────────────────
def _months(s):
    if isinstance(s, (int, float)):
        return int(round(s))
    if s is None:
        return None
    s = str(s).strip()
    m = re.match(r"^([+-]?\d+)\s*m?$", s)
    if m:
        return int(m.group(1))
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})$", s)
    if m:
        y, mo, d = map(int, m.groups())
        return int(round((date(y, mo, d) - v2config.TODAY).days / v2config.DAYS_PER_MONTH))
    return None


# ───────────────────────── P4: lowering (시간축→월별 현금흐름) ─────────────────────────
def lower(plan):
    diags = []
    goals_ir = []
    for g in (plan.goals or []):
        if isinstance(g, N.Goal):
            goals_ir.append({"label": g.label, "target": g.target,
                             "horizon_months": float(g.horizon), "priority": g.priority,
                             "flexible": g.flexible})
    T = int(max([g["horizon_months"] for g in goals_ir], default=0))
    contrib = [0.0] * (T + 1)
    outflows = {}

    def add_out(t, amt):
        if 0 <= t <= T:
            outflows[t] = outflows.get(t, 0.0) + amt

    for fl in (plan.flows or []):
        if isinstance(fl, N.Contribution):
            s = _months(fl.start) or 0
            e = _months(fl.end) if fl.end is not None else T
            if e < s:
                diags.append(Diagnostic("TIME_CONFLICT", "error", "Contribution",
                                        "end(%s) < start(%s)" % (e, s), fix="end>=start"))
            for t in range(max(0, s), min(T, e)):
                contrib[t] += fl.amount
        elif isinstance(fl, N.Inflow):
            add_out(_months(fl.at), -fl.amount)        # 음수=유입
        elif isinstance(fl, N.Expense):
            add_out(_months(fl.due), +fl.amount)
        elif isinstance(fl, N.RecurringExpense):
            s = _months(fl.start) or 0
            e = _months(fl.end) if fl.end is not None else T
            for t in range(max(0, s), min(T + 1, e + 1)):
                add_out(t, +fl.amount)

    # 청년상품: 적립기간 동안 유동자금 차감(잠금) + 만기에 수령액 유입
    youth = None
    for a in (plan.accounts or []):
        if not isinstance(a, N.Account) or a.product not in youth_mod.PRODUCTS:
            continue
        p = youth_mod.PRODUCTS[a.product]
        mat = p["maturity_months"]
        start = _months(a.start) or 0
        mat_month = start + mat                         # 만기 도래 시점(현재 기준)
        for t in range(max(0, start), min(T, mat_month)):
            contrib[t] -= a.monthly                     # 유동자금에서 계좌로 잠금
        mv = youth_mod.matured_value(a.monthly, mat, a.tier, a.product)
        add_out(mat_month, -mv)                          # 만기수령액 유입(범위 내일 때만)
        youth = {"monthly": a.monthly, "tier": a.tier, "product": a.product, "start": start}

    income = plan.profile.income if isinstance(plan.profile, N.Profile) else None
    if income:
        peak = max((contrib[t] + sum(v for tt, v in outflows.items() if tt == t and v > 0)
                    for t in range(T)), default=0)
        if peak > income:
            diags.append(Diagnostic("CONTRIB_GT_INCOME", "error", "Profile.income",
                                    "월 약정(최대 %d) > 소득(%d)" % (int(peak), income),
                                    fix="적립/지출을 소득 이내로 또는 소득 상향"))

    constraints = []
    for c in (plan.constraints or []):
        if isinstance(c, N.MaxVol):
            constraints.append(("max_vol", c.pct))
        elif isinstance(c, N.NoStock):
            constraints.append(("no_stock", None))
        elif isinstance(c, N.LiquidOnly):
            constraints.append(("liquid_only", None))

    engine_input = {
        "wealth_start": plan.wealth.start if isinstance(plan.wealth, N.Wealth) else 0,
        "contrib": contrib, "outflows": outflows, "goals": goals_ir,
        "risk": plan.risk or "mid", "youth": youth, "constraints": constraints, "T": T,
    }
    return engine_input, diags


# ───────────────────────── 오케스트레이션 ─────────────────────────
def compile_plan(src):
    tree, d = parse(src)
    if tree is None:
        return CompileResult(False, diagnostics=d)
    d = check_allowlist(tree)
    if d:
        return CompileResult(False, diagnostics=d)
    plan, d = interp(tree)
    d += semantic(plan)
    if d or plan is None:
        return CompileResult(False, plan=plan, diagnostics=d)
    engine_input, dl = lower(plan)
    if dl:
        return CompileResult(False, plan=plan, engine_input=engine_input, diagnostics=dl)
    return CompileResult(True, plan=plan, engine_input=engine_input, diagnostics=[])
