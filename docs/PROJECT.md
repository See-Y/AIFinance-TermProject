# PROJECT — 현행 연구 정의 (단일 출처 · FINAL)

> 연구 목표를 여러 번 조정했다. 이 문서가 **유일한 현행 정의**다. 다른 문서와 충돌하면 이 문서가 이긴다.
> 옛 설계 반복 문서는 `legacy/docs_iterations/`로 보냈다.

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

## 측정
우리가 *구성한* 정답 대비 **셋업 정확도** + **실패모드 카탈로그** + **자가수정 회복률** + 복잡도 곡선.
(정답은 케이스를 우리가 구성하므로 알고 있음 → 비순환.)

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

## 코드 현황 (형식 확정 후 정리)
- **KEEP(솔버)**: `code/v2/{engine,dp,assets,youth,config,metrics}` + `code/v2/calibrate`(실데이터 μ/Σ)
- **KEEP(번역/autoformulation 후보)**: `code/v3/{compiler,nodes,diagnostics,prompt,engine_v3}`, `code/v2/slm`
- **결정대기 → legacy 후보**: `code/v2` 구 DSL(`parser,validator,self_correct,pipeline,arms`), 구 실험 러너(`run_3arm,run_multiseed,run_translation,build_adversarial,relabel_gold`), 구 over-optimism 산출물.
  → 이건 *테스트 의존성*이 얽혀 있어 **GBWM 형식·autoformulation 방법 확정 후** 한 번에 정리한다(지금 옮기면 green 테스트가 깨짐).

## 다음 단계
1. 딥리서치(GBWM 정식화 + autoformulation 방법) → 2. **형식·기법 확정** → 3. 코드 정리(확정분만 남기고 legacy) → 4. 복잡도별 케이스 생성 → 5. 탐색 실험(셋업 정확도 × 복잡도).
