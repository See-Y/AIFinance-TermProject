# -*- coding: utf-8 -*-
"""DSL v3 프롬프트 생성: 문법(=노드 시그니처, 코드에서 자동생성) + few-shot + 진단 되먹임.

문법이 작아(노드 ~12개) 전부 프롬프트에 싣는다(RAG 불필요). 시그니처는 nodes.py에서
introspection으로 생성 → 코드와 프롬프트가 절대 어긋나지 않는다.
"""
from v3 import nodes as N


def grammar_block():
    lines = ["너는 한국어 재무 상황을 아래 DSL의 Plan(...) 하나로 '번역'만 한다(판단·설명 금지).",
             "사용 가능한 노드(이 시그니처만 사용):"]
    for name in N.NODES:
        lines.append("  " + N.signature(name))
    lines.append("규칙: 금액=원 단위 정수(만(N)=N*10000, 억(N)=N*1e8). 시점='+Nm'(N개월 후)/'-Nm'(과거)/'YYYY-MM-DD'.")
    lines.append("      우선순위=1이 최고, 목표마다 서로 다른 정수. 위험=low/mid/high. 상품=future/leap/housing.")
    lines.append("금지: 임포트·임의 함수·실행문·반복문. 정의된 노드와 숫자·문자 리터럴만. 출력은 Plan(...) 코드만.")
    return "\n".join(lines)


FEWSHOT = '''예시 입력: 지금 500만원 있고 매달 80만원 저축, 1년 안에 여행 400만원, 3년 뒤 전세 3천만원(전세 우선·안전하게).
예시 출력:
Plan(
  wealth=Wealth(start=5_000_000),
  flows=[Contribution(800_000, start="+0m")],
  goals=[Goal("travel", target=4_000_000, horizon=12, priority=2),
         Goal("jeonse", target=30_000_000, horizon=36, priority=1)],
  risk="low",
)'''


def build_prompt(text, diagnostics=None):
    p = grammar_block() + "\n\n" + FEWSHOT + "\n\n입력: " + text.strip() + "\n"
    if diagnostics:
        p += "\n[오류 피드백] 직전 출력이 아래를 위반했습니다. 정정해 다시 출력하세요:\n"
        p += feedback_block(diagnostics) + "\n"
    p += "출력(Plan 코드만):"
    return p


def feedback_block(diagnostics):
    return "\n".join(d.format() for d in diagnostics)
