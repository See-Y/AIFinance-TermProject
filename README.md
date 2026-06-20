# 사회초년생 다목표 재무계획 — 자연어 autoformulation × GBWM

> IE412 (AI Finance) Term Project. **현행 연구 정의는 `docs/PROJECT.md` 가 단일 출처다.**
> (연구 방향을 여러 번 조정했고, 옛 설계·실험 프레이밍은 `legacy/`로 보관했다.)

## 한 줄 정의
사회초년생(young/retail)의 **다목표 goal-based wealth management(GBWM)** 문제를, 지저분한 자연어에서
**자동 형식화(autoformulation)** 해 **결정론적 GBWM 솔버**로 푼다. 텀프로젝트의 초점은 *새 방법 발명이
아니라*, 기존 autoformulation을 retail 다목표 GBWM에 결합하고 **입력 복잡도에 따른 번역 정확도·실패모드를
탐색**하는 것.

## 문서 (여기부터)
- **`docs/PROJECT.md`** — 현행 목표·RQ·파이프라인·측정·미결정·다음단계 (★ 시작점)
- `docs/prior_art.md` — 선행연구·신규성(통합·응용)
- `docs/DESIGN.md` — 결정론 GBWM 솔버 설계
- `docs/RESEARCH.md` — 관련연구·이론 앵커 · `docs/paper_draft.md` — 논문 초안(프레이밍 갱신 예정)
- `docs/appendix/` — 청년정책·연구로그·과제명세

## 코드 (형식 확정 후 정리 예정)
- **솔버**: `code/v2/{engine,dp,assets,youth,config,metrics}` + `code/v2/calibrate.py`(실데이터 μ/Σ)
- **번역/autoformulation 후보**: `code/v3/{compiler,nodes,diagnostics,prompt,engine_v3}`, `code/v2/slm.py`
- 구 over-optimism 3-arm 프레이밍 코드/실험은 GBWM 형식·autoformulation 기법 확정 후 `legacy/`로 정리.

## 빠른 점검
```bash
pytest            # 현 코드 테스트
```

## 현황
방향 확정: **autoformulation × retail 다목표 GBWM 탐색 연구**. 다음 단계 = 딥리서치로 GBWM 정식화(DP vs LP)와
autoformulation 기법을 확정 → 코드 정리 → 복잡도별 케이스 생성 → 탐색 실험. 상세 `docs/PROJECT.md`.
