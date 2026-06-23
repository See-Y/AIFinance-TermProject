# 사회초년생 다목표 GBWM — 자연어 autoformulation × DP 솔버

지저분한 한국어 재무 상담글을 작은 LLM이 **구조화(JSON 스키마)** 하고, 결정론적 **GBWM DP 솔버**가
목표별 달성도를 계산한다. 실험 = **순수 LLM(A) vs LLM+DP(B)** 의 정답 일치율을 입력 복잡도별로 비교.

> 설계·방법·실행법 전체는 **`docs/EXPERIMENT_PLAN.md` (단일 출처)**.

## 코드 구조 (`code/`)
| 패키지 | 역할 |
|---|---|
| `core/` | 공유: `config`(시장가정·calibrate 로더)·`youth`(청년상품)·`calibrate`(실데이터 μ/Σ)·`slm`(LLM 어댑터) |
| `solver/` | GBWM DP: `dp`·`multigoal`·`frontier`·`validate` |
| `dataset/` | 케이스 생성: `sample`·`gold`·`build`·`make`(생성)·`batches`(LLM 배치)·`ingest`(병합) |
| `experiment/` | A vs B: `prompt_a/b`·`run_a`·`run_b`·`schema_validate`·`grade`·`run`·`analyze` |

## 병렬·재개 워크플로
데이터셋 생성(수 시간)과 LLM 실험을 **동시에** 굴린다. 모든 단계가 증분·재개 가능(중단해도 보존, 재실행=이어서).

```bash
# (선택, 1회) 실데이터 시장값. 없으면 placeholder로 진행.
PYTHONPATH=code python3 -m core.calibrate

# [터미널 A] 데이터셋 계속 생성 — 중단 후 재실행하면 이어서(재개)
PYTHONPATH=code python3 -m dataset.make --per-bucket 3        # data/cases.jsonl 증분

# [반복] 데이터가 자라는 동안 아래를 계속 돌린다
PYTHONPATH=code python3 -m dataset.batches                    # NL 아직 안 받은 케이스만 배치 emit
#   → data/render/batch_*.txt 를 LLM(Gemma4-12B 등)에 넣어
#     {"id","nl"} JSONL 응답을 data/nl_in/<모델>.jsonl 로 저장
PYTHONPATH=code python3 -m dataset.ingest                     # NL 병합 → data/dataset.jsonl (증가)
PYTHONPATH=code python3 -m experiment.run --model gemma4:12b  # 새 케이스만 이어서 실행(재개) → data/results.jsonl
PYTHONPATH=code python3 -m experiment.analyze                 # 현재까지 결과 분석(언제든)
```
`experiment.run --mock` 로 모델 없이 파이프라인만 점검 가능. 자세한 옵션·설명은 `docs/EXPERIMENT_PLAN.md` §6.

## 테스트
```bash
PYTHONPATH=code pytest tests/        # 전부 그린
```


## 제출 산출물
- **보고서(PDF)**: `code/report/report.pdf` (LaTeX 소스 `report.tex`; `xelatex report.tex`로 재컴파일)
- **인터랙티브 웹페이지**: `code/report/index.html` (전 과정·실행법·라이브 차트)
- **결과 갱신**: `PYTHONPATH=code python -m experiment.report` → 그림·표·숫자 재생성 후 위 둘 갱신
- 설계 단일 출처 `docs/EXPERIMENT_PLAN.md`, 선행연구 `docs/prior_art.md`

## 기타 문서
`docs/prior_art.md`(선행연구·신규성) · `docs/gbwm_autoformulation.md`(형식 근거) · `docs/appendix/`(청년정책·과제명세) · 옛 반복 문서는 `legacy/`.