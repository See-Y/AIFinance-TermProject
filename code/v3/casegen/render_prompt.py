# -*- coding: utf-8 -*-
"""스키마 → NL 생성 프롬프트(외부 생성자 LLM용). 사실 전부 포함 강제 + 스타일 지시."""
def _won(x):
    return f"{int(x):,}원"

def render_prompt(schema, style):
    s = schema; L = []
    p = s.get("profile", {})
    L.append(f"- 나이 {p.get('age','?')}세, 월소득 {'/'.join(_won(x) for x in p.get('monthly_income',[]))}")
    a = s.get("assets_liquid", {})
    L.append(f"- 현재 유동자산: 현금 {_won(a.get('cash',0))}, 주식 {_won(a.get('stock',0))}, 채권 {_won(a.get('bond',0))}")
    for ac in s.get("accounts_locked", []):
        segs = "; ".join(f"{_won(c['amount'])}/월 ({c.get('start',0)}~{c.get('end','만기')}개월)" for c in ac.get("contributions", []))
        L.append(f"- 정책계좌 {ac['product']}({ac.get('tier','')}), 기존잔액 {_won(ac.get('balance_start',0))}, 납입 {segs}")
    for e in s.get("cashflows", {}).get("fixed_expenses", []):
        amt = e["amount"]; amt = f"{_won(amt[0])}~{_won(amt[1])}" if isinstance(amt, list) else _won(amt)
        L.append(f"- 고정지출 {e['label']}: 월 {amt}")
    for o in s.get("cashflows", {}).get("oneoff", []):
        kind = "지출" if o["amount"] > 0 else "수입"
        L.append(f"- 일회성 {o['label']}: {_won(abs(o['amount']))} {kind} ({o['at_month']}개월 후)")
    for g in s.get("goals", []):
        L.append(f"- 목표(우선순위 {g['priority']}): {g['label']} {_won(g['target'])}, {g['horizon_months']}개월 내")
    if s.get("preferred_assets"):
        L.append(f"- 선호 자산: {', '.join(s['preferred_assets'])}")
    facts = "\n".join(L)
    return (f"아래 사실을 모두 담아, 한국 사회초년생이 온라인 상담글에 쓴 것처럼 자연스러운 한국어로 바꿔라.\n"
            f"문체: {style}. 숫자는 만/억/구어로 흩어도 되지만 사실(금액·기한·우선순위)은 절대 누락/변경 금지.\n"
            f"한 단락. 사실 라벨이나 불릿은 쓰지 말 것.\n\n[사실]\n{facts}\n")
