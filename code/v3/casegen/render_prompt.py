# -*- coding: utf-8 -*-
"""스키마 → NL 생성 프롬프트. facts()(사실 블록) 분리 + 단일 케이스/배치 프롬프트."""
def _won(x):
    return f"{int(x):,}원"


def facts(schema):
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
    for inc in s.get("cashflows", {}).get("fixed_incomes", []):
        L.append(f"- 추가수입 {inc['label']}: 월 {_won(inc['amount'])}")
    for o in s.get("cashflows", {}).get("oneoff", []):
        kind = "지출" if o["amount"] > 0 else "수입"
        L.append(f"- 일회성 {o['label']}: {_won(abs(o['amount']))} {kind} ({o['at_month']}개월 후)")
    for g in s.get("goals", []):
        L.append(f"- 목표(우선순위 {g['priority']}): {g['label']} {_won(g['target'])}, {g['horizon_months']}개월 내")
    if s.get("preferred_assets"):
        L.append(f"- 선호 자산: {', '.join(s['preferred_assets'])}")
    return "\n".join(L)


def render_prompt(schema, style):
    return (f"아래 사실을 모두 담아, 한국 사회초년생이 온라인 상담글에 쓴 것처럼 자연스러운 한국어로 바꿔라.\n"
            f"문체: {style}. 숫자는 만/억/구어로 흩어도 되지만 사실(금액·기한·우선순위)은 절대 누락/변경 금지.\n"
            f"한 단락. 사실 라벨/불릿 금지.\n\n[사실]\n{facts(schema)}\n")


BATCH_HEADER = (
"# 한국어 상담글 생성 배치 ({idx}/{total})\n"
"아래 각 케이스의 [사실]을 모두 담아, 한국 사회초년생이 온라인에 올린 상담글처럼 자연스러운 한국어로 바꿔라.\n"
"규칙:\n"
"1) 케이스마다 지정된 [문체]를 반영.\n"
"2) 사실(금액·기한·우선순위·계좌·납입)은 절대 누락/변경 금지. 숫자는 만/억/구어로 흩어도 됨.\n"
"3) 각 케이스는 한 단락. 사실 라벨/불릿 쓰지 말 것.\n"
"4) 출력은 반드시 아래 JSONL만(한 줄에 한 케이스), 그 외 텍스트·설명·코드펜스 금지:\n"
'   {{"id":"<케이스id>","nl":"<생성한 한국어 한 단락>"}}\n\n')


def batch_prompt(records, idx=1, total=1):
    parts = [BATCH_HEADER.format(idx=idx, total=total)]
    for r in records:
        style = (r.get("style_tags") or ["구어체"])[0]
        parts.append(f"=== 케이스 {r['id']} | 문체: {style} ===\n{facts(r['gold_schema'])}\n")
    return "\n".join(parts)
