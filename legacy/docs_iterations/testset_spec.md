# 테스트셋 생성·채점 규격 (다른 AI도 실행 가능)

> 한 케이스 = **(우리가 작성한 schema S) → (원전 DP로 계산한 목표별 정답 p\*) → (지저분한 한국어 NL)**.
> 정답은 *계산된 사실*(DP, 독립검증). schema는 채점 gold가 아니라 authoring 도구(채점은 p\*에만).

## 1. Schema S (= DP 입력 = LLM이 복원해야 할 것)
```
profile:        { age, monthly_income[] }                  # age=청년 자격, 수입(여럿 가능)
assets_liquid:  { cash, stock, bond }                      # → W0 = 합산(자유 재배분 대상)
accounts_locked:[ { product, monthly|balance, start } ]    # 청년 정책계좌: 만기까지 잠금→만기 인플로우
cashflows:
  fixed_expenses:[ { label, amount | [lo,hi], months } ]   # 생활비·월세… (point 또는 범위)
  fixed_incomes: [ { label, amount, months } ]
  oneoff:        [ { label, amount(+지출/−유입), at_month } ]
goals:          [ { label, target, horizon_months, priority } ]   # priority 1=최고·유일
preferred_assets: [ ... ] | []        # 선호 있으면 프론티어 제한, []이면 full(시스템이 최적 추천)
```
- **risk low/mid/high 폐기.** 자산선택은 `preferred_assets`로.
- 현재자산은 *종류별*(추출 난이도). DP엔 유동 합 W0 + 잠금 스케줄만 필요.

## 2. DP 적용 (원전 Das-Ostrov; schema → p\*)
원전 식: GBM(식2), 경계 V=1 if W≥G(식5), 정규-pdf 전이 정규화(식6), 후향 Bellman max_μ(식7). **로그격자**.
- **W0** = assets_liquid 합. **잠금계좌**는 만기 전 제외 → 만기월에 수령액을 인플로우.
- **월 순현금흐름** contrib[t] = Σ수입 − Σ고정지출 − Σ(잠금계좌 월납). 일회 = outflows{월:금액}(+지출/−유입), 만기수령(−).
- **포트폴리오**: `preferred_assets` 있으면 그 자산들로 만든 프론티어 부분집합, 없으면 full 프론티어 → DP가 노드별 최적(식7).
- **다목표**: 우선순위 순, 상위목표 비용을 그 기한에 인출 예약(lexicographic 근사) → 목표별 p\*.
- **고정지출 범위 규약**: 기본 = 중앙값으로 p\* 계산. (옵션: [lo,hi] 양끝 p\*도 같이 보고 = robustness.)
- **DP 신뢰**: 원전대로 구현 + ① 산술 극단(무위험 정액적립 손계산) ② 몬테카를로 교차 ③ μ/σ±20% 민감도로 검증.

## 3. 복잡도 요인 (현실 메인 + 스트레스)
| 요인 | 메인(현실) | 스트레스 |
|---|---|---|
| 목표 수 | 1–4 | ≤8 (붕괴점 탐색, 비현실 인정) |
| 잠금 계좌 | 0–2 | — |
| 고정지출 수 | 0–6 | — |
| 선호자산 | 없음/일부/전부 | — |
| **말투·서술 노이즈** | **최대 다양화(공변량)** | — |
- 전조합 셀마다 ≥N개. 파라미터는 현실 범위 **무작위 표집**(시드 고정). 손튜닝 금지.
- **커버리지**: 명백 가능/명백 불가/경계가 골고루(지표 비퇴화).
- 말투 스타일뱅크: 격식·구어·오타·미끼숫자·단위혼용(만/억/천)·생략·이모지·사투리·다중질문 등.

## 4. 생성 파이프라인
1. **schema 표집**(요인 셀 × 현실범위 × 시드).
2. **gold p\*** = 원전 DP(schema). (+검증 §2.)
3. **NL 렌더**: *테스트 모델과 다른* 모델(예: Opus)이 schema → 지저분한 한국어. 스타일뱅크에서 1개 샘플. + **인간작성 소수셋**.
4. **라운드트립 충실도**: 제3자(사람/별도 모델)가 NL만 보고 schema 복원 → 일치분만 채택(또는 충실도 공변량), kappa 보고.
5. **레코드 출력**: `{ id, nl, gold_schema, gold_p[goal], factor_tags, style_tags, verify }`.

## 5. 채점 규격 (다른 AI도 동일하게)
입력: 한 방법(A=순수 LLM / B=LLM→DSL→DP, B는 자가수정 off/on)의 **목표별 p̂**(또는 판정).
- **주**: 목표별 `|p̂_g − p*_g|` → 평균/RMSE. **과낙관 부호**(p̂−p\*>0).
- **보조**: p를 임계로 잘라(가능/조건부/불가) **판정 일치율**. 스키마 슬롯일치 = 2차 진단만.
- **집계**: factor(복잡도)·style별. **쌍대**(같은 케이스) Wilcoxon(연속)·McNemar(판정) + 부트스트랩 CI.
- **자동·결정론 채점**(LLM-judge 금지). 사전등록(케이스·지표 고정 후 실행).

## 6. 현실 표집 범위 (예시 — 조정 가능, 한국 청년 기준)
W0(유동) 0–2,000만 · 월수입 150–400만 · 생활비 80–200만 · 목표액 300만–8,000만 ·
기한 6–60개월 · 청년계좌 월 10–50만 · 일회 보너스/지출 50–500만.

## 7. 출력 JSON 예 (한 레코드)
```json
{ "id":"C0001",
  "nl":"지금 통장에 한 800 있고 매달 50씩 모아요. 청년통장도 50씩 넣고...",
  "gold_schema":{ "assets_liquid":{"cash":8000000}, "accounts_locked":[{"product":"housing","monthly":500000,"start":0}],
                  "cashflows":{"fixed_expenses":[{"label":"living","amount":600000,"months":"all"}]},
                  "goals":[{"label":"jeonse","target":30000000,"horizon_months":36,"priority":1}],
                  "preferred_assets":[] },
  "gold_p":[{"goal":"jeonse","p":0.41}],
  "factor_tags":{"n_goals":1,"locked":1,"expenses":1,"pref":"none"},
  "style_tags":["구어체","단위생략"] }
```
