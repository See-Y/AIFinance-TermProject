# 실험 설계 · 실행 가이드 (단일 출처)

지저분한 한국어 재무 상담을 **작은 LLM이 형식화**하고 **결정론 GBWM DP**가 푸는 시스템을,
**순수 LLM(A) 직접 추정**과 비교해 평가한다.

## 1. 연구질문
- **RQ1** 구성한 GBWM 케이스에서 **B(LLM→스키마→DP)** 의 정답 일치율(SA)이 **A(순수 LLM)** 보다 높은가? 격차가 **입력 복잡도**와 함께 커지는가?
- **RQ2** **자가수정**(스키마 검증 피드백 루프)이 B의 SA·실행률(ER)을 끌어올리나?
- **RQ3** A·B의 오답 유형(잠금누락·우선순위·단위오독)과, 체계적 **과낙관** 여부.

## 2. 파이프라인
```
스키마 표집 → DP로 정답 계산 → (LLM이 지저분한 NL 생성)
   NL ─┬─ A: 순수 LLM이 목표별 답 직접 추정
       └─ B: LLM이 JSON 스키마 복원 → (검증·자가수정) → DP가 답 계산
   → 두 답을 gold(정답)과 채점 → 복잡도별 비교
```

## 3. 용어
- **gold Y\*** : 케이스의 정답. 목표별 `{E_ratio, P_full}`.
  - `E_ratio` = 목표 금액의 **기대 충족비율**(0~1, 부분충족 허용).
  - `P_full` = 목표 금액을 **100% 달성할 확률**(0~1).
- **A** = 순수 LLM 직접 추정(엔진 미사용). **B** = LLM→JSON스키마→DP.
- **SA(Solving Accuracy)** = 답이 gold와 일치(목표마다 |ΔE_ratio|≤τ & |ΔP_full|≤τ, **τ=0.05**)하는 케이스 비율.
- **ER(Execution Rate)** = (B) 유효·실행가능 스키마를 낸 비율.

## 4. GBWM DP 솔버 (`code/solver/`)
원전 **Das-Ostrov**(Dynamic Portfolio Allocation in GBWM). 월 스텝, **로그격자 후향 DP**, 부분충족 terminal `V=min(W,G)`.
- 답: `E_ratio = E[min(W_T,G)]/G` (격자). `P_full = P(W_T≥G)` (최적정책 하 **몬테카를로**, 격자 이산화 bias 없음).
- 다목표: **우선순위 순차예약**(상위목표를 그 기한에 인출 예약) — 실용 근사(완전 joint DP는 향후).
- 잠금 정책계좌: 납입기간 유동현금 차감 + 만기 수령액 유입(만기≤horizon인 목표만 사용). 수치 `core/youth.py`.
- 시장 μ/Σ = `core/config` 가정값(→`calibrate.py`로 실데이터 교체), 효율적 프론티어 15점. `preferred_assets`로 프론티어 제한.
- 검증: `solver/validate.py` (폐형식·몬테카를로·μ/σ±20% 민감도).

## 5. 테스트셋 (`code/dataset/`)
**스키마 S** = DP 입력 = LLM이 복원해야 할 것:
```
profile{age, monthly_income[]} · assets_liquid{cash,stock,bond}
accounts_locked[{product,tier,balance_start,contributions[{amount,start,end}]}]
cashflows{fixed_expenses[], fixed_incomes[], oneoff[]} · goals[{label,target,horizon_months,priority}]
preferred_assets[]
```
**복잡도 요인(독립변수, `build.LEVELS`)**: 목표수 · 잠금계좌수 · 고정지출수 · 수입원수 · 선호모드. **전조합 = 셀.**
- 표집범위 = **실제 한국 청년 통계 근거**(`sample.py` 주석에 출처; 일부 [가정] 표기).
- 생성: 셀마다 무작위표집 → DP로 정답 → **E_ratio 밴드로 버킷**(가능/경계/불가) → **거부표집 1:1:1**(최선노력).
- **2-tier 비용절감**: 검색은 저해상도+E_ratio만, 채택본만 최종 격자 + P_full MC.
- **말투**: NL 생성 시 LLM이 자유 다양화(우리가 고정하지 않음).
- 채점은 **gold Y\* 에만**(스키마엔 유일 gold 없음 — OptiMUS와 동일).

## 6. 실행법
**① 데이터셋 + LLM 프롬프트**
```bash
PYTHONPATH=code python3 -m dataset.make --per-bucket 3 \
    [--search-imax 300 --final-imax 800 --chunk 30 --max-draws 400 --seed 0]
# → data/cases.jsonl  +  data/render/batch_*.txt   (진행도 표시)
```
**② NL 생성(외부 LLM)** : `batch_*.txt`를 LLM에 투입 → `{"id","nl"}` JSONL → `data/nl_in/<모델>.jsonl` 저장(여러 LLM 가능).
**③ 합치기**
```bash
PYTHONPATH=code python3 -m dataset.ingest   # → data/dataset.jsonl (누락/잉여 리포트)
```
**④ 실험 (A vs B)**
```python
from core.slm import load_ollama
from experiment.run import run_experiment
from experiment.analyze import summary, by_group, mcnemar, bootstrap_ci_sa_diff
import json
gen = load_ollama("gemma4:12b")                       # 네 GPU(Ollama)
data = [json.loads(l) for l in open("data/dataset.jsonl", encoding="utf-8")]
res = run_experiment(data, gen)                        # 조건: A, B_off, B_on
print(summary(res))                                    # 조건별 SA/ER/|Δ|
print(by_group(res, "bucket"))                         # 복잡도별
print(mcnemar(res, "A", "B_off"), bootstrap_ci_sa_diff(res, "A", "B_off"))
```

## 7. 측정·통계
헤드라인 **SA(τ=0.05)** + **ER**. 보조 `|ΔE_ratio|·|ΔP_full|`·과낙관 부호. factor/bucket별.
쌍대 비교 **McNemar**(SA)·**부트스트랩 CI**(SA 차이). 자동·결정론 채점(LLM-judge 미사용). 사전등록(케이스·지표·τ 고정).

## 8. 확정 결정 (LOCKED)
| 항목 | 값 |
|---|---|
| GBWM 형식 | Das-Ostrov DP (LP 아님) |
| autoformulation | JSON 스키마 슬롯필링 (코드생성 아님) |
| 목표 충족 | 부분 충족 → 답 `{E_ratio, P_full}` |
| 우선순위 | =중요도(순차예약), 별도 가중치 없음 |
| 시장 μ/Σ | 실데이터 calibrate(없으면 가정값+민감도) |
| 시간 스텝 | 월 |
| 테스트 모델 | Gemma4-12B (Ollama) |
| 채점 τ | \|Δ\| ≤ 0.05 |
| 버킷 | E_ratio 밴드 0.95/0.70, 1:1:1 거부표집 |

## 9. 한계 (정직)
스키마-채우기 ≠ 모델합성 · 다목표=순차예약 근사 · 답은 시장모델에 조건부(미래 예측 아님) ·
합성 케이스 외적타당도(인간/실제 소수셋으로 보강) · 소표본 → CI · LLM 비결정성 → 시드·CI.

## 10. 인용
Das-Ostrov(GBWM DP) · OptiMUS·NL4Opt(autoformulation 평가) · Ledoit-Wolf(Σ) · Chopra-Ziemba(μ오차 지배). 상세 `prior_art.md`.