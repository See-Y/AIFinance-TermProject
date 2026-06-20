# GBWM 정식화 & autoformulation — 기술 레퍼런스 + 형식 결정

> 딥리서치(2026 GBWM/autoformulation 종합) 정리 + 본 프로젝트의 형식 결정.
> ★ 수식은 2차 종합이므로 보고서 전 1차 출처로 재확인: srdas.github.io(MultWealthGoals.pdf, DP_Paper.pdf,
> DasRoss_GBWMOptions), Kim QF2023 슬라이드(statslab.cam.ac.uk/~mrt31/QF2023/Kim.pdf), Kim·Kwon·Lee QF 20(3) 2020.

## A. 두 GBWM 결정론 정식화

### A1. Das–Ostrov 동적계획(DP) — **채택**
- 구조: 이산시간 MDP, 1D wealth 격자 W_i(t) 위 후향귀납. 목적 = P(W_T ≥ G) 최대화(효용 아님).
- 결정변수: 시점·노드마다 (i) 외생 포트폴리오 라이브러리 {(μ_k,σ_k)}에서 포트폴리오 k_t, (ii) 목표 취/버림 이진 d_{m,t}.
- 가치함수(다목표, 중요도 w_m·비용 C_m):
  V(W_i(t)) = max_{k,d} { Σ_m w_m d_{m,t} + Σ_j p(W_j(t+1)|W_i(t),k,d) V(W_j(t+1)) }
  경계: V(W_i(T)) = 1 if W_i(T)≥G else 0. (전이확률 = 로그정규 수익을 격자에 적분.)
- 현금흐름: W_i^+(t) = W_i(t) + I_t(적립) − E_t(고정지출) − Σ_m d_{m,t} C_m(목표지출).
- 유동성 잠금(L_t): 유동자금 비음 제약 W_i(t)+I_t−E_t−L_t ≥ Σ d_{m,t}C_m → 부족 시 저우선 목표 d=0 강제.
- 복잡도: 시간 T·격자 i_max에 ~2차. 입력: 포트폴리오 (μ_k,σ_k²), 목표 (비용·시점·중요도).

### A2. Kim–Lee 다단계 확률 목표계획(MSGP/LP) — 미채택(참고)
- 구조: 시나리오트리 노드 n∈N(부모 a(n), 확률 p_n) 위 다단계 LP.
- 결정변수: 자산배분액 x_{j,n}, 목표충당 y_{g,n}, 미달편차 d^-_{g,n}.
- 우선순위: **preemptive lexicographic** — 우선순위 k별로 min Σ p_n d^-_{k,n} 을 순차로, 상위순위 보존
  제약 Σ p_n d^-_{r,n} ≤ z_r* + ε_r (r<k).
- 현금흐름: W_n = Σ_j x_{j,a(n)}(1+R_{j,n}) + I_n − E_n − Σ_g y_{g,n}; 재투자 Σ_j x_{j,n}=W_n, x≥0.
- 잠금자산 L: x_{L,n} ≥ x_{L,a(n)}(1+R_{L,n}) (만기 전 청산 금지). 차원폭발 → robust(불확실성집합) 변형.
- 미채택 이유: 시나리오트리·비예측 제약을 LLM이 형식화하기 취약 + 계산부담 + 출력이 덜 직관적.

## B. autoformulation 표현 패러다임

- (a) **대수모델 코드 직접생성**(Pyomo/CVXPY/AMPL): 표현력↑, 그러나 구문·인덱싱·미선언 오류 잦음.
- (b) **중간표현(IR)/DSL 스키마**: LLM=정보추출기 → 구조화 스키마(JSON/DSL) → 결정론 컴파일러가 솔버코드. 파싱/실행 분리로 신뢰↑. **← 채택.**
- (c) **실행코드 직접생성**: 자족 스크립트, 그러나 사소한 코딩오류로 솔버 전에 크래시.

### SOTA 프레임워크(검증·자가수정)
- **NL4Opt**: NER 엔티티 → logical form(중간표현) → LP 컴파일. (= 스키마 계열, LLM이 코드 안 씀.)
- **OptiMind**(MS, 20B 로컬): 문제클래스별 오류방지 힌트 + 솔버피드백 다회루프 + 다수결 self-consistency.
- **OptiMUS**: 멀티에이전트(Formulator/Programmer/Evaluator) + connection graph + 단위·차원 self-reflection; 저신뢰 시 사람에게 명확화 질문.
- **MCTS Autoformulator(Astorga, ICML25)**: 형식화 공간 MCTS + **SMT로 동치성 가지치기**.

## C. 본 프로젝트 형식 결정 (확정)

1. **GBWM = Das–Ostrov DP** (현 `code/v2/engine.py` 유지). 직관적 확률·고정 포트폴리오 라이브러리·**LLM 비취약**·고속.
2. **autoformulation = 스키마-IR(도메인 DSL) + 슬롯필링/명확화** (현 `code/v3` 유지). paradigm (b).
3. **정직 주의**: LLM은 모델을 *합성*하지 않고 **고정 GBWM-DP 스키마를 채운다**(파라메트릭/의미파싱 autoformulation).
   자가수정 = OptiMind/OptiMUS식 *검증→피드백* 계열을 스키마 단계에 적용.
4. **신규성 확인**: autoformulation 벤치마크(IndustryOR·NLP4LP 등)는 OR 문제뿐, GBWM-DP/다기간 재무계획 부재 →
   retail GBWM-DP 타겟 autoformulation은 빈칸(맞춤설계 필요).
