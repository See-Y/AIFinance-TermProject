# 사회초년생 다목표 재무계획 — 자연어 autoformulation × GBWM

> IE412 (AI Finance) Term Project. **현행 연구 정의는 `docs/PROJECT.md` 가 단일 출처다.**
> (연구 방향을 여러 번 조정했고, 옛 설계·실험 프레이밍은 `legacy/`로 보관했다.)

## 한 줄 정의
사회초년생(young/retail)의 **다목표 goal-based wealth management(GBWM)** 문제를, 지저분한 자연어에서
**자동 형식화(autoformulation)** 해 **결정론적 GBWM 솔버**로 푼다. 텀프로젝트의 초점은 *새 방법 발명이
아니라*, 기존 autoformulation을 retail 다목표 GBWM에 결합하고 **입력 복잡도에 따른 번역 정확도·실패모드를
탐색**하는 것.

## 문서 (여기부터)
- **`docs/PROJECT.md`** — 상위 정의(무엇/왜): 목표·RQ·신규성 (★ 시작점)
- **`docs/EXPERIMENT_PLAN.md`** — 실험 계획(어떻게): DP·테스트셋·측정·검증 (★ LOCKED 단일 출처)
- `docs/prior_art.md` — 선행연구·신규성(통합·응용)
- `docs/gbwm_autoformulation.md` — GBWM 형식·autoformulation 패러다임 근거
- `docs/appendix/` — 청년정책(youth_policy_2026)·과제명세
- 옛 반복 문서(DESIGN/RESEARCH/PLAN/experiment_design/testset_spec)는 `legacy/docs_iterations/`.

## 코드
- **환경/공유(유지)**: `code/v2/{config,youth,calibrate,assets,slm}` (`assets`·`dp`는 v3로 교체 예정)
- **autoformulation(스키마-IR)**: `code/v3/{nodes,compiler,diagnostics,prompt}` (`engine_v3`→`gbwm_multi` 교체 예정)
- **지을 것**: `code/v3/{frontier,gbwm_dp,gbwm_multi,validate_dp}` (EXPERIMENT_PLAN §9)
- **legacy/**: 옛 텍스트-DSL·3-arm 실험·**가짜 데이터셋 `data/v2/*`**·해당 테스트.

## 빠른 점검
```bash
PYTHONPATH=code pytest tests/   # 유지 테스트(그린)
```

## 현황 (2026-06-21)
형식·결정 확정 + 문서/코드 정리 완료. **