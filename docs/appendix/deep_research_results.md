# Deep-Research 결과 모음

> 외부 deep-research AI의 답변을 질문별로 누적 저장한다. **검증 상태**를 함께 표기한다.
> 진행: **Q1 수신 완료** / Q2~Q6 대기.
>
> ⚠️ 주의: 아래 본문은 외부 AI 출력이다. 일부 수치·인용(특히 SLM 벤치마크 표, 블로그 출처)은
> 1차 검증 전이며, 최종 보고서 인용 전 원문 확인 필요. 신규성 주장도 추가 검증 대상.

---

## 0. 스코프 고정 (이 프로젝트의 정의)

**작업 제목(working title):** *Computational Architectures for Safe Goal-Based Wealth
Management: A Natural Language-to-DSL Translation and Feasibility Engine*

**기여(=비교 대상, 실험의 핵심):**
1. 자연어(한국어) → **형식 DSL** 번역 (문법 제약, 로컬 SLM).
2. **컴파일러/검증기 피드백 기반 닫힌 자가수정 루프**(retry budget B=3).
3. 위 파이프라인 **vs 순수 LLM 직접 판정**의 안전성·정확성 비교.

**환경(=기여 아님, 표준 방법론 채택 후 전 조건에서 고정):**
- 결정론적 판정 엔진 = GBWM **도달확률** P(W_T≥G) (Monte Carlo) + **MVO** + Ledoit-Wolf 공분산.
- 자산 파라미터 = 실데이터 추정(환경). 새 방법 발명 금지, 출처만 명확히.

> 즉 엔진·자산모형은 "올바르게 한 번 세팅"하고 고정하는 배경이며, 변수로 비교하지 않는다.

---

## Q1. 선행연구 & 신규성 (수신: 외부 deep-research)

### 동기 (왜 디커플링이 필요한가)
- LLM은 auto-regressive 토큰 예측기로, 결정론적 수학 법칙으로 계산·추론하지 않는다. 금융처럼
  위험 민감 도메인에서 이는 **환각**(없는 ETF 티커·잘못된 보수율·비현실적 수익률 단언)으로 발현.
- **heuristic-constraint conflict**: 표면적 휴리스틱 단서가 암묵적 실행가능성 제약을 덮어써,
  수학적으로 불가능한 목표(예: 시드 500만원·월 100만원 저축으로 2년 5천만원)에도 LLM이
  투기자산(코인·레버리지 ETF)을 추천하며 낙관적으로 동조("efficiency-sigmoid" 실패).
- 해결: LLM을 **의미 번역 레이어**로 제한 → 형식 DSL → 결정론적 컴파일러 검증 → GBWM+MVO
  정량 엔진. 수학적 상한을 강제해 과낙관·불가능 계획 생성을 차단.

### 가장 가까운 선행연구 (5계열)
1. **Wu, Zhang, Niu — 금융 중간 DSL 컴파일러** (IEEE, "Formulating Financial Trading
   Strategies Using LLM: A DSL-Mediated Approach via ICL"): 자연어→SQL유사 ETF DSL→AST→
   범용코드 실행. 그러나 입력이 **매매 규칙·시장 신호**에 국한, 가계 대차대조·현금흐름 누적·
   개인 목표 타당성 표현 없음.
2. **FolioLLM (Stanford CS224N)**: 정성 선호→(FAISS 검색)→ETF→MVO로 **포트폴리오 비중** 출력.
   목표 달성 **타당성**이나 적립 현금흐름의 확률 동학은 다루지 않음.
3. **Sarkar, Pal, Datta — 정량 feasibility 엔진**: LSTM 현금흐름 예측 + RL + Monte Carlo로
   목표 타당성 검증. 단, **구조화 표/오픈뱅킹 API** 입력, 자연어 인터페이스 없음. (+상용
   Patrimeum: 가계 대차대조·human capital·수천 MC 경로로 목표 확률·shortfall.)
4. **ReOpt-LLM (OR)**: 자연어 업데이트→최적화모델 패치→solver→**retry budget 내 수리 루프**.
   금융 자산 공분산·확률 동학·리스크 프로파일 없음. (+LM4Plan: NL→PDDL, VAL 검증 루프.)
5. (참고) LLM-Black-Litterman, Evolving Portfolio Heuristics(self-correcting PO) 등은
   **비중/뷰 생성**에 집중.

### 신규성(gap statement)
> 파이프라인 **[한국어 자연어 → 로컬 SLM → 중간 형식 DSL → 컴파일러 검증·자가수정 루프 →
> 결정론적 GBWM+MVO 엔진]** 전체는 **미개척**. 학계 LLM 연구는 LLM을 직접 자문/코드작성/뷰생성에
> 쓰고, 정량 재무연구는 수치 입력의 다기간 최적화에 집중 — 둘을 잇는 **개인 목표 타당성 진단**은
> 공백. ⚠️ (이 공백 주장은 추가 검증 필요 — Q1 외 후속 조사로 재확인.)

### 비교표 (외부 AI 정리, 검증 전)
| 차원 | 제안 시스템 | Wu et al. | FolioLLM | Sarkar et al. | ReOpt-LLM | Patrimeum |
|---|---|---|---|---|---|---|
| 입력 | 비정형 한국어 | 비정형 텍스트 | 정성 선호 | 표형 재무기록 | 비정형 텍스트 | 은행 API |
| 중간표현 | GBWM DSL | SQL유사 ETF DSL | 벡터DB 인덱스 | 구조화 JSON | 수학 변수 | 확장 대차대조 |
| 출력 | 타당성 분류+조정 | 실행 매매코드 | 포트 비중 | 시뮬 결과 | solver 해 | MC 경로 |
| 확률 엔진 | 연속시간 SDE+MVO | 실행 시뮬 | MVO | LSTM·RL·MC | MIP solver | 다중경로 MC |
| 안전장치 | 디커플드 결정엔진 | 구문검증 | 자산필터 | 규칙알림 | 닫힌수리루프 | 컴플라이언스 |
| 대상 | 사회초년생 | 알고트레이더 | 자기주도 투자자 | 디지털뱅크 | 운영관리자 | 기관자문 |

### 외부 AI가 제안한 구현 디테일 (참고용 — 우리 '환경' 후보)
- **DSL 문법(CFG)**: `Plan → GoalDecl WealthDecl RiskDecl` /
  `GOAL <str> TARGET <int> CURRENCY <str> HORIZON <int>` /
  `WEALTH START <int> CONTRIBUTION <int>` / `RISK PROFILE <C|M|A> MAX_VOL <dec>`.
- **자가수정 루프**: Lark 파서가 (1)문법 (2)타입/단위 (3)업무규칙 검증
  (예: 저축 C ≤ 소득 I − 지출 E; 기간 T ≤ 120개월). 위반 시 **구조화 error patch**
  (`error_class`, `invalid_token`, `constraint`, `system_instruction`)를 컨텍스트에 되먹임,
  **retry budget B=3**, 실패 시 안전 폴백 UI.
- **엔진**: MVO(무공매, σ≤σ_max) → μ*,σ* → 이산화 SDE 적립식 wealth 동학 →
  Monte Carlo **K=10,000** 경로로 P(W_T≥G).
  분류: **Reachable P≥0.90 / Conditionally 0.50≤P<0.90 / Unrealistic P<0.50**.
  조정안: T*(최소 기한), C*(최소 월저축), G*(현실 목표) 각각 P≥0.90 만족하는 해.
- ⚠️ **SLM 벤치마크 표**(Qwen3-8B Q8 92% 등)·일부 수치는 블로그/2차출처 기반 → **우리 실험으로
  직접 측정**해야 하며 인용 그대로 쓰지 말 것.

### 우리 스코프에 대한 함의
- DSL 설계·자가수정 루프·plain-LLM 비교 = **우리가 직접 구현·실험**(기여).
- GBWM 도달확률+MVO+자산추정 = **표준 채택 후 고정**(환경). 위 디테일을 출발점으로 삼되,
  임계값(0.9/0.5)·MAX_VOL 매핑 등은 문헌 근거로 확정(Q2/Q3 답변 후).

---

## Q1 참고문헌 (외부 AI 제공, URL 보존 — 원문 검증 대상)
1. AI Financial Advisors vs Human Advisors 2026 — aimagicx.com
2. LLMs for Financial and Investment Management: Applications and Benchmarks — pm-research.com
3. How Wealth Management Firms Can Use AI — neurons-lab.com
4. Monthly Income and Expense Data — ResearchGate
5. Adapting Goals When Life Changes — Medium (Niphakis)
6. CFA Institute, Ch.7 Natural Language Processing — rpc.cfainstitute.org
7. 2026 Q2 White Paper: Hey AI, Give Me Investment Advice — verdence.com
8/9. The Model Says Walk: Surface Heuristics Override Implicit Constraints — arXiv 2603.29025
10/12/17. Formulating Financial Trading Strategies Using LLM (DSL via ICL) — IEEE 11108657 (Wu, Zhang)
11. Democratizing Large-Scale Re-Optimization with LLM-Guided Model Patches (ReOpt-LLM) — arXiv 2605.18692
13. A Generative Probabilistic Approach for Goal-Based Portfolio Optimization — OpenReview
14/20. AI-driven Goal-Based Financial Planning (LSTM+RL+MC; Sarkar et al.) — ResearchGate 376840766
15. FolioLLM — Stanford CS224N
16. Evolving Portfolio Heuristics: Self-Correcting LLM for PO — IEEE 11200704
18/19. Integrating LLM-Generated Views into Black-Litterman — arXiv 2504.14345 / ICLR
21. Patrimeum — Lifetime wealth planning API
22. LM4Plan: RE-Driven Planning Domain Generation via LLMs (PDDL+VAL) — Sapienza ICAPS25
23. Can LLM Financial Investing Strategies Outperform the Market? — arXiv 2505.07078
24. G-Learner and GIRL: Goal Based Wealth Management with RL — ResearchGate 340159031
25. Local LLM Agent Benchmark (6 models) — dev.to  ⚠️(2차출처)
26/27. Why Reasoning Fails to Plan: Long-Horizon LLM Agents — arXiv 2601.22311
28. Run a Local LLM on Windows — Corsair
29. Streamline Trade Capture with Self-Correcting AI — NVIDIA blog
30. Self-Correcting Code Generation Using SLMs — arXiv 2505.23060
31/32. Self-Correction Bench: Self-Correction Blind Spot — NeurIPS
33. When Can LLMs Correct Their Own Mistakes? (survey) — TACL
34. Can LLMs Correct Themselves? Benchmark — arXiv 2510.16062
35. Leveraging LLMs for Multi-File DSL Code Generation (industrial) — arXiv 2604.24678
36. On Intrinsic Self-Correction of LLMs — GitHub HaitaoMao
37. AI in Personalized Financial Advisory (robo-advisors, ethics) — themanagementjournal
38. Wealth Management and Retirement — ResearchGate 358126631
39. LLM-based Personalized Portfolio Recommender — ResearchGate 398721002
40. MATLAB MCP servers for quant agent — MathWorks blog
(+ CNFinBench — arXiv 2512.09506)

---

## Q2. 현실성 = 도달확률(reachability probability) 계산 방법론 (수신)

### 이론 토대
- GBWM은 위험을 "변동성"이 아니라 **목표 미달 확률**로 정의. Statman·Das·Markowitz·Scheid(2010)가
  mental accounting을 mean-variance와 정합화(각 목표 sub-portfolio가 효율적 프론티어로 매핑).
- Bernoulli(1738) 한계효용 → 목표 임계 부근은 **계단형(all-or-nothing) 효용** → 목표 돌파 확률
  최대화가 목적함수.

### 단일목표 공식
- 목적: `max Pr(W(T) ≥ H)` (효율적 프론티어 제약 하).
- **Das, Ostrov, Radhakrishnan, Srivastav(2018)**: 연속시간 GBM 가정 시 효율적 프론티어 위
  최적점이 **3차 다항식(cubic)** 의 실근으로 analytic 해. 계산 즉시.
- ⚠️ **한계(중요)**: 연속시간 SDE 해는 **중간 현금흐름(월 적립·지출)을 못 넣음**. 사회초년생은
  적립이 도달가능성의 주동인 → **이산 다기간 전이식 + DP** 필수: `W_{t+1}=(W_t+F_t)(1+R_{t+1})`.

### 다기간 (지도교수 라인 — 우리 환경의 정석)
- **MSGP** (Kim, Kwon, **Lee**, Kim, Lin 2020, *Quant. Finance* 20(3)): 다목표·다기간을 **LP**로,
  우선순위 **lexicographic**(높은 우선순위 성공확률 보존하며 하위 목표 최대화).
- **Robust** (Kim, **Lee**, Kim, Fabozzi 2022, *Ann. Oper. Res.* 313): 시나리오트리의
  차원의저주를 **uncertainty set**(polyhedral/ellipsoidal)로 회피 → **SOCP**, 시나리오 생성 불요.
- **Goal postponement** (Bae, **Lee** et al. 2024): 다기간 stochastic MIP로 목표 연기 로직.

### 계산법 선택: **Backward DP(권고) vs Forward MC**
| 차원 | Backward DP (wealth grid) | Forward MC |
|---|---|---|
| 틀 | Bellman 후향재귀, **정확한 전역 최적정책** | 경로 전방전파, 정책 평가 |
| 현금흐름 | **정확 통합** `W_{t+1}=(W_t+F_t)(1+R)` | 경로엔 가능하나 정책 최적화는 비쌈 |
| 단기(≤12달) 비용 | **매우 낮음**(12~52스텝, ms) | 높음(10⁴~10⁵ 경로) |
| 안전성(과낙관) | **높음**(샘플링 편향 없음) | 낮음(운좋은 소수경로→과낙관) |
| 경로제약(거래비용 등) | 통합 어려움 | 용이 |
- **권고: 단기·소액 retail → Backward DP.** 정확·고속·**안전**(우리 주제와 정합). MC의
  샘플링 과낙관은 우리가 막으려는 바로 그 위험.
- DP는 **"point of no return"** `W_t < H/(1+R_max)^(T-t)` 를 즉시 비현실 플래그로 감지.
- DP는 Trajectory-Conditioned Portfolios(뒤처지면 고위험, 앞서면 보존자산)도 산출.

### 임계 컨벤션 ⚠️ (Q1과 불일치 → 확정 필요)
- Q2: **Reachable P≥0.85 / Conditionally 0.50≤P<0.85 / Unrealistic P<0.50**
- Q1: 0.90 / 0.50 — **0.85 vs 0.90 확정 필요**(문헌 근거로). recourse 목표도 P≥0.85.

### Recourse (조정안) — DP 후향유도로 정확 계산
- 목표하향 `H* = max{h: Pr(W_T≥h)≥0.85}`
- 저축증액 `F* = min{f: Pr≥0.85}`
- 기간연장 `T* = min{T+ΔT: Pr≥0.85}` (Bae, Lee 2024)

### DSL 벡터 / validator (Q1과 정합)
- `G = <W0, H, T, F_t, p>` (초기자본·목표·기한·월적립·우선순위).
- validator sanity: `W0≥0, H>0, 0<T≤12, F_t≥0`; 논리모순 `H<W0` 또는 `W0+ΣF_t≥H`(수익 없이 달성).

### 우리 스코프 함의
- **환경 확정 방향**: 판정 엔진 = **Backward DP on wealth grid**(MC 아님), 도달확률 기반,
  임계 0.85(또는 0.90, 확정). 자산수익/공분산은 Q3에서 추정법 확정.
- 단, 우리 기여는 여전히 DSL+자가수정 vs plain-LLM. 엔진은 표준 채택·고정.

### Q2 참고문헌(검증 대상)
- Statman/Das/Markowitz/Scheid (2010); Das, Ostrov, Radhakrishnan, Srivastav (2018) "A New
  Approach to GBWM" — srdas.github.io/Papers/GBWM.pdf.
- Kim, Kwon, Lee, Kim, Lin (2020) *Quant. Finance* 20(3):515–526 (MSGP).
- Kim, Lee, Kim, Fabozzi (2022) *Ann. Oper. Res.* 313 (multi-stage robust).
- Bae, Lee et al. (2024) goal postponement (multistage stochastic MIP) — ResearchGate 383566320.
- Das et al. GBWM-RL — srdas.github.io/Papers/GBWM_RL_FINAL.pdf.
- (전체 URL 목록은 사용자 붙여넣기 원문 보존.)

---

## Q3. 자산 수익률·공분산 추정 (수신) — '환경' 확정의 핵심

### 공분산 Σ: Ledoit-Wolf 선형 수축, **constant-correlation 타깃**
- 표본공분산 S는 noise에 민감(error maximization) → MVO가 가짜 무상관에 과배분, 불안정.
- `Σ̂ = δ*F + (1−δ*)S`, δ*는 Frobenius 거리 최소화의 **closed-form**(CV·자유모수 불필요 → 로컬에 적합).
- **타깃 F = constant-correlation**(분산은 표본 유지, 모든 쌍상관을 평균상관으로 대체). 자산들이
  공통 체계적 위험을 공유한다는 방어적 prior.
- ⚠️ **주의**: scikit-learn `LedoitWolf` 기본 타깃은 **identity(zero-corr, equal-var)** → 체계적
  위험 과소평가, safety-first에 위배. 우리는 **constant-correlation 타깃을 명시 구현**해야 함.
- N=3 소규모라도(관측 T≫N) 권장: 비정상성·레짐변화·국지적 이상치(예: 2024.12 계엄 패닉)를
  장기평균으로 끌어당겨 과집중 방지. (비선형 수축/DCC-GARCH/MCD는 3자산엔 과함/불안정.)

### 기대수익 μ: 4프레임 비교 → **공표 CMA 채택**
| 프레임 | 메커니즘 | 한계 | feasibility 적합성 |
|---|---|---|---|
| 역사평균 | 과거수익 평균 | 추정오차·표본창 민감 | 낮음(과낙관) |
| GMV(최소분산) | 수익추정 회피 | 수익벡터 무시 | **부적합**(목표 도달여부 판단 불가) |
| Black-Litterman | 시장균형 역최적화+베이즈 | **시총가중 필요→예금 매핑 불가** | 유동자산엔 좋으나 예금 부정합 |
| **CMA** | 기관 공표 장기 전망 | 주기적 갱신·기관 가정 의존 | **최고 안전**(보수적 상한→과낙관 차단) |
- **결론**: 텀프로젝트엔 **CMA가 최선**. 노이즈 제거, 예금=공표 단기금리로 자연 수용,
  보수적 상한으로 LLM 과낙관 방지. (출처 후보: 한국투자신탁운용 2026 장기 CMA, J.P.Morgan, Amundi.)
- ❓ 결정: 어느 기관 CMA를 쓸지(국내 1개 + 글로벌 1개 교차?), 갱신연도.

### 한국 데이터 소스(공분산 추정용 — 역사 데이터)
| 자산 | 프록시 | 소스 | 식별자 | 창/주기 |
|---|---|---|---|---|
| 예금 | 신규취급 정기예금 가중평균금리(가계) | BOK **ECOS** | 표 1.2.1.1 | 월, 5–10년 |
| 국고채 | 3년 KTB **Total Return** | KRX/KOFIA, ETF 프록시 | 114100(RISE)·114820(TIGER) | 일, 5–10년 |
| 주식 | **KOSPI Total Return**(배당포함) | KRX Data Portal | ^KS11 / KOSPI.KS | 일, 10–20년 |
- ⚠️ 가격지수 아닌 **TR 지수** 사용(배당·Value-up 반영). YTM 아닌 채권 **TR** 사용.

### 추정 컨벤션
- **로그수익률** `r_t=ln(P_t/P_{t-1})`(시간가산성). 일별→**월말 기준 월별 집계**(주기 정렬·노이즈↓).
- 창 **10년**(다양한 레짐 포착, 그 이상은 구식 구조 혼입 위험). 연율화 ×12(월)·×252(일). **long-only**.
- 예금 모델링: (a) **별도 자산**(`r=d_t/12`; 금리상승기 KOSPI·KTB와 음의 공분산→분산효과) 또는
  (b) **무위험**(σ=0, cov=0). 둘 다 방어 가능 → 택1 후 명시.

### feasibility 공식 (Q3 제시) — ⚠️ Q2와 reconcile 필요
- 단일기간 요구수익률 `μ_req=(W_T/W_0)^{1/T}−1` → 효율적 프론티어 `σ_p(μ_req)`와 비교해 분류
  (Reachable: μ_req≤max(μ̂) & σ_p≤shortfall허용 / Conditionally / Unrealistic: μ_req>max(μ̂)).
- ⚠️ **이 μ_req는 월 적립 F_t를 무시**(W_T/W_0만). Q2의 DP 도달확률은 적립 포함.
  → **통합 방침**: 엔진 코어 = **Q2의 backward DP(적립 포함, 도달확률)**, 입력(μ̂=CMA, Σ̂=LW)은
  **Q3에서 추정**. μ_req 단일식은 빠른 사전 스크리닝/직관용 보조 지표로만.

### '환경' 잠정 확정(연구 후 최종화)
- μ̂ = 공표 CMA(국내+글로벌), Σ̂ = Ledoit-Wolf **constant-correlation**, long-only 3자산.
- 데이터 = BOK ECOS(예금)·KTB TR ETF·KOSPI TR, 10년 월별 로그수익률, 연율화.
- 판정 엔진 = Q2 backward DP 도달확률(임계 0.85/0.90 확정 대기), recourse H*/F*/T*.
- 이 전부는 **기여 아님(고정 배경)**. 기여는 DSL+자가수정 vs plain-LLM.

### Q3 참고문헌(검증 대상, 핵심만)
- Ledoit & Wolf "Honey, I Shrunk the Sample Covariance Matrix"(constant-correlation target);
  Review & Guide to Covariance Matrix Estimation.
- CMA: 한국투자신탁운용 2026 장기 CMA(sedaily 보도); J.P.Morgan/Amundi LTCMA.
- 데이터: BOK ECOS(표 1.2.1.1), KRX Data Portal, RISE/TIGER KTB ETF, KOSPI TR.
- (전체 URL은 사용자 붙여넣기 원문 보존.)

---

## Q1-1. 공백(신규성) 반증 검증 (수신) — **판정: (b) 부분점유, 신뢰도 高**

### 결론
- **통합 파이프라인 C1→C5(엔드투엔드)를 단일 연구/제품으로 구현한 대조군은 미발견** → 통합은 공백.
- 그러나 **구성요소 블록은 각각 성숙**(서로 다른 분과에서 독립 진화) → 신규성은 "발명"이 아니라
  **"통합·삽입"** 에 있음.

### 후보 시스템 커버리지 매트릭스 (외부 AI 정리)
| 시스템 | C1 입력 | C2 DSL번역 | C3 자가수정 | C4 feasibility | C5 안전 | 출처 | 차이 |
|---|---|---|---|---|---|---|---|
| **Sarkar et al. (2026)** | Yes | **No** | **No** | **Yes**(MC 도달확률+recourse) | Yes | peer(약) | DSL·validator 루프 없음, LLM 직결 |
| **Hubble** (arXiv 2604.09601) | No(퀀트) | **Yes**(Factor Expr Lang) | **Yes**(AST 샌드박스 3검증) | No | No | peer | 인간 재무 feasibility 모듈 없음 |
| Aviation Fin Agent (2026) | Yes | Partial(PlanOutput JSON) | Yes(Verify-Correct, MAX_ITER) | No | Yes | **블로그** | 가계 목표확률 진단 없음 |
| SmartEval (2026) | No(솔리디티) | Yes | Yes | No | No | peer | 재무계획 엔진 없음 |
| DhanMitra (2021) | Yes | No | No | Partial | No | peer(IJIRT) | 즉시 비중매핑, 컴파일루프 없음 |

### 두 계보의 분리 (공백을 지키는 구조)
- **계보 A(코드 정밀 컴파일)**: NL→DSL→AST 샌드박스→오류환류 자가수정 (Hubble, SmartEval). C2+C3 완성, **C4 없음**.
- **계보 B(자산관리 시뮬)**: NL→몬테카를로/시뮬→feasibility+recourse (Sarkar). C4+C5 완성, **C2+C3 없음**(LLM 직결).
- 우리 = **A의 컴파일 자가수정 층을 B의 목표-feasibility 엔진 앞단에 삽입** → 두 계보 융합이 공백.

### 우리 기여의 정밀 재정의 (중요)
> "자연어 → **DSL + 결정론적 validator 자가수정 루프** → 목표 도달가능성(GBWM) 진단" 에서,
> **DSL+자가수정 층의 삽입이 수치 환각/과낙관(unsafe-optimism)을 줄이는가**를 실증.
> Sarkar식 'LLM→엔진 직결'이 갖는 제어불가 산술오류를 정확히 타겟.

### ★ 실험 설계 갱신 (3-arm 비교) — 기존 2-arm에서 확장
- **A. 순수 LLM 직접 자문**(엔진 없음): plain-LLM 판정.
- **B. LLM→엔진 직결**(DSL/validator 없음, Sarkar식 ablation): LLM이 파라미터를 직접 뽑아 엔진 투입.
- **C. 우리(전체)**: LLM→**DSL+자가수정 validator**→엔진.
- 핵심 지표: **unsafe-optimism(비현실 목표를 가능이라 판정)** 을 A/B/C로 비교 + 파라미터 추출 수치오차(B vs C).
  → "엔진을 붙이는 효과(A→B)"와 "DSL+자가수정을 붙이는 효과(B→C)"를 분리 측정. ← 우리 주장의 핵심.

### 음성 결과(탈락) — 공백 강건성 보강
- FinToolBench(도구사용 벤치), L-PPR(출력=비중), InvestLM/SNFinLLM(도메인 백본) → 경쟁기술 아님.
- 한국어: KRW·가계 비대칭 반영 NL→재무 DSL + 자가수정은 학술적 사각지대(감성분석/요약에 머묾).

### ⚠️ 검증 플래그
- Sarkar et al.(2026): Q1/Q3/Q1-1에 반복 등장하는 핵심 대조군 → **출처 등급·정확한 주장 원문 확인 필수**
  (ResearchGate flowchart/IJIRT 계열 가능성, peer 등급 불확실).
- Aviation Financial Agent: **Medium 블로그**(비학술) → 인용 시 등급 명시.
- Hubble(arXiv 2604.09601), SmartEval: 우리 C2+C3 설계의 직접 참조(샌드박스 3검증: 보안/복잡도/의미).

### Q1-1 참고문헌(검증 대상, 핵심)
- Hubble: An LLM-Driven Agentic Framework for Safe Automated Alpha Factor Discovery — arXiv 2604.09601.
- Sarkar et al. (2026) AI-Driven Goal-Based Financial Planning (MC feasibility+recourse) — ResearchGate 376840766/400741037 계열.
- Aviation: Plan-Execute-Verify-Correct (Turkish Technology, Medium) — 비학술.
- 한국 규제: KCMI(자본시장연구원), 삼정KPMG AI in financial services.
- (전체 URL은 사용자 붙여넣기 원문 보존.)

---

## ★ Sarkar et al. 원문 검증 (PDF 정독) — deep-research 요약이 부정확함을 확인

**서지:** Patra, Sarkar, Pal, Ghosh, Datta (2025) "AI-Driven Goal Based Financial Planning
System: A Framework for Contextual Feasibility Validation," *Engineering Research* 1(1) /
Vol 02 Issue 02, Rademics Research Institute, ISSN 3048-880X, DOI 10.71443/er.ar16. (KIIT, India)

### 출처 등급: ⚠️⚠️ 약함 / predatory 의심 — **핵심 인용으로 쓰지 말 것**
- 인지도 없는 신생 저널(Vol 2), 본문 다수 비문·오타("4uildingg"), 참고문헌 40개 대부분
  주제 무관(신약개발·스마트빌딩·공급망 등) 버즈워드 패딩. peer 등급 신뢰 불가.

### 기술적 실체 (deep-research 요약과 불일치)
| 구성요소 | deep-research 주장(Q1/Q1-1) | **원문 실제** |
|---|---|---|
| C1 자연어 입력 | "소셜미디어서 NL 추출" | **없음** — 입력은 income/expense 정형 표 |
| C2 DSL | No | No (일치) |
| C3 자가수정 | No | No (일치) |
| C4 feasibility | "Yes, NL→feasibility" | feasibility 있음(MC) **but 자연어/LLM 무관** |
| C5 안전성 | "Yes" | **명시적 안전 프레이밍 없음** |
| **LLM 사용** | (암시) | **전혀 없음** (LSTM+RL+MonteCarlo) |
- feasibility: `P(G)=(1/N)Σ𝟙(W_T⁽ⁱ⁾≥G)` (식 8, 표준 MC 도달확률) / `W_{t+1}=W_t+S_t+A_t·r_t` (식 3) /
  feasibility score `F_t=σ(αW_t/G+βS_t+γR_t+δM_t)` (식 6, 단순 sigmoid).
- "결과"는 합성 12개월 표 1개의 기술적 plot 나열. **실제 feasibility 실험·베이스라인·LLM 없음.**

### 결론 (positioning 수정)
1. **deep-research AI가 Sarkar에 C1/C5를 과잉 귀속(환각).** → Q1·Q1-1 출력은 부분 신뢰불가,
   **모든 인용은 원문 확인 후에만 사용**.
2. 우리 공백은 더 깨끗(신뢰할 NL+LLM+DSL+feasibility 통합 시스템 부재) — 단 **Sarkar는 핵심
   선행연구로 인용 금지**. 기껏해야 "비-LLM Monte-Carlo feasibility의 약한 예"로만 각주 가능.
3. **B-arm 베이스라인(LLM→엔진 직결)은 우리가 정의하는 ablation**이지 'Sarkar식'이 아님.
4. **신뢰 앵커 교체**: 도달확률=Das/Ostrov/Markowitz, 다기간=Lee(MSGP 2020 / robust 2022 /
   postponement 2024), NL→DSL+자가수정=Hubble(arXiv 2604.09601, **원문 검증 필요**),
   autoformulation=Astorga ICML 2025, grammar prompting=NeurIPS 2023.

### 교훈
- deep-research 출력 ≠ 검증된 사실. **핵심 인용(특히 Hubble, autoformulation, Das, Lee 논문)은
  원문 PDF/초록을 직접 확인**한 뒤 보고서에 넣는다. Sarkar처럼 과잉귀속·약한출처를 거를 것.

---

## ★ 핵심 앵커 원문 검증 로그 (Claude 직접 웹 확인, 2026-06)

Sarkar와 달리 아래 4개는 **실재 + deep-research 설명 정확** 확인. 보고서 인용 가능(등급 표기).

| 앵커 | 서지(검증됨) | 역할 | 등급/주의 |
|---|---|---|---|
| **Hubble** | Shi, Yan, Cai, Lv (2026) arXiv **2604.09601** [cs.AI/cs.CE], v1 3/9, v2 4/14 | C2+C3 선례(NL→연산자DSL+AST 샌드박스+진단 피드백 반복) — **단 알파팩터용, C4≠목표feasibility** | arXiv **프리프린트**(peer-review 전), 매우 최신 |
| **Lee MSGP** | W.C.Kim, D.Kwon, **Y.Lee(UNIST)**, J.H.Kim, C.Lin (2020) *Quantitative Finance* 20(3):515–526, DOI 10.1080/14697688.2019.1662079 | 다기간 GBI(LP·우선순위), 직관적 입력만으로 최적계획 | peer-reviewed, **지도교수 저자** |
| **Lee robust** | J.H.Kim, **Y.Lee**, W.C.Kim, Fabozzi (2022) *Annals of Operations Research* 313, DOI 10.1007/s10479-021-04473-7 | 다기간 robust(SOCP, uncertainty set) | peer-reviewed, **지도교수** |
| **Das/Ostrov GBWM** | Das, Ostrov, Radhakrishnan, Srivastav, "A New Approach to GBWM," *J. Investment Management* — **Harry Markowitz Best Paper 2019**; + "Dynamic Portfolio Allocation in GBWM"(2020) DP | 도달확률 정의 + DP 알고리즘(reachability 최대화) | peer-reviewed, 최상급 |
| **Autoformulation** | Astorga et al. (2025, **ICML**) arXiv 2411.01679 | NL→최적화모델(LLM+MCTS+기호 가지치기) | 이전 검색서 확인 |

**검증 요지**
- Hubble 핵심 문장(원문): "Instead of treating the LLM as an unconstrained code generator, Hubble
  restricts generation to interpretable operator trees, evaluates every candidate through a
  deterministic pipeline, and feeds back ... diagnostics to subsequent rounds." → **C2+C3 정확히 일치**.
  단 피드백이 'compiler IIS 오류 수리'보다 'validity 샌드박스 + 성능 진단'에 가까움(정확히 기술할 것).
- Lee MSGP: "requires only intuitive inputs such as size of wealth, investment amount, and
  consumption goals ... formulated as a linear program." → 우리 입력 슬롯과 직접 호응.
- Das: 위험 = 목표 미달 확률, MPT와 정합, DP로 reachability 최대화 → 우리 판정 엔진의 정통 근거.

**결론**: 우리 이론 토대(도달확률=Das, 다기간/지도교수=Lee, NL→DSL+자가수정 선례=Hubble,
NL→최적화=Autoformulation, 공분산=Ledoit-Wolf)는 **검증된 신뢰 출처 위에 섰다.** Sarkar만 강등.

---

## Q4. autoformulation + 자가수정(self-refine) 방법론 (수신) — 우리 '기여'의 직접 설계도

### 검증된 방법론 앵커 (search-confirmed; 핵심은 ReLoop·Grammar Prompting)
| 프레임 | 서지 | 기여 | 오버헤드 |
|---|---|---|---|
| **Grammar Prompting** | Wang et al., NeurIPS 2023, arXiv 2305.19234 | 최소특화문법 G[y] 예측 + **Earley 제약 디코딩**(토큰마스킹) | 매우 낮음 |
| **Autoformulation** | Astorga et al., ICML 2025, arXiv 2411.01679 | NL→모델, MCTS+DFS+기호 가지치기, P(m,c|d)=P(c|m)P(m|d) | 중~높음 |
| **SolverLLM** | arXiv 2510.16916 (NeurIPS 2025) | 수정 MCTS, 동적확장, prompt/uncertainty 역전파 | 높음 |
| **OptiRepair** | arXiv 2602.19439 | 2단계 닫힌 MDP, IIS 진단 + 도메인 oracle | 중간 |
| **ReLoop** | arXiv 2602.15983 | 행동검증(CPT/OPT), feasibility-correctness gap, silent failure | 낮~중간 |
| **ORLoopBench** | arXiv 2601.21008 | solver-in-the-loop 벤치(자가수정+행동 합리성) | — |

### 자가수정 2단계 루프 (외부 AI 종합)
- **L1 실행복구**: DSL 컴파일은 되나 solver Infeasible → **IIS(최소 충돌 제약)** 계산(Gurobi GET_IIS)
  → 정확한 경계(예: `S_t≤500,000` vs `W_11≥10,000,000`, `W_0=2,000,000`)를 구조화 프롬프트로
  SLM에 되먹임 → 파라미터 수리 제안(기간↑/저축↑/목표↓) → **최대 ~20회** 반복, Optimal까지.
- **L2 운영검증**: 재무 합리성(단기에 고위험 배제, 무차익 경계, Σw=1·w≥0, 거래비용) +
  **행동검증(ReLoop)**: CPT(제약 경계를 0근처로 섭동→목적 변화율 r)·OPT(목적 계수 ×100→비중 이동).
  임계: r<5% 누락(경고+수리), 5–30% 불확실, >30% 정상.

### 핵심 개념: feasibility-correctness gap
- **Silent failure**: 코드가 돌고 solver-feasible 해를 반환하지만 **의미가 틀림**(제약 누락 등).
  복잡 문제에선 **격차 최대 90%p**. → "돌아간다 ≠ 맞다".
- 지표 분리: **RR(Recovery Rate)** = Optimal 도달 비율 / **RRR(Rational RR)** = Optimal ∧ 합리성통과.
  RL 보상: +150(Optimal∧rational), +75(Optimal∧¬rational), −50(Infeasible).

### ★ 스코프 정합 — 우리에게 무엇이 전이되고 무엇이 과한가 (중요)
위 기법 다수는 **LLM이 최적화 모델 전체를 생성**하는 전제. 우리는 **엔진 고정 + 고정 스키마 DSL에
슬롯 채우기 + gold DSL 라벨 보유**. 따라서:

| 요소 | 우리에게? |
|---|---|
| Grammar Prompting + 제약 디코딩 | **채택**(C2). 문법적 유효성 보장, 오버헤드 낮음 |
| 구조화 error-patch + 유한 retry 루프 | **채택**(C3). 단 'IIS(QP)'가 아니라 **DSL/재무 sanity 위반**(저축>소득, 목표<현재, 슬롯누락)을 되먹임 |
| IIS(Gurobi)·MCTS·생성 solver 코드 | **과함** — 우린 모델을 생성하지 않음(엔진 고정). 불필요 |
| CPT/OPT 행동검증 | **대체로 불필요** — gold DSL이 있어 **correctness를 직접 측정**(슬롯정확도/EM). 행동검증은 라벨 없을 때용 |
| RR vs RRR 지표 분리 | **채택(변형)**: RR=유효 DSL 비율 / "RRR"=**의미정합(슬롯이 정답과 일치)** 비율. 둘을 분리 보고 |
| feasibility-correctness gap 서사 | **채택** — "validator 통과 ≠ 정확". 우리 안전성 주장(과낙관 차단)과 직접 연결 |

→ **결론**: 우리 자가수정 루프 = **Grammar Prompting(C2) + 결정론적 validator(문법·타입·재무 sanity)
→ 구조화 오류 되먹임 → SLM 재생성(유한 retry) → 재검증**. 평가는 **유효율 vs 정답일치율(EM/슬롯)** 분리.
gold 라벨 덕에 ReLoop식 행동검증·IIS·MCTS는 불필요(보고서 Related Work에서 "왜 단순화 가능한가"로 언급).

### Q4 참고문헌(검증 상태)
- Grammar Prompting: arXiv 2305.19234 (NeurIPS 2023) — ✅ 실재 확인(이전 검색).
- Autoformulation: arXiv 2411.01679 (ICML 2025) — ✅.
- SolverLLM 2510.16916 / OptiRepair 2602.19439 / ReLoop 2602.15983 / ORLoopBench 2601.21008
  — search-confirmed 다중 히트, **최종 인용 전 초록 1차 확인 권장**(2차 방법론 참조).

---

## Q5. 평가지표 + 한국어 파싱 + 안전성 + 벤치마크 (수신) — 스코프 필터링해 채택

### ★ 새로 유용 — 채택
1. **한국어 금액/시점 정규화 (C2 전처리)**
   - 난점: 만/억 접미사, 공백 변이("삼천오백만원" vs "3500만원" vs "2500 만원"), `원`·`50000원`의 subword 분절.
   - 전략: **eKoNLPy**(경제·금융 특화 형태소 사전) + **규칙기반 정규식 전처리** → KRW 정수로 표준화.
   - → 우리 `nl2dsl`/`won_format`을 **한국어 수사 정규화기**로 강화(현행 정규식 폴백의 약점 보완).
2. **자가수정 루프 안정화 (CyberCorrect, arXiv 2605.17305)**
   - 닫힌 제어로 보고: **Convergence/Overshoot/Oscillation Rate**, **rollback 버퍼**(최저오류 상태 복원),
     **하드 상한 T_max=3**(진동 종료 보장).
   - → 우리 루프에 채택: 유한 retry(예: 3회) + rollback + (선택) 루프 안정성 진단 지표.
3. **한국어 금융 벤치마크**(실재): **Won**(arXiv 2503.17963, 8만), **KFinEval-Pilot**(2504.13216, 1천+).
   - ⚠️ **목표-feasibility/DSL 과제가 아님** → 우리 자체 데이터 필요 재확인. 용도: 기반 SLM의
     한국어 금융 이해 sanity-check, 그리고 "한국 금융 NLP는 있으나 우리 과제는 없다" 근거.

### 확인 — 기존 선택과 정합 (Q4와 일치)
- 지표: **EM**(엄격, false negative) / **EX**(=우리 판정일치, 단 spurious match 주의) /
  **문법유효성**(AST/Tree-Sitter) / **AST 구조유사도**(SQLStructEval).
- 확률성: 다중 시드 + CI(이미 하니스 보유), Self-Consistency/CISC(다수결, 신뢰가중).

### 과함 — 우리 설정(엔진 고정 + gold 라벨)에선 불필요
| 항목 | 판단 |
|---|---|
| 환각지표(EigenScore/INSIDE, NLI, perplexity) | **불필요** — gold 있으면 **unsafe-optimism 직접 측정**이 더 정확. 이들은 라벨 없을 때용 |
| **HJB 연속시간 엔진**(Q5 재제시, *A Continuous Time Framework for Sequential GBWM*, Mgmt Sci) | **과함/충돌** — Q2 권고(backward DP)와 배치. 단기·소액엔 DP가 정확·안전·저비용. **구현 안 함**, Related Work의 'full 버전'으로만 언급 |
| Won/KFinEval로 본 과제 평가 | 부적합(과제 불일치) — 자체 데이터로 |

### ⚠️ 엔진 노선 충돌 정리 (확정 필요 항목으로 승격)
- Q2: **backward DP on wealth grid**(적립 포함, 도달확률, 안전) ← **채택 권고**.
- Q3: 단일기간 MVO `μ_req` + CMA μ + LW Σ ← **입력/스크리닝 보조**.
- Q5: 연속시간 **HJB** 다목표 GBWM ← **과함, 미구현**(Related Work 언급용).
- **결정 방향**: 환경 = "CMA μ + Ledoit-Wolf Σ로 자산모형 → **backward DP로 도달확률 P(W_T≥G)** →
  임계(0.85/0.90 확정대기)로 3분류 + recourse(H*/F*/T*)". HJB·MC·MVO-단일기간은 보조/언급만.

### Q5 참고문헌(검증 상태)
- eKoNLPy (Korean econ/finance NLP) — 실재(잘 알려짐).
- Won: arXiv 2503.17963 / KFinEval-Pilot: arXiv 2504.13216 — HF·arXiv 히트, ✅ 실재 추정(인용 전 확인).
- CyberCorrect: arXiv 2605.17305 / INSIDE EigenScore / CISC — 방법론 참조, 최종 인용 전 확인.
- 엔진(full): "A Continuous Time Framework for Sequential GBWM," *Management Science* — 언급용.

---

## Q6. Threats to Validity (수신) — 보고서 한계/검증 섹션의 토대

### 우리에게 중요 — 채택 / 강점으로 서술
1. **LLM 비결정성**: T=0 greedy라도 GPU 부동소수점 비결합성 `(a+b)+c≠a+(b+c)`로 토큰 선택이 뒤집힘.
   → 완화: 모델버전 고정·T=0·top_p=1·**시드 고정**·결정론 플래그. 그래도 잔존 → **다중시드+부트스트랩 CI**
   로 보고(이미 하니스 보유). = 우리 통계 접근 정당화.
2. **순환평가 회피 = 구조적 강점**: 생성·평가에 같은 LLM 계열 쓰면 상관오류로 점수 부풀림.
   우리는 **gold DSL 라벨 + 결정론적 엔진**으로 평가(LLM-as-judge 미사용), 자가수정 검증자도
   결정론적 validator → 상관오류 원천 차단. **보고서에서 명시적 강점으로 강조.**
3. **합성데이터 현실성 = 우리 최대 한계(정직하게)**: 템플릿 생성은 실사용자의 모호·지저분함을
   못 담아 "evaluation blindness". → 완화: adversarial 셋(보유)+템플릿 다양성+가능하면 실제 한국어
   발화 시드 소량. **한계 섹션에 정직히 기술.**
4. **한국어 전처리(C2)**: 형태소 분석(Mecab-ko/KoNLPy) + 만/억 스케일 정규화(자릿수 환각 방지) +
   차용어 화용 구분(할인/세일/디씨). → `won_format`/`nl2dsl` 강화.

### 과함 — 우리 설정엔 불필요
- FinCAD(logit 빼기), CUSUM(반복루프 종료), EigenScore/INSIDE, 3계층 메모리, PR-CoT, JURY-RL,
  In-Writing 하이브리드 디코딩(있으면 좋지만 필수 아님). 모두 더 큰 시스템용.
- **GCD 엔진**(XGrammar/llguidance/Outlines): 채택은 선택. transformers만으로도 제약디코딩 가능;
  여유 시 XGrammar(<2ms) 고려. 기록만.

### Look-ahead bias = **대체로 비해당** (명시)
- LLM이 시장 수익률을 예측·백테스트하지 않음(번역만 담당). 엔진은 **고정 CMA + 과거 공분산** 사용.
  → 데이터 스누핑/파라메트릭 look-ahead 위협 낮음. 보고서에 "왜 비해당인지" 1문단.

### MVO 관련 (Q3 재확인, 좋은 인용)
- **Chopra & Ziemba (1993)**: 기대수익 추정오차가 공분산 오차보다 **10~20배** 더 치명 →
  **CMA(보수적 μ) + Ledoit-Wolf(Σ)** 선택의 근거(고전·실재 인용).
- 거래비용 무시 시 OOS 가치 ~49% 침식, 희소성 K≤3 → 우리 3자산이 이미 충족(거래비용은
  적립·바이앤홀드라 경미 → 가정/한계로 명시).

### ★ 새 항목 — 결정 필요: 한국 청년정책 금융상품 통합
- Q6 엔진부 제안: **청년도약계좌(~6%)·청년주택드림청약통장·청년미래적금**을 무위험 보장 현금흐름으로
  보고 `G_net = G − Σ FV_T(policy_i)`로 목표 차감 → 위험 대폭↓, "한국 청년" 프레이밍·현실성 강력.
- ⚠️ 환경 확장(기여 아님), 자격필터(나이·소득) 필요. **채택 여부 결정**(범위 vs 현실성).
- (수치는 정책별 변동 → 보고서 작성 시점 공식 출처 확인 필요. 예적금 자산을 이 상품으로 구체화 가능.)

### Q6 참고문헌(검증 상태)
- Chopra & Ziemba (1993) — 고전, ✅. eKoNLPy/Mecab-ko — 실재.
- Look-ahead: "Summoning the Oracle..."(arXiv 2605.24564, FinCAD) — 참조.
- 비결정성: vLLM/SGLang deterministic inference 문서 — 엔지니어링 참조.
- 청년정책상품: 정부/은행 공식 페이지(서민금융진흥원 등) — 인용 전 현행 수치 확인.

---

## ✅ 연구 단계 종료 — Q1·Q1-1·Q2·Q3·Q4·Q5·Q6 + 핵심앵커 검증 완료
다음: 이 검증된 토대 위에서 **(1) 환경 최종 확정 결정사항 합의 → (2) 전체 실행계획 수립**.
미결 결정(합의 필요): ① 도달확률 임계 0.85 vs 0.90, ② CMA 출처(국내/글로벌), ③ 예금=무위험 vs
별도자산, ④ **청년정책상품 통합 여부**, ⑤ 자가수정 retry 횟수/검증 범위, ⑥ 2주 내 구현 스코프.
