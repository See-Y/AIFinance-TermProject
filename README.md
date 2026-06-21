# 사회초년생 다목표 GBWM — 자연어 autoformulation × DP 솔버

지저분한 한국어 재무 상담글을 작은 LLM이 **구조화(JSON 스키마)** 하고, 결정론적 **GBWM DP 솔버**가
목표별 달성도를 계산한다. 실험 = **순수 LLM(A) vs LLM+DP(B)** 의 정답 일치율을 입력 복잡도별로 비교.

> 설계·방법·실행법 전체는 **`docs/EXPERIMENT_PLAN.md` (단일 출처)**.

## 코드 구조 (`code/`)
| 패키지 | 역할 |
|---|---|
| `core/` | 공유: `config`(시장가정·calibrate 로더)·`youth`(청년 정책상품)·`calibrate`·`slm`(LLM 어댑터) |
| `solver/` | GBWM DP: `dp`(단일목표 부분충족)·`multigoal`(우선순위 다목표)·`frontier`·`validate`(검증) |
| `dataset/` | 케이스 생성: `sample`(스키마 표집)·`gold`(스키마→DP→정답)·`build`·`make`(실행)·`render_prompt`·`ingest` |
| `experiment/` | A vs B: `prompt_a/b`·`run_a`·`run_b`·`schema_validate`·`grade`·`run`·`analyze` |

## 빠른 실행 (3단계)
```bash
# 1) 데이터셋 + LLM 투입용 프롬프트 생성
PYTHONPATH=code python3 -m dataset.make --per-bucket 3
#    → data/cases.jsonl + data/render/batch_*.txt

# 2) batch_*.txt 를 LLM(Gemma4-12B 등)에 붙여넣어 {"id","nl"} JSONL 응답을
#    data/nl_in/<모델명>.jsonl 로 저장  (여러 LLM 가능)

# 3) NL을 합쳐 최종 데이터셋
PYTHONPATH=code python3 -m dataset.ingest        # → data/dataset.jsonl
```
실험(A vs B) — Ollama로 Gemma4-12B 구동 후:
```bash
PYTHONPATH=code python3 -m experiment.run --dataset data/dataset.jsonl --model gemma4:12b
#   → data/results.jsonl   (--mock 로 모델 없이 파이프라인만 점검 가능)
PYTHONPATH=code python3 -m experiment.analyze --results data/results.jsonl
#   → 조건/복잡도별 SA·ER, McNemar, 부트스트랩 CI
```

## 테스트
```bash
PYTHONPATH=code pytest tests/        # 전부 그린
```

## 기타 문서
`docs/prior_art.md`(선행연구·신규성) · `docs/gbwm_autoformulation.md`(형식 근거) · `docs/appendix/`(청년정책·과제명세).
옛 반복 문서는 `legacy/`.