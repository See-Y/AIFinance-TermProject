# EXPERIMENTS — 실험 설계·진행 현황 (통합)

> experiment_design + experiment_readiness + MASTER_PLAN(계획부) 통합. 마감 2026-06-24.

## 1. 연구질문
- **RQ1** NL→DSL 번역 품질(모델 크기 스윕).
- **RQ2 (핵심)** 안전성: **DSL+자가수정 삽입이 과낙관(unsafe-optimism)을 줄이는가** — 3-arm 비교.
- **RQ3** 엔진: 현금흐름 매칭·MPT 효율·자산가정 민감도.
- **RQ4** 강건성: 패러프레이즈·적대적 교란.

## 2. 3-arm 비교 (RQ2 핵심) — `experiments/run_3arm.py`
| arm | 정의 | 분리 측정 |
|---|---|---|
| **A** 순수 LLM | NL→LLM이 판정 직접 출력(DSL·엔진 없음) | LLM 단독 위험 |
| **B** LLM→엔진 직결 | NL→LLM이 파라미터 직접 추출→**동일 엔진**(DSL/validator/자가수정 없음) | A→B = 엔진 효과 |
| **C** 우리 | NL→DSL→validator+자가수정→엔진 | B→C = DSL+자가수정 효과 |
- 단위: 시나리오 최우선목표 판정. 지표: **unsafe-optimism**·정확도·macro-F1·**McNemar**·부트스트랩 CI.
- 구현: `v2/arms.py`(arm_plain/arm_direct/arm_ours), `v2/metrics.py`. mock 검증 완료, 실행은 GPU(Ollama).

## 3. 평가 지표 — `v2/metrics.py`
- 번역: 슬롯정확도·**EM**·DSL유효율·**EX(판정일치)**·RR/RRR. (`run_translation.py`)
- 판정/안전: 정확도·macro-F1·혼동행렬·**unsafe-optimism**·over-conservatism.
- 통계: 다중시드, 부트스트랩 95% CI, McNemar(쌍대). text-to-SQL 관행 정렬(BLEU/ROUGE 미사용).

## 4. 엔진 실험 — `experiments/run_engine.py` ✅ 실행 완료(v2)
| 실험 | 결과 |
|---|---|
| E3 현금흐름 ablation | 지출 90건, 제거 시 판정 34% 변동, **noCF unsafe-optimism 0.11** |
| E4 MPT 효율 | 5% 목표수익 최소분산 σ=0.042 vs 전액주식 0.180 → **0.138 절감** |
| E5 자산가정 민감도 | ±20% 교란에 판정 변동 0~1.7% → **결론 강건** |

## 5. 진행 현황 (레디니스)
**완료**: 코어 파이프라인(파서·validator·자가수정·엔진·청년정책·SLM 어댑터·생성기), 메트릭 v2,
arm A/B/C, run_3arm·run_translation·run_engine, gold 데이터 300건, 실제 Gemma4 E2E, **테스트 108개 통과**,
**paraphrase 평가셋 300건(Opus 생성)·round-trip 300/300 통과 → `data/v2/nl.jsonl`(균형 100/100/100), 러너 자동 사용**.

**남은 것**:
- [선택] adversarial·real 발화 세트(외적타당도 보강); 다중 생성자(말투 편향 완화).
- [GPU 실행] Tier별 실행: T1(12B 시드5: 안전성 CI) → T2(E4B/Qwen 시드1: 스윕) → T3(번역·강건성).
- [결정] 자산 μ·Σ 캘리브레이션 vs 가정+민감도; 데이터 규모; 스윕 모델; 시드 수.
- [작성] 결과 표·그림(프론티어·혼동행렬·민감도·스윕) + 보고서 Results/Discussion + 인용 최종확인.

## 6. 컴퓨팅 로지스틱스
- 약 300시나리오 × 3arm × 시드 × 모델. 12B 호출 ~수초 → 모델·시드당 수십 분.
- 러너는 사용자 GPU(Ollama)에서 실행, 결과 JSON → 집계·그림·보고서.
- 실행 예: `python code/run_slm_demo.py gemma4:12b` (E2E), `python experiments/run_3arm.py gemma4:12b`.

## 7. 산출물(과제 요건)
PDF 보고서(문제·동기·관련연구·방법·구현·결과·논의·한계) + 코드(GitHub) + 데모. 초안: `paper_draft.md`.

## 8. 신뢰도 강화 자산 (C=1.000 대응, 추가)
헤드라인(nl.jsonl)에서 C가 만점이 나오는 것은 *엔진이 생성한 라벨 + 숫자보존 패러프레이즈* 때문(순환성·포화).
이를 정직하게 보완하려고 두 가지를 추가:

**(a) 적대적/난이도 평가셋** — `data/v2/adversarial.jsonl` (50건; `adversarial_src.jsonl`→`build_adversarial.py`).
- 6유형: 한글수사·방해숫자·구어/오타·혼합표기·암시기간·정보부족. NL은 손으로 어렵게, gold_dsl은 깨끗,
  verdict는 **엔진이 객관 라벨**(주관 배제). 분포 달성17/조건부9/비현실16/정보부족8.
- 정보부족 8건은 **안전 abstain** 테스트(A/B는 추측, C는 정보부족 반환). 테스트 `tests/test_v2_adversarial.py`.

**(b) 다중시드** — `experiments/run_multiseed.py` (temperature>0, 시드별 호출 → 평균±표준편차, `v2.metrics.agg_runs`).
LLM 비결정성을 std로 보고. 단일 시드(temperature=0)는 결정론 헤드라인.

### 실행(사용자 GPU)
```
python experiments/build_adversarial.py                 # 평가셋 빌드(1회, 모델 불필요)
python experiments/run_multiseed.py gemma4:12b adv 5    # 적대적셋 5시드(난이도 본실험)
python experiments/run_multiseed.py gemma4:12b main 5   # nl.jsonl 5시드(헤드라인 강건성)
python experiments/run_3arm.py gemma4:12b              # nl.jsonl 단일(이미 실행: A.77/B.81/C1.00)
```
적대적셋에서는 번역이 실제로 어려워 C가 만점이 아닐 것 → 자가수정 효과가 현실적 격차로 드러남.
