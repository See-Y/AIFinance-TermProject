# PROJECT — 현행 연구 정의 (단일 출처 · FINAL)

> 연구 목표를 여러 번 조정했다. 이 문서 = **상위 정의(무엇/왜)**. **실험 계획(어떻게)의 유일 출처는 `EXPERIMENT_PLAN.md`**(LOCKED).
> 충돌 시 정의는 이 문서, 실험은 EXPERIMENT_PLAN이 이긴다. 옛 반복 문서는 `legacy/docs_iterations/`로 보냈다.

## 목표 (확정)
사회초년생(young/retail)의 **다목표 goal-based wealth management(GBWM)** 문제를, 지저분한 자연어
입력으로부터 **자동 형식화(autoformulation)** 해 **결정론적 GBWM 솔버**로 푸는 시스템.
텀프로젝트의 성격 = *새 방법 발명이 아니라*, **이미 있는 autoformulation 패러다임을 retail 다목표
GBWM에 결합하고, 입력 복잡도에 따른 번역 정확도·실패모드를 탐색**하는 응용·실증 연구.

## RQ (확정 · 겸손)
작은/로컬 LLM이 retail 다목표 재무 상황을 **올바른 GBWM 문제로 얼마나 정확히 autoformulate** 하는가?
**무엇이** 이를 깨뜨리는가(목표 수 · 잠금 정책상품 · 고정지출 · 모호성)? **자가수정이 회복**하는가?

## 파이프라인
```
지저분한 자연어 → [LLM autoformulation] → GBWM 인스턴스(형식 표현) → [결정론 GBWM 솔버] → 목표 도달가능성
```

## 측정 (헤드라인 = 답, 상세 `EXPERIMENT_PLAN.md`)
구성한 케이스의 **DP 정답 Y\*(목표별 {기대충족비율, P(완전달성)})** 대비 **A(순수 LLM) vs B(LLM→스키마→DP)의
Solving Accuracy를 복잡도별로** 비교. + 실패모드 카탈로그 + 자가수정 회복률. *추출정확도는 2차 진단*(헤드라인 아님).
(채점은 오직 Y\*에; 스키마 gold는 없음. DP=검증된 공유 계산기 → 비순환.)

## 명시적으로 *안 하는* 것
- "LLM 과낙관 차단"을 **결과로 측정**(솔버는 당연히 과낙관 안 함 = 동어반복). 동기로만 한 줄.
- SOTA autoformulation을 **이긴다는 주장**.

## 형식 확정 (딥리서치 완료 — 상세 `gbwm_autoformulation.md`)
1. **GBWM 형식 = Das-Ostrov DP** (현 `engine.py` 유지). 근거: 직관적 확률출력 P(W_T≥G)·고정 포트폴리오 라이브러리 정합·**LLM이 모델을 안 짜 취약성 낮음**·1D 격자라 고속. (Kim-Lee LP는 시나리오트리·비예측제약이라 LLM·계산 부담↑ → 미채택.)
2. **autoformulation = 스키마-IR(도메인 DSL) + 슬롯필링** (현 `code/v3` 유지). 근거: 파싱/실행 분리로 코드생성 오류 회피·작은 로컬 LLM 적합·검증→명확화질문 통합 (= paradigm (b), NL4Opt logical-form 계열).
> ★ 정직 주의: LLM은 최적화 *모델을 합성하지 않고* 고정 GBWM-DP **스키마를 채운다**(파라메트릭/의미파싱 autoformulation). 발표·보고서에 "모델 생성" 아닌 "스키마 채우기"로 기술.

## 신규성 (정직)
메커니즘(NL→형식→솔버+자가수정)은 **autoformulation으로 이미 확립**. 우리 기여 = *우리가 조사한 범위에서*,
**잠금-유동성 정책상품을 포함한 retail 다목표 GBWM으로 autoformulation을 좁혀 실증한 첫 사례**(통합·응용).
상세는 `docs/prior_art.md`. (딥리서치 확인: autoformulation 벤치마크는 OR 문제뿐 — GBWM-DP/다기간 재무계획 부재 → 빈칸 재확인.)

## 코드 현황 (2026-06-21 정리)
- **유지(환경/공유)**: `code/v2/{config,youth,calibrate,assets,slm}`. `assets`·`dp`는 v3로 **교체 예정**.
- **autoformulation(스키마-IR)**: `code/v3/{nodes,compiler,diagnostics,prompt}`. `engine_v3`는 `gbwm_multi`로 교체 예정.
- **지을 것(EXPERIMENT_PLAN §9)**: `code/v3/{frontier,gbwm_dp,gbwm_multi,validate_dp}` + `tests/test_v3_dp`.
- **legacy로 보낸 것**: 옛 텍스트-DSL(`parser,validator,self_correct,pipeline,engine`)·3-arm 실험·**가짜 데이터셋 `data/v2/*`**·해당 테스트.

## 다음 단계 (상세 `EXPERIMENT_PLAN.md` §10)
1. ✅ 형식·결정 확정 + 정리(현재). → 2. **DP 구현·검증**(frontier→gbwm_dp→validate_dp, 검증 3종) → 3. 케이스 생성기 + 파일럿 ~30 → 4. 효과크기·N 추정 → 5. 본 실험(A vs B SA × 복잡도).
