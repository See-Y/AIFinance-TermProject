# -*- coding: utf-8 -*-
"""전체 플로우 파이프라인: 입력 -> 번역 -> 파싱 -> validator -> 자가수정.

translate(text, patches) -> dsl  를 주입(지금은 mock, 추후 SLM).
  - patches=None: 최초 번역
  - patches=[...]: 검증 실패 후 오류 되먹임 재번역
엔진 연결(도달확률 진단)은 의도적으로 제외 — 별도 라운드.
"""
from v2.self_correct import self_correct


def process(text, translate, max_iters=3):
    """자연어 한 건 -> 검증·자가수정된 DSL 결과."""
    initial = translate(text, None)

    def regenerate(prev_dsl, patches):
        return translate(text, patches)

    res = self_correct(initial, regenerate, max_iters=max_iters)
    res["input"] = text
    return res


def run_dataset(records, translate, max_iters=3):
    """레코드 리스트({"input": ...}) 배치 처리."""
    return [process(r["input"], translate, max_iters=max_iters) for r in records]


def process_and_diagnose(text, translate, youth=None, max_iters=3):
    """전체: 입력 -> 번역 -> 검증·자가수정 -> (valid면) 엔진 진단까지."""
    from v2.engine import diagnose
    r = process(text, translate, max_iters=max_iters)
    if r["status"] == "valid":
        r["diagnosis"] = diagnose(r["parsed"], youth=youth)
    else:
        r["diagnosis"] = None
    return r
