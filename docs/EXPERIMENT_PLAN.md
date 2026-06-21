# EXPERIMENT_PLAN — 실험 계획 (단일 확정 출처 · LOCKED)

> 이 문서가 **실험에 관한 유일한 현행 정의**다. 다른 문서(PLAN/DESIGN/RESEARCH/experiment_design/testset_spec)는
> 폐기되어 `legacy/docs_iterations/`로 갔다. 충돌 시 이 문서가 이긴다. 프로젝트 상위 정의는 `PROJECT.md`,
> 신규성은 `prior_art.md`, 형식 근거는 `gbwm_autoformulation.md`.
> **확정일: 2026-06-21.** 이후 "다른 소리" 방지를 위해 결정과 근거를 못박는다.

---

## 0. 한 줄 + 무엇을 재나
구성한 GBWM 케이스에서 **A(순수 LLM 직접 계산) vs B(LLM→스키마-IR→DP)** 의 **Solving Accuracy(정답 일치율)**
를 **입력 복잡도별**로 비교한다. (OptiMUS의 평가 방식과 동형: *formulation이 아니라 solution(답)을 채점*.)

## 1. 확정 결정 (LOCKED — 근거 포함)
| # | 결정 | 근거 |
|---|---|---|
| L1 | **헤드라인 = 답(Solving Accuracy)**, 추출정확도 아님 | "LLM+DSL+DP가 *더 정확한 답*을 주나"가 RQ. 추출정확도는 2차 진단. |
| L2 | **채점 = Y\*(DP가 낸 목표별 답)에만.** 스키마 gold(S\*)엔 채점 안 함 | 스키마는 동등 인코딩이 여럿 → 유일 gold 없음. OptiMUS도 solution 채점. |
| L3 | **GBWM 형식 = Das-Ostrov DP** (LP 아님) | 확률출력 P(W_T≥G) 직관적·고정 포트폴리오 라이브러리 정합·LLM이 모델 안 짜 취약성↓·1D 격자 고속. |
| L4 | **autoformulation = 스키마-IR + 슬롯필링** (코드생성 아님) | 파싱/실행 분리로 코드오류 회피·작은 로컬 LLM 적합. paradigm (b)/NL4Opt 계열. |
| L5 | **μ·Σ = 실데이터 캘리브레이션**(KOSPI·국고채 LW Σ + 공표 CMA μ; `calibrate.py`) | 인용가능·신뢰. 비교는 gold·B 공유라 캘리브레이션과 무관(±20% 민감도). |
| L6 | **시간 스텝 = 월** | 월 적립·지출·잠금만기 정밀(retail 단기목표). |
| L7 | **목표 충족 = 부분 충족 허용** | 자금 부족 시 하위목표가 부분적으로 채워짐(현실적). |
| L8 | **부분충족 형태 = 우선순위=중요도**(별도 가중치 슬롯 없음) | 추출·채점 단순 유지. 상위부터 기대충족 최대화, 남은 자금으로 하위. |
| L9 | **위험성향(low/mid/high) 폐기 → `preferred_assets`** | Das-Ostrov "프론티어 구간 제한"과 정합. 선호 있으면 제한, 없으면 full에서 DP가 최적 추천. |
| L10 | **목표별 답 Y\* = {기대 충족비율 E_ratio, P(완전달성) P_full}** | 부분충족(L7)의 자연스러운 출력. |

## 2. 연구질문
- **RQ1**: B의 SA가 A보다 높은가? 격차가 입력 복잡도와 함께 커지는가?
- **RQ2(메커니즘)**: 자가수정(self-correction)이 B의 SA·ER을 얼마나 끌어올리나?
- **RQ3(실패)**: A·B 오답의 유형(잠금누락·우선순위오류·단위오독)과, *체계적 과낙관* 여부.

## 3. 용어
- **gold = Y\***: 목표별 옳은 답 `{E_ratio, P_full}`. *유일·객관적*(모델 M에 조건부). 채점은 오직 Y\*에.
- **S\*(스키마)**: 채점 gold가 *아님*. 케이스 authoring 도구(Y\*=DP(S\*) 정의 + NL 생성).
- **Solving Accuracy(SA)**: 방법의 목표별 답이 Y\*와 일치(|ΔE_ratio|≤τ, |ΔP_full|≤τ; τ는 사전등록).
- **Execution Rate(ER)**: (B) 유효·파싱가능 스키마를 낸 비율.

---

## 4. DP 계산 (원전 Das-Ostrov · 정식) — `code/v3/gbwm_dp.py`
원전: Das, Ostrov, Radhakrishnan, Srivastav, *Dynamic Portfolio Allocation in GBWM* (Comp. Mgmt. Sci. 2020).
식 번호는 원전 기준.

**입력**: W₀(유동), 목표 G·기한 T(개월), 외생 포트폴리오 라이브러리 {(μ_k,σ_k)}, 월 현금흐름 C[0..T−1].

1. **자산모형 GBM(식2)**: 한 스텝 W(t+1)=(W(t)+C(t))·exp[(μ−σ²/2)Δ+σ√Δ·Z], Z~N(0,1), Δ=1/12, Z∈[−3,3].
   - 월환산: `m_k=(μ_k−σ_k²/2)/12`, `s_k=σ_k/√12`.
2. **격자**: **로그 간격** {W_i}, i=0..imax, [Wmin,Wmax]. Wmin/Wmax = 최악·최선 경로(Z=±3)+현금흐름 누적.
   - imax는 **수렴테스트로 선택**(키우며 답 변화 <0.5%까지). 임의값 금지.
3. **전이확률(식6)**: `p̃(W_j|W_i,k) = φ((ln(W_j/(W_i+C[t]))−m_k)/s_k)` → j에 정규화. (φ=표준정규 pdf)
4. **경계(부분충족, L7/L10)**: 도달 1/0이 아니라 **충족액** `V(W_i,T)=min(W_i,G)`.
5. **후향 Bellman(식5,7)**: `V(W_i,t)=max_k Σ_j p(W_j|W_i,k)·V(W_j,t+1)` — 각 노드서 최적 포트폴리오.
6. **답**: `E_ratio = V(W₀,0)/G` (기대 충족비율). `P_full` = 1단계의 최적정책을 고정한 2차 패스에서 `1{W_T≥G}`의 기대.

### 다목표 (우선순위=중요도, L8) — `code/v3/gbwm_multi.py`
우선순위 순으로 처리. 상위 우선순위 목표의 비용을 그 기한에 **인출로 예약** → 하위목표는 남은 자금으로 `{E_ratio,P_full}`.
- ⚠️ **정직 플래그**: 이는 *순차 예약 근사*(상위 풀 예약). **완전 joint 최적펀딩 DP는 향후과제**로 보고서에 명시.
  (Das-Ostrov 다목표 단순화와 동일 수준.)
- **잠금계좌(청년상품)**: 적립기간 월납을 순현금흐름에서 차감, **만기월에 (원금+이자+정부매칭) 인플로우**. 수치·출처 `youth.py`/`appendix/youth_policy_2026.md`.

## 5. 시장모델 / 효율적 프론티어 — `code/v3/frontier.py`
- **기초자산 3개**: 예금/현금, 채권(국고채 ETF), 주식(KOSPI).
- **μ = 공표 CMA 인용**, **Σ = 실데이터 Ledoit-Wolf**(constant-corr). 출처는 `calibrate.py` 산출 `data/v2/calibrated_params.json`.
- **효율적 프론티어** = long-only(w≥0, Σw=1) 평균-분산 최소분산을 목표수익 격자에서 풀어 **m=15개 (μ_k,σ_k)**(원전 m=15).
- **`preferred_assets`(L9)**: 지정 시 그 자산들로 프론티어 재계산(주식만이면 점 1개), 미지정 시 full → DP가 최적 추천.
- ★ 비교는 gold·B가 *같은 프론티어*를 쓰므로 캘리브레이션 절대값과 무관. 강건성은 μ/σ ±20% 민감도로.

---

## 6. 테스트셋 — 생성·채점 (다른 AI도 실행 가능)
한 케이스 = **(작성 스키마 S) → (DP 정답 Y\*={E_ratio,P_full} per goal) → (지저분한 한국어 NL)**.

### 6.1 스키마 S (= DP 입력 = LLM이 복원해야 할 것)
```
profile:        { age, monthly_income[] }
assets_liquid:  { cash, stock, bond }                      # → W0 = 합산(자유 재배분)
accounts_locked:[ { product, tier, balance_start,           # 청년 정책계좌(잠금→만기 인플로우)
                    contributions:[ {amount,start,end} ] } ] # 납입 스케줄: 증액/감액/중단·기존잔액 반영
cashflows:
  fixed_expenses:[ { label, amount | [lo,hi], months } ]   # 생활비·월세… (point 또는 범위)
  fixed_incomes: [ { label, amount, months } ]
  oneoff:        [ { label, amount(+지출/−유입), at_month } ]
goals:          [ { label, target, horizon_months, priority } ]   # priority 1=최고
preferred_assets: [ ... ] | []        # L9: 선호 있으면 프론티어 제한, []이면 full(시스템 추천)
```
- **고정지출 범위 규약(확정)**: 기본 = **중앙값**으로 Y\* 계산. (옵션: [lo,hi] 양끝 Y\* 범위도 robustness로 보고.)
- 현재자산은 *종류별*(추출 난이도). DP엔 유동 합 W0 + 잠금 스케줄만 필요.

### 6.2 복잡도 요인 (현실 메인 + 스트레스)
| 요인 | 메인(현실) | 스트레스 |
|---|---|---|
| 목표 수 | 1–4 | ≤8 (붕괴점 탐색, 비현실 인정) |
| 잠금 계좌 | 0–2 | — |
| 고정지출 수 | 0–6 | — |
| 수입원 수 | 1–2(본업+부수입) | — |
| 선호자산 | 없음/일부/전부 | — |
| **말투·서술** | **LLM 자유 다양화(고정 안 함)** | — |
- 전조합 셀마다 ≥N개. 파라미터는 현실 범위 **무작위 표집**(시드 고정, 손튜닝 금지).
- **커버리지**: 명백 가능/명백 불가/경계가 골고루(지표 비퇴화).
- **말투 다양화 = NL 생성 시 LLM에 위임(사전 enum 폐기)**. render_prompt가 '케이스마다 말투·길이·형식을
  자연스럽게 다르게, 사실 보존'을 지시. *우리가 말투를 고정하지 않음.*
- **표집 범위 = 실제 한국 청년 통계 근거**(`sample.py` 주석에 출처): 월소득 200–380만(신입평균 316·중위 282·
  청년취업자 266), 유동자산 0–3,600만(20대 금융자산 평균 3,625), 월세 45–90·생활비 70–120·통신/교통/관리 등
  (1인가구 지출 122–170만), 청년계좌 월 10–50만. 목표액 일부는 통계가 얇아 [가정] 표기. 구조 다양성 확률은 노브(통계 아님).

> 난이도 버킷 = gold E_ratio 밴드(기본 feasible≥0.95 / infeasible<0.70, `build.py` 파라미터). 채점 τ와 별개.

### 6.3 생성 파이프라인 (순서 = schema → DP → render-prompt). 모듈 `code/v3/casegen/`
1. **`sample`**: 요인 셀 × 현실범위 × 시드 → gold_schema.
2. **`to_dp`**: schema → DP입력(유동합 W0·cashflow·goals·ports=frontier·잠금계좌→만기인플로우) → **gold Y\*** = `gbwm_multi.diagnose`(imax≥1000). (검증 §8.2.)
3. **커버리지(최선노력)**: gold **E_ratio 밴드**로 버킷(가능/경계/불가) → 셀마다 거부표집으로 균형(지표 비퇴화).
4. **`build`**: 셀×N×시드 → `data/v3/cases.jsonl` = `{ id, gold_schema, gold_Y[goal]={E_ratio,P_full}, factor_tags, bucket, render_prompt }`. (말투는 외부 LLM이 부여 → ingest 시 `source` 태깅.)
   - `render_prompt`/`batch_prompt`는 "모든 사실 포함·누락변경 금지 + 말투 자유 다양화"를 지시(말투는 LLM이 부여).
5. **NL은 외부 생성**(사용자): `render_prompt`들을 생성자 LLM(Opus)에 돌려 `nl.jsonl{id, nl}` 회수 → 조인. (calibrate처럼 LLM 호출만 외부.)
> ⚠️ **라운드트립 충실도 복원검사·채점·A/B는 *실험 단계*** (생성기 범위 밖). 충실도는 render_prompt의 강제 + 스팟체크 + 실험 타당성절의 신뢰-복원자(≠테스트 모델, kappa)로.

---

## 7. 조건(독립변수) & 절차
- **A (순수 LLM)**: 자연어를 LLM이 직접 읽고 *목표별 {E_ratio, P_full}을 직접 추정*(엔진 미사용; 현실 소비자 베이스라인).
- **B (LLM→스키마-IR→DP)**: LLM이 스키마를 채움(`v3/compiler`,`prompt`) → DP가 답 산출. **자가수정 OFF/ON** 절제.
- (선택 **A2**: OptiMUS-동형 — LLM이 in-context로 형식화+계산까지, 외부 솔버 없이.)
- 테스트 모델 1개 고정(여유 시 1개 더, 순위 모델불변 확인). 시드 R회(확률성).
- **모델·환경**: 테스트 = Gemma 4-12B 4bit(Q4_K_M, RTX 4070 12GB) + 교차로 Qwen2.5-7B. **생성자 = Opus(별개 모델)** — 자기 테스트셋 생성 누수 회피.

## 8. 측정·통계 & DP 검증
### 8.1 채점 (오직 Y\*에)
- **주(헤드라인)**: 목표별 `|ΔE_ratio|`, `|ΔP_full|` → 평균/RMSE, **과낙관 부호**(추정−정답>0).
- **SA** = 답이 Y\*와 일치(|Δ|≤τ, 사전등록). A·B 모두 Y\*에 채점. **ER**(B). tier·style별.
- **2차 진단(헤드라인 아님)**: 스키마 슬롯일치 → 실패모드 분석 + 'robust(스키마 틀려도 답 맞음)' 간극.
- **쌍대 비교**(같은 케이스 A·B): 연속=Wilcoxon, 판정=McNemar, + 부트스트랩 95% CI.
- **자동·결정론 채점**(LLM-judge 금지). **사전등록**: 케이스·tier·지표·τ를 실행 *전* 고정.

### 8.2 DP 정답 검증 (gold 신뢰의 핵심) — `code/v3/validate_dp.py`
1. **σ→0 산술**: 무위험 정액적립이면 충족비율이 도달경계서 계단 → DP 재현.
2. **closed-form**: 단일 포트폴리오·단순 현금흐름은 로그정규 CDF로 `P_full` 해석해 → DP ±tol 일치.
3. **몬테카를로**: N=5만 경로 시뮬 → `E_ratio·P_full` ↔ DP (±2%).
4. **민감도**: μ/σ ±20% → 결론 불변.

---

## 9. 구현 맵 (지을 것 / 교체할 것)
| 신규 | 대체 대상 |
|---|---|
| `code/v3/frontier.py` (기초자산→프론티어, preferred 반영) | `v2/assets.candidate_portfolios` 흡수 |
| `code/v3/gbwm_dp.py` (원전 로그격자 DP, 부분충족) | **`v2/dp.py` 폐기**(선형격자+GH = 비원전) |
| `code/v3/gbwm_multi.py` (다목표 lexicographic → {E_ratio,P_full}) | `v3/engine_v3.py`·`v2/engine.py`(3-class verdict) 폐기 |
| `code/v3/validate_dp.py` (산술+closed-form+MC+민감도) | (신규) |
| `tests/test_v3_dp.py` | (신규) |
| 케이스 생성기 + A/B/채점 하니스 | 옛 `datagen/gen_verify/3arm` 폐기(legacy) |

## 10. 일정
1. ✅ 형식·결정 확정 + 문서/코드 정리(현재).
2. **DP 구현·검증**: frontier→gbwm_dp→validate_dp. *검증 3종 수치로 "정답 맞다" 증명* → multi.
3. **케이스 생성기**(요인×표집, schema→DP→NL, round-trip) + 파일럿 ~30.
4. **파일럿 → 효과크기·필요 N 추정.**
5. **본 실험**: A vs B(±자가수정) SA/ER × 복잡도 + 실패모드 + 강건성.
6. **표/그림 + PDF 보고서**(문제·동기·방법·구현·결과·논의·한계 + AI도구·인용).

## 11. 산출물 (과제 요건)
PDF 보고서(6 컴포넌트) · 코드(GitHub) · 데모 노트북 · AI 도구 사용 명시 · 인용(`prior_art.md`).

## 12. 범위·정직 한계 (보고서 명시)
- **스키마-채우기 ≠ 모델합성**: LLM은 고정 GBWM-DP 스키마를 채울 뿐(파라메트릭 autoformulation).
- **다목표 = 순차예약 근사**(완전 joint DP 향후).
- **답은 시장모델 M에 조건부**(현실 미래수익 예측 아님; 백테스트/충격은 범위 밖).
- **합성 케이스 외적타당도** 한계 → 인간작성·실제 소수셋으로 bound, kappa 보고.
- **단일 생성자(Opus) 말투 편향** 가능 → 가능 시 생성자 2개+.
- **소표본** → CI로 정직 보고. **LLM 비결정성** → 시드·CI.

## 13. 이론 앵커 (인용 — 원문 재확인 완료분)
- 도달확률·DP: **Das, Ostrov, Radhakrishnan, Srivastav** — A New Approach to GBWM (JOIM; Markowitz Best Paper 2019); *Dynamic Portfolio Allocation in GBWM* (CMS 2020).
- 다기간·우선순위(지도교수 라인): **Kim, Kwon, Lee 외** QF 20(3) 2020 (MSGP); **Kim, Lee 외** Ann. Oper. Res. 313 2022 (robust). *(우리는 DP 채택 — LP 라인은 대비용.)*
- autoformulation/평가: **OptiMUS**(AhmadiTeshnizi 외) — solution 채점 동형. **NL4Opt**, **Grammar Prompting**(Wang 외, NeurIPS 2023), **Autoformulation/MCTS**(Astorga 외, ICML 2025).
- 추정: **Ledoit-Wolf** 수축, **Chopra-Ziemba(1993)**(μ오차가 Σ오차보다 지배).
- ⚠️ **Sarkar et al.(2025)** 핵심 인용 금지(LLM·DSL 미사용·약저널; 외부 자동조사 과잉귀속 정정 사례).
