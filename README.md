# 사회초년생 단기 재무목표 현실성 진단 시스템 (IE412 Term Project)

자연어로 말한 재무 목표를 **로컬 SLM이 형식 DSL로 번역**하고, **결정론적 validator·자가수정 루프**로
교정한 뒤, **목표기반 자산관리(GBWM) 도달확률 엔진**으로 목표별 실현가능성을 진단한다.
핵심: LLM은 번역·설명만, 모든 수치 판단은 결정론 엔진 → **LLM 과낙관(unsafe-optimism) 차단**.

## 빠른 시작
```bash
# 1) 로컬 모델(권장: Gemma 4-12B, RTX 4070 12GB 적합)
ollama pull gemma4:12b
# 2) 전체 플로우 데모 (입력→번역→검증·자가수정→진단)
python code/run_slm_demo.py gemma4:12b
# 3) 테스트 (TDD, 108 통과)
pytest
# 4) 엔진 실험(CPU, 즉시) / 3-arm·번역(모델 필요)
python experiments/run_engine.py
python experiments/run_3arm.py gemma4:12b
```

## 코드 맵 (`code/v2/`)
- **파이프라인**: `parser`→`validator`→`self_correct`→`pipeline`(process / process_and_diagnose)
- **엔진(환경, 고정)**: `assets`·`dp`·`engine`·`youth`·`config`
- **SLM**: `slm`(make_translator / load_ollama / load_hf)
- **데이터**: `datagen`·`gen_verify`·`ingest`·`build_dataset` → `data/v2/`
- **평가**: `metrics`; **실험**: `experiments/run_{engine,3arm,translation}.py`
- **테스트**: `tests/test_v2_*.py`

## 문서 — `design/INDEX.md` 부터
- `paper_draft.md`(논문 초안) · `DESIGN.md`(설계) · `RESEARCH.md`(관련연구·방법론) · `EXPERIMENTS.md`(실험)
- 부록: `deep_research_results.md`(연구 로그) · `youth_policy_2026.md`(정책 상세·출처)

## 현황
- 코어 파이프라인 + 엔진 + 청년정책 + SLM 어댑터 + 데이터 생성기 완성, **테스트 108개 통과**.
- 실제 Gemma 4-12B로 E2E 동작 확인. 엔진 실험(E3/E4/E5) 결과 확보.
- 남은 것: 외부 LLM paraphrase로 평가셋 확정 → GPU에서 3-arm/스윕 실행 → 보고서 결과 작성.

## AI 도구 사용 (과제 요건)
자연어 번역에 로컬 SLM(Gemma 4 / Qwen), 코딩 보조 AI 사용. 모든 재무 계산·판정은 결정론 코드로
구현·검증(108 tests). 데이터·외부자료·인용은 보고서에 명시.
