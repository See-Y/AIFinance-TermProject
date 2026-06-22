# 선행연구 · 신규성 (consolidated, 등급 표기)

> 출처: 외부 deep-research(Q1~Q6) + Claude 원문검증 로그 종합. **검증 등급**: ✅원문확인 /
> ◐preprint·2차 / ⚠약한출처(인용주의). 결론: 신규성은 "새 방법"이 아니라 **통합·응용**.

## 0. 한 줄 신규성
자연어→형식최적화(autoformulation)와 GBWM 결정론 솔버, 자가수정 닫힌루프는 각각 성숙했다.
그러나 *조사 범위에서* **지저분한 한국어 다목표 재무상황을 형식 스키마로 autoformulate 하여,
잠금-유동성 정책상품을 포함한 retail GBWM 도달가능성을 결정론 DP로 진단**한 통합은 발견되지 않았다.
기여 = **통합·응용·정량 실증**.

## 1. Autoformulation: 자연어 → 형식 최적화
- **NL4Opt** (NeurIPS 2022 competition): 개체인식→logical form(중간표현)→LP 컴파일. LLM이 코드 안 씀. ◐
- **Grammar Prompting** (Wang et al., NeurIPS 2023, arXiv 2305.19234) ✅: 최소특화 문법 예측 + **Earley 제약 디코딩**으로 문법적 유효성 보장. 오버헤드 낮음 → 우리 스키마 생성의 직접 근거.
- **Autoformulation via MCTS** (Astorga et al., ICML 2025, arXiv 2411.01679) ✅: NL→최적화모델, MCTS+기호 가지치기로 $P(m,c\mid d)=P(c\mid m)P(m\mid d)$ 탐색.
- **OptiMUS**: 멀티에이전트(Formulator/Programmer/Evaluator)+connection graph+단위/차원 self-reflection, 저신뢰 시 사람에게 질의. ◐
- **OptiMind** (로컬 20B): 문제클래스 힌트+솔버 피드백 다회+다수결(self-consistency). ◐
- **ReLoop / OptiRepair / SolverLLM / ORLoopBench** ◐: solver-in-the-loop 자가수정·행동검증, **feasibility–correctness gap**(돌아가도 의미 틀림, silent failure 최대 90%p) 개념.
- 표현 패러다임 3종: (a) 대수코드 직접생성(Pyomo/CVXPY; 구문오류 잦음) / (b) **IR·스키마**(파싱·실행 분리, 신뢰↑) / (c) 실행코드. → 본 연구 **(b)** 채택.

## 2. GBWM 결정론 정식화
- **Statman·Das·Markowitz·Scheid (2010)**: mental accounting을 mean-variance와 정합(목표별 sub-portfolio↔효율적 프론티어). 위험 = 변동성 아닌 **목표 미달 확률**. ◐
- **Das, Ostrov, Radhakrishnan, Srivastav** ✅: *A New Approach to GBWM*(J. Investment Mgmt; **Harry Markowitz Best Paper 2019**) — 연속시간엔 cubic analytic; *Dynamic Portfolio Allocation in GBWM*(2020) — **격자 후향 DP로 도달확률 최대화**. ← 본 연구 솔버의 정통 근거.
- **Kim, Kwon, Lee, Kim, Lin (2020)** *Quantitative Finance* 20(3):515–526 ✅ (지도교수 라인): 다목표·다기간 **MSGP(LP)**, 우선순위 **lexicographic**.
- **Kim, Lee, Kim, Fabozzi (2022)** *Annals of Operations Research* 313 ✅: 시나리오트리 차원폭발을 **uncertainty set→SOCP**로 회피(robust).
- **Bae, Lee et al. (2024)**: 다기간 stochastic MIP **목표 연기(postponement)**. ◐
- **G-Learner / GIRL**(RL GBWM), **연속시간 HJB**(*A Continuous Time Framework for Sequential GBWM*, Mgmt Sci): 더 일반적이나 단기·소액 retail엔 과함 → 미채택, 비교용 언급.
- **계산법 선택**: 단기·소액 retail에서 **Backward DP**(현금흐름 정확 통합, ms급, 샘플링 과낙관 없음) ≻ Forward MC(운 좋은 소수경로→과낙관) ≻ 단일기간 MVO(적립 무시). → DP 채택 근거.

## 3. 금융에서의 LLM·자가수정·신경-결정론 닫힌루프
- **Hubble** (Shi, Yan, Cai, Lv 2026, arXiv 2604.09601) ✅(preprint): "LLM을 무제약 코드생성기로 두지 않고 **해석가능 연산자 트리로 제한, 결정론 파이프라인으로 매 후보 검증, 진단을 다음 라운드에 되먹임**." → 우리 *스키마 제한+검증+자가수정* 의 직접 선례(단 알파팩터 발굴용, 인간 재무 feasibility 모듈 없음).
- **FolioLLM**(Stanford CS224N): 정성 선호→검색→ETF→MVO 비중. 목표 *타당성*·적립 동학 없음. ◐
- **Wu, Zhang, Niu** (IEEE): NL→SQL유사 ETF DSL→AST→실행. 입력이 매매규칙에 국한, 가계 현금흐름·목표 타당성 없음. ◐
- **ReOpt-LLM**(arXiv 2605.18692): NL 업데이트→최적화모델 패치→solver→retry 수리 루프. 금융 확률동학 없음. ◐ / **LM4Plan**: NL→PDDL + VAL 검증 루프. ◐
- **자가수정 일반**: *When Can LLMs Correct Their Own Mistakes?*(TACL 서베이), *Self-Correction Bench*(NeurIPS) — 내재적 자가수정의 한계·맹점. ◐
- ⚠ **Sarkar/Patra et al. (2025)** "AI-Driven Goal Based Financial Planning"(Rademics, ISSN 3048-880X): **약/predatory 의심**(버즈워드 패딩·무관 참고문헌). 원문 정독 결과 **LLM·자연어·DSL 미사용**(LSTM+RL+MC). deep-research가 C1/C5를 과잉귀속함을 적발. → **핵심 인용 금지**, 기껏해야 "비-LLM MC feasibility의 약한 예"로만.

## 4. 추정·통계 토대 (솔버 입력)
- **Ledoit & Wolf** ✅: 표본공분산의 노이즈를 안정 타깃으로 선형 수축(closed-form). 본 연구는 **constant-correlation 타깃**(체계적 위험 보존; scikit-learn 기본 identity 타깃은 부적합).
- **Chopra & Ziemba (1993)** ✅: 기대수익 추정오차가 공분산 오차보다 **10~20배** 치명 → **공표 CMA(보수적 μ) + LW(Σ)** 선택의 근거.

## 5. LLM의 한계 (동기 보강)
- **The Model Says Walk: Surface Heuristics Override Implicit Constraints** (arXiv 2603.29025): 표면 휴리스틱이 암묵적 실행가능성 제약을 덮어써, 수학적으로 불가능한 목표에도 낙관 동조. ◐
- **Long-horizon planning 실패**(arXiv 2601.22311 등): 다단계 추론·계획에서 LLM 신뢰성 저하. ◐
- LLM **과신/calibration** 문헌: verbalized confidence가 체계적으로 과대. → "계산은 결정론 엔진" 설계 정당화.

## 6. 한국어 금융 NLP (인접, 그러나 과제 부재)
- **Won** (arXiv 2503.17963, 8만), **KFinEval-Pilot** (arXiv 2504.13216) ◐, **eKoNLPy**(경제·금융 형태소): 한국 금융 NLP 자원은 있으나 **목표-feasibility/autoformulation 과제는 없음** → 자체 데이터 필요 근거 + "한국 금융 NLP는 있으나 우리 과제는 공백".

## 7. 커버리지 매트릭스 & 공백
| 시스템 | NL입력 | 형식화(스키마/DSL) | 자가수정 | GBWM feasibility | 잠금 정책상품 |
|---|---|---|---|---|---|
| Das-Ostrov / Lee | – | – | – | ✅(DP/LP) | – |
| Hubble | (퀀트) | ✅ | ✅ | ✗(알파팩터) | ✗ |
| OptiMUS/Autoformulation | ✅ | ✅ | ✅ | ✗(일반 OR) | ✗ |
| FolioLLM / Wu | ◐ | ◐ | ✗ | ✗(비중·매매) | ✗ |
| **본 연구** | ✅(한국어) | ✅(JSON 스키마) | ✅(검증 피드백) | ✅(부분충족 DP) | ✅(청년상품) |
- 두 계보 — **(A) 코드 정밀 컴파일·자가수정**(Hubble·OptiMUS, feasibility 모듈 없음) vs **(B) 자산관리 GBWM**(Das·Lee, NL/자가수정 없음) — 의 **융합**이 공백. 본 연구는 A의 형식화·자가수정을 B의 GBWM-DP 앞단에 결합하고, 한국 청년 잠금-유동성 상품으로 좁혀 실증한다.

## 정직 주의 (인용 규율)
- ✅앵커(Das-Ostrov, Lee MSGP/robust, Grammar Prompting, Autoformulation, Ledoit-Wolf, Chopra-Ziemba)만 핵심 인용. ◐는 등급 표기. ⚠(Sarkar)는 핵심 인용 금지.
- 일부 arXiv 번호·SLM 벤치마크 수치는 2차/preprint → 최종본 전 원문 재확인.