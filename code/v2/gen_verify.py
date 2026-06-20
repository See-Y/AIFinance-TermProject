# -*- coding: utf-8 -*-
"""한국어 금액 정규화 + round-trip 검증 (데이터셋 생성 품질관리).

korean_number_to_int: 아라비아/사ino-한글 수사(억/만/천/백/십) -> 정수.
extract_amounts: 텍스트에서 금액(만/억/천만/콤마-원) 추출.
verify_paraphrase: gold 시나리오의 모든 금액이 발화에 보존됐는지(round-trip 일치).
"""
import re

_SINO = {"영": 0, "공": 0, "일": 1, "이": 2, "삼": 3, "사": 4,
         "오": 5, "육": 6, "칠": 7, "팔": 8, "구": 9}
_SMALL = {"십": 10, "백": 100, "천": 1000}
_BIG = {"만": 10_000, "억": 100_000_000}
_NUMCHARS = set("0123456789,") | set(_SINO) | set(_SMALL) | set(_BIG)


def korean_number_to_int(s):
    s = s.replace(",", "").strip().rstrip("원")
    if s.isdigit():
        return int(s)
    total = 0      # 억/만 누적
    section = 0    # 현재 만/억 블록 내 누적(천·백·십)
    num = 0        # 현재 숫자
    for ch in s:
        if ch.isdigit():
            num = num * 10 + int(ch)
        elif ch in _SINO:
            num = _SINO[ch]
        elif ch in _SMALL:
            if num == 0:
                num = 1
            section += num * _SMALL[ch]
            num = 0
        elif ch in _BIG:
            val = section + num
            if val == 0:
                val = 1
            total += val * _BIG[ch]
            section = 0
            num = 0
    return total + section + num


def extract_amounts(text):
    """금액(만/억/천만 단위 또는 콤마-원)만 추출. 기간/우선순위 숫자는 제외."""
    out = set()
    for m in re.finditer(r"[0-9,영공일이삼사오육칠팔구십백천만억]+원?", text):
        tok = m.group(0)
        if ("만" in tok) or ("억" in tok) or tok.endswith("원"):
            try:
                v = korean_number_to_int(tok)
                if v > 0:
                    out.add(v)
            except Exception:
                pass
    return out


def _gold_amounts(scenario):
    g = {goal["target"] for goal in scenario.get("goals", []) if goal.get("target")}
    w = scenario.get("wealth", {})
    if w.get("start"):
        g.add(w["start"])
    if w.get("contrib"):
        g.add(w["contrib"])
    for e in scenario.get("expenses", []):
        if e.get("amount"):
            g.add(e["amount"])
    return g


def verify_paraphrase(text, scenario):
    """발화에 gold 금액이 모두 보존됐는가(round-trip). 누락 시 ok=False."""
    found = extract_amounts(text)
    gold = _gold_amounts(scenario)
    missing = sorted(a for a in gold if a not in found)
    return {"ok": len(missing) == 0, "missing": missing, "found": sorted(found)}
