# 문서 인덱스 (design/)

문서를 통폐합했다. **아래 5개만 읽으면 전체 파악**. 나머지는 부록(원문 로그) 또는 포인터(통합됨).

## 핵심 문서 (current)
| 문서 | 내용 |
|---|---|
| **paper_draft.md** | 논문 초안(Abstract·Intro·관련연구·방법·실험근거·한계). 제출 보고서의 뼈대. |
| **DESIGN.md** | 시스템 설계 단일 출처: 아키텍처·DSL v2·validator·자가수정·엔진·청년정책·SLM·파이프라인. |
| **RESEARCH.md** | 관련연구·신규성(검증)·이론 앵커·SLM 선택·데이터셋 방법론·Threats. |
| **EXPERIMENTS.md** | 연구질문·3-arm 설계·지표·엔진실험 결과·진행 현황·로지스틱스. |
| **INDEX.md** | (이 파일) 지도. |

## 부록 — 원문/상세 (raw, 보존)
| 문서 | 내용 |
|---|---|
| **deep_research_results.md** | 외부 deep-research Q1~Q6 + 핵심앵커 검증 + Sarkar 원문검증 전체 로그. |
| **youth_policy_2026.md** | 청년미래적금/청년도약계좌 2026 제약·수치·출처 상세. |

## 통합됨 (포인터만 — 내용은 위로 이동)
- dsl_spec.md(v1)·dsl_spec_v2.md·engine_spec.md → **DESIGN.md**
- related_works.md·slm_choice.md·dataset_design.md·dataset_plan_v2.md·deep_research_prompt.md → **RESEARCH.md**
- experiment_design.md·experiment_readiness.md·MASTER_PLAN.md → **EXPERIMENTS.md**

## 코드 맵 (code/v2/)
- 파이프라인: `parser` → `validator` → `self_correct` → `pipeline`(=process/process_and_diagnose)
- 엔진(환경): `assets`·`dp`·`engine`·`youth`·`config`
- SLM·번역: `slm`(make_translator/load_ollama/load_hf)
- 데이터: `datagen`·`gen_verify`·`ingest`·`build_dataset`
- 평가: `metrics`; 실험 러너: `experiments/run_3arm.py`·`run_translation.py`·`run_engine.py`
- 실행 데모: `code/run_slm_demo.py gemma4:12b`
- 테스트: `tests/test_v2_*.py` (108 passed)
