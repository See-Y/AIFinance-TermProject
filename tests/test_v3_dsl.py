# -*- coding: utf-8 -*-
"""DSL v3 (임베디드 파이썬 DSL) 컴파일러·진단·안전성 테스트."""
from v3.compiler import compile_plan
from v3 import engine_v3, prompt, nodes as N

SIMPLE = '''Plan(wealth=Wealth(start=5_000_000),
  flows=[Contribution(800_000)],
  goals=[Goal("t", target=4_000_000, horizon=12, priority=1)])'''


def codes(r):
    return {d.code for d in r.diagnostics}


# ── 정상 컴파일 ──
def test_simple_compiles():
    r = compile_plan(SIMPLE)
    assert r.ok, r.feedback()
    assert r.engine_input["wealth_start"] == 5_000_000
    assert len(r.engine_input["goals"]) == 1


def test_lowering_cashflow():
    r = compile_plan('''Plan(wealth=Wealth(start=1_000_000),
      flows=[Contribution(700_000), Expense("e", 3_000_000, due="+6m"),
             Inflow("bonus", 2_000_000, at="+2m")],
      goals=[Goal("g", target=5_000_000, horizon=12, priority=1)])''')
    assert r.ok, r.feedback()
    assert all(c == 700_000 for c in r.engine_input["contrib"][:12])
    assert r.engine_input["outflows"][6] == 3_000_000      # 지출(+)
    assert r.engine_input["outflows"][2] == -2_000_000     # 유입(-)


def test_unit_helper():
    r = compile_plan('Plan(wealth=Wealth(start=만(500)), goals=[Goal("g", target=억(1), horizon=12, priority=1)])')
    assert r.ok, r.feedback()
    assert r.engine_input["wealth_start"] == 5_000_000
    assert r.engine_input["goals"][0]["target"] == 100_000_000


# ── 진단(자기수정 피드백) ──
def test_unknown_call_did_you_mean():
    r = compile_plan('Plan(wealth=Wealth(start=100), goals=[Acount("housing", 1)])')
    assert not r.ok
    d = [d for d in r.diagnostics if d.code == "UNKNOWN_CALL"][0]
    assert "Account" in d.suggestions


def test_unknown_keyword_did_you_mean():
    r = compile_plan('Plan(wealth=Wealth(start=100), goals=[Goal("g", target=100, horizen=12, priority=1)])')
    assert "UNKNOWN_KEYWORD" in codes(r) or "MISSING_SLOT" in codes(r)
    d = [d for d in r.diagnostics if d.code == "UNKNOWN_KEYWORD"]
    assert d and "horizon" in d[0].suggestions


def test_dup_priority():
    r = compile_plan('''Plan(wealth=Wealth(start=100),
      goals=[Goal("a", target=100, horizon=6, priority=1),
             Goal("b", target=100, horizon=6, priority=1)])''')
    assert "DUP_PRIORITY" in codes(r)


def test_missing_slot():
    r = compile_plan('Plan(wealth=Wealth(start=100), goals=[Goal("g", target=100)])')
    assert "MISSING_SLOT" in codes(r)


def test_range_horizon():
    r = compile_plan('Plan(wealth=Wealth(start=100), goals=[Goal("g", target=100, horizon=999, priority=1)])')
    assert "RANGE" in codes(r)


def test_cap_exceeded():
    r = compile_plan('''Plan(wealth=Wealth(start=100),
      accounts=[Account("housing", monthly=9_000_000)],
      goals=[Goal("g", target=100, horizon=6, priority=1)])''')
    assert "CAP_EXCEEDED" in codes(r)


# ── 안전성: LLM 코드를 절대 실행하지 않는다 ──
def test_reject_import():
    r = compile_plan('import os\nPlan(wealth=Wealth(start=1), goals=[])')
    assert "DISALLOWED_NODE" in codes(r)


def test_reject_attribute_call():
    r = compile_plan('Plan(wealth=Wealth(start=1), goals=[], risk=os.system("x"))')
    assert "DISALLOWED_NODE" in codes(r)


def test_unknown_func_not_executed(tmp_path):
    # open()이 호출되면 파일이 생기지만, 우리는 실행하지 않으므로 생기면 안 됨
    marker = tmp_path / "pwned.txt"
    src = 'Plan(wealth=Wealth(start=open(%r, "w")), goals=[])' % str(marker)
    r = compile_plan(src)
    assert not r.ok
    assert not marker.exists()           # 실행 안 됨(파일 미생성)
    assert "UNKNOWN_CALL" in codes(r)


# ── 엔진 연결 ──
def test_end_to_end_diagnose():
    r = compile_plan(SIMPLE)
    out = engine_v3.diagnose(r.engine_input)
    assert out["status"] == "ok"
    assert out["goals"][0]["verdict"] in ("달성가능", "조건부가능", "비현실적")


def test_youth_account_wakes_in_ir():
    r = compile_plan('''Plan(wealth=Wealth(start=1_000_000),
      accounts=[Account("housing", monthly=500_000, start="+0m")],
      goals=[Goal("g", target=10_000_000, horizon=24, priority=1)])''')
    assert r.ok, r.feedback()
    assert r.engine_input["youth"]["product"] == "housing"


# ── 프롬프트 자동생성 ──
def test_prompt_lists_all_nodes():
    g = prompt.grammar_block()
    for name in N.NODES:
        assert name in g
