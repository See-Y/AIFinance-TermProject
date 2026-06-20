# 사회초년생 단기 재무목표 현실성 진단 시스템

> IE412 (AI Finance) Term Project · 한국어 입력 · 원화(KRW)

자연어로 말한 재무 목표("내년 여름까지 2천만 원 모으고 싶어")를 **로컬 SLM이 형식 DSL로 번역**하고,
**결정론적 validator·자가수정 루프**로 교정한 뒤, **목표기반 자산관리(GBWM) 도달확률 엔진**으로
목표별 실현가능성을 *달성가능 / 조건부 / 비현실적* 으로 진단한다.

**핵심 원칙:** LLM은 번역·설명만 담당하고, 모든 수치 판단은 결정론 엔진이 한다 →
LLM의 **과낙관(unsafe-optimism)을 구조적으로 차단**한다.

---

## 30초 요약

```
한국어 입력
  → [LLM 번역(문법제약)] → DSL 후보
  → [validator + 자가수정 루프(최대 3회)]
  → [결정론 엔진: CMA μ + Ledoit–Wolf Σ → 우선순위 순차 Backward DP]
  → 목표별 도달확률 P(W_T ≥ G) → 판정 + 조정안
  → [LLM 설명(숫자 생성 금지)]
```

**핵심 결과 (3-arm 비교, n=300, gemma4:12b):** DSL+자가수정 층이 과낙관을 0으로 낮춘다.

| Arm | 정확도 | 과낙관율(unsafe-optimism) |
|---|---|---|
| A. 순수 LLM | 0.77 | 0.19 |
| B. LLM→엔진 직결 | 0.81 | 0.07 |
| C. 제안(DSL+자가수정) | **1.00** | **0.00** |

(McNemar C vs A/B 모두 p≈4e-13. 적대적 평가셋·다중시드 결과는 `docs/EXPERIMENTS.md` 참고.)

---

## 빠른 시작

```bash
# 1) 로컬 모델 (RTX 4070 12GB 권장)
ollama pull gemma4:12b

# 2) E2E 데모: 입력 → 번역 → 검증·자가수정 → 진단
python code/run_slm_demo.py gemma4:12b

# 3) 테스트 (118개 통과)
pytest

# 4) 실험
python experiments/run_engine.py                  # 엔진 실험 E3~E5 (CPU, 모델 불필요)
python experiments/run_3arm.py gemma4:12b         # 3-arm A/B/C
python experiments/run_multiseed.py gemma4:12b adv 5   # 적대적셋 5시드
```

---

## 폴더 지도

| 경로 | 내용 |
|---|---|
| `code/v2/` | **캐논 시스템** (실제 구현). 아래 "코드 맵" 참고. |
| `code/run_slm_demo.py` | 입력→진단 E2E 데모 실행 스크립트 |
| `experiments/` | 실험 러너(`run_3arm`·`