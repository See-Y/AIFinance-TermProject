# Financial-Plan DSL v3 — 설계 문서 (임베디드 파이썬 DSL, 시간축 현금흐름)

> 상태: **설계 확정용 초안 v3.1.** v2(정규식 + 평평한 키워드 줄)를 폐기하고
> **제약된 파이썬 임베디드 DSL(파싱하되 실행하지 않음)**로 교체한다.
> v3.1 변경: **시간축 현금흐름 모델**·**청년상품 분리 설계**·**fuzzy 진단(did-you-mean)**·**스트레스 테스트** 추가.

---

## 0. 한 줄 결정

DSL은 **"우선순위 다목표 자산배분 OR 문제 + 시간축 현금흐름"의 인스턴스를 기술하는 모델링 언어**다.
표면은 파이썬처럼 보이는 선언적 호출(`Plan(...)`, `Goal(...)`, `Contribution(...)`)이고,
**`ast` 파싱 + 노드 allowlist 검증 + 시맨틱 검사**를 거쳐 typed IR로 낮춘 뒤,
**lowering 패스가 월별 현금흐름 벡터로 전개**해 결정론 DP 엔진에 넣는다.
LLM 출력은 **절대 실행하지 않는다**(안전 경계). 컴파일러의 1차 임무는 문법 통과가 아니라
**정밀 진단(어디·왜·어떻게 + did-you-mean)으로 자기수정 루프를 실효화**하는 것.

---

## 1. 동기 — 왜 v2는 약했나

v2의 두 결정적 약점:
1. **시간축 부재** — `contrib`가 스칼라 하나. "매달 120만, 9월부터 170만, 3월 보너스 500만,
   월세 60만, 12개월 뒤 학자금 300만 상환" 같은 *시점이 다른 다중 현금흐름*을 못 담는다.
2. **표현력 빈약** — 4문장(GOAL/WEALTH/RISK/EXPENSE). 청년상품·소득·제약·일회성유입을 못 담아
   youth 기능이 휴면. 연산자·합성·타입 없는 평평한 레코드 = 사실상 JSON.

재정의: 이건 **시간축 위의 현금흐름 기반 OR 문제**다. 결정변수 = 시점별 자금배정,
목적 = 우선순위 가중 도달확률 최대화, 제약 = **시점별 현금흐름·유동성잠금**·위험예산·소득.
비교 대상: 대수적 모델링 언어(AMPL/Pyomo) + **이산사건 현금흐름 모델** + NL→최적화(Autoformulation).

---

## 2. 설계 원칙

1. **안전 thesis 보존** — LLM 생성물은 *파싱·검증*만, *실행 안 함*. (Hubble: 연산자트리 + AST 샌드박스.)
2. **표현력 = 엔진 모델** — DSL이 표현 가능한 것 = 엔진이 풀 수 있는 것. 더 유연하면 의미오류만 는다.
3. **시간축은 lowering에** — DSL은 *시점이 찍힌 이벤트*를 선언하고(루프 없음), 컴파일러가 월별
   벡터로 전개한다. 시간 처리 로직을 사용자 코드에 두지 않는다(안전·검증가능).
4. **사용자 선택 vs 상품 메커니즘 분리** — DSL은 사용자의 *선택·사실*만, 상품 규칙은 카탈로그.
5. **진단 우선(compiler-as-teacher)** — 실패 시 구조화 진단 + **did-you-mean(fuzzy) + 시그니처(--help)**.
6. **결정론** — 모든 수치 판단은 엔진(결정론 DP). 불확실성은 *오직 자산수익률*로만.

---

## 3. 선행연구 근거 (조사)

- **Grammar-Constrained Decoding**(Outlines→XGrammar, llama.cpp GBNF): 토큰단위 마스킹으로 문법위반 0.
- **PICARD**(EMNLP 2021, text-to-SQL): 증분 파싱으로 디코딩 제약; validity vs execution 분리.
- **Grammar Prompting**(Wang, NeurIPS 2023): 최소 BNF 예측 + Earley 제약(인용 앵커).
- **Hubble**(2026): 연산자트리 DSL + **AST 샌드박스 검증 + 진단 피드백 루프** — 직접 모델.
- **Autoformulation**(Astorga, ICML 2025): NL→최적화모델 — DSL을 "문제 모델링"으로 보는 근거.
- **컴파일러 정석**: 렉서→파서(AST)→시맨틱→IR→**lowering(백엔드)**. "돈다 ≠ 의미가 맞다".

---

## 4. 언어 표면(surface) — 노드 스펙

LLM은 최상위 `Plan(...)` 하나를 생성. 인자는 키워드 전용(슬롯 명확 → 진단 쉬움).

```python
Plan(
    profile     = Profile(age=28, income=3_500_000),         # 선택(청년자격·소득제약용)
    wealth      = Wealth(start=8_000_000),                   # 현재 보유 유동자금
    flows       = [                                          # ← 시간축 현금흐름 이벤트
        Contribution(1_200_000, start="+0m", end="+9m"),
        Contribution(1_700_000, start="+9m"),               # 승급 후
        Inflow("bonus", 5_000_000, at="+3m"),
        RecurringExpense("rent", 600_000, start="+0m"),
        Expense("loan", 3_000_000, due="+12m"),
    ],
    accounts    = [ Account("housing", monthly=500_000, start="-12m", tier="일반") ],
    goals       = [ Goal("europe", target=6_000_000,  horizon=6,  priority=2),
                    Goal("jeonse", target=50_000_000, horizon=24, priority=1, flexible=True) ],
    risk        = "low",
    constraints = [ NoStock() ],
)
```

### 노드 시그니처·타입·범위

| 노드 | 시그니처 | 의미 |
|---|---|---|
| `Plan` | `Plan(wealth, goals, profile=None, flows=[], accounts=[], risk="mid", constraints=[])` | 최상위. wealth·goals 필수, goals≥1 |
| `Profile` | `Profile(age, income=None, household_pct=None)` | 청년자격·소득제약 입력 |
| `Wealth` | `Wealth(start)` | 현재 보유 유동자금(Money≥0) |
| `Goal` | `Goal(label, target, horizon, priority, flexible=False)` | Money>0; Months 1–120; Priority≥1 유일 |
| `Contribution` | `Contribution(amount, start="+0m", end=None)` | 구간 정기적립(end=None→마지막 목표까지) |
| `Inflow` | `Inflow(label, amount, at)` | 일회성 유입(보너스·증여) |
| `Expense` | `Expense(label, amount, due)` | 일회성 지출 |
| `RecurringExpense` | `RecurringExpense(label, amount, start, end=None)` | 반복 지출(월세) |
| `Account` | `Account(product, monthly, start="+0m", tier="일반")` | 청년상품 가입(적립→잠금→만기수령) |
| `MaxVol`/`NoStock`/`LiquidOnly` | `MaxVol(pct)`/`NoStock()`/`LiquidOnly()` | 투자 제약 |

### 리터럴 / 시점(Time) / 허용 식

- **Money**: `8_000_000` 또는 상수산술 `2*1_200_000`; 단위 헬퍼 `만(800)`,`억(1)` 허용 호출.
- **Time(시점)**: `"+Nm"`(현재 기준 N개월 후), `"-Nm"`(과거; 이미 진행 중인 계좌), ISO `"2027-06-01"`.
  → lowering이 정수 월 인덱스로 정규화. 과거 시점은 계좌 경과개월 계산에만 사용.
- **이름참조**: `salary = 3_500_000` 후 `Contribution(2*salary, ...)` 가능(상수환경 평가).
- 금지: 함수정의·임포트·속성호출·첨자대입·루프·람다 — 전부 allowlist 밖.

---

## 5. 타입 시스템

| 타입 | 정의 | 검증 |
|---|---|---|
| `Money` | KRW 정수 ≥0 | 음수·소수 거부 |
| `Months` | 정수 1–120 | 단기 범위 |
| `Time` | `+Nm`/`-Nm`/ISO → 정수 월 | 범위·정렬 |
| `Priority` | 정수 ≥1, 목표 간 유일 | 중복 검출 |
| `Tier`/`Risk`/`Product` | enum (일반·우대 / low·mid·high / future·leap·housing) | 카탈로그 일치 |

---

## 6. 컴파일러 아키텍처 — 4 패스 (+ lowering)

```
LLM 출력(파이썬 소스 문자열)
  └─[P1 구문]   ast.parse        ──SyntaxError──▶ 진단(줄·열) → 자기수정
  └─[P2 allowlist] AST 워크       ──비허용 노드──▶ 진단(+did-you-mean) → 자기수정   ★비실행 안전경계
  └─[P3 시맨틱]  AST→typed IR      ──타입/범위/정합 위반──▶ 진단 → 자기수정
  └─[P4 lowering] IR→월별 현금흐름 ──시점 충돌/음수예산──▶ 진단 → 자기수정
  └─(통과) (월별 contrib 리스트 + outflows dict + goals) ─▶ 엔진(결정론 DP)
```

- **P1**: `ast.parse`. 정규식 파서 완전 폐기. SyntaxError를 구조화 진단으로.
- **P2 (안전 핵심, exec 안 함)**: 화이트리스트 노드만 통과(§6.1). 미허용은 거부 + **fuzzy 제안**.
- **P3**: 허용 Call을 dataclass IR로 빌드(해석이지 실행 아님) → 타입·범위·상호참조·모순 검사.
- **P4 lowering**: 시점 이벤트를 **월별 순현금흐름 벡터 + 계좌 잠금/만기 인플로우**로 전개(§9).

### 6.1 AST allowlist (거부 우선)

| 허용 | 거부(→`DISALLOWED_NODE`) |
|---|---|
| `Module/Expression/Expr`, `Assign`(이름=상수식) | `Import`, `Attribute`, `Lambda`, `comprehension`, `Subscript`, `While/For/If` |
| `Call`(func∈허용 생성자명), `keyword` | 허용목록 밖 `Call`(`open`,`eval`,`exec`…) |
| `Name`(상수참조), `Constant`(int/str/bool) | f-string·포맷·연쇄 비교 등 |
| `List`/`Tuple`, `BinOp(+,-,*)`, `UnaryOp(-)` | `Div`/`Pow`/`Mod` 등(불필요·위험) |

---

## 7. 진단(Diagnostic) 설계 — 자기수정의 핵심

```python
Diagnostic(
    code="UNKNOWN_CALL", severity="error", loc=Loc(line=6, col=18),
    target="flows[0]", message="'Acount'는 정의되지 않은 노드",
    suggestions=["Account"],                       # ← fuzzy did-you-mean
    signature='Account(product, monthly, start="+0m", tier="일반")',  # ← --help
    fix="가장 가까운 'Account'로 정정하고 시그니처를 따르세요",
)
```

### 7.1 did-you-mean (fuzzy) — `--help`식 유도

- 미정의 생성자명: `difflib.get_close_matches(name, VALID_NODES, n=2, cutoff=0.6)` →
  `'Acount' → 'Account'`, `'Addition' → 'Account'?` 등 가장 가까운 후보 제시.
- 미정의 키워드 인자: `get_close_matches(kw, node.params)` → `'horizen' → 'horizon'`.
- 어떤 노드 오용이든 **그 노드의 시그니처를 함께 반환**(컴파일러판 `--help`).
- 효과: LLM이 "있을 법한 함수"를 환각해도 정확한 이름·형태로 빠르게 수렴.

### 7.2 진단 코드 표(초안)

| code | 패스 | 트리거 | fix |
|---|---|---|---|
| `SYNTAX` | P1 | ast.parse 실패 | 줄·열 구문 수정 |
| `DISALLOWED_NODE` | P2 | allowlist 밖 노드 | 허용 노드/리터럴만 |
| `UNKNOWN_CALL` | P2 | 미정의 생성자 | **did-you-mean + 시그니처** |
| `UNKNOWN_KEYWORD` | P3 | 미정의 인자 | **did-you-mean(키워드)** |
| `MISSING_SLOT` | P3 | 필수 인자 누락 | 채우거나 clarify |
| `TYPE`/`RANGE` | P3 | 타입·범위 위반 | 정정 지침 |
| `DUP_PRIORITY` | P3 | 우선순위 중복 | 서로 다른 정수 |
| `CONTRIB_GT_INCOME` | P3 | 적립>소득(시점별) | contrib≤income |
| `CAP_EXCEEDED`/`INELIGIBLE` | P3 | 계좌 한도/자격 | 한도·자격 정정 |
| `TIME_CONFLICT` | P4 | end<start, 음수 예산구간 | 시점/금액 정정 |
| `CONTRADICTION` | P3 | target<start 등 | 모순 해소 |

`severity="clarify"`는 abstain(정보부족) 경로 — 추측 대신 사용자 추가질문(안전).

---

## 8. 자기수정 루프

```
generate(src) → P1→P2→P3→P4
  ├─ 통과: 월별 현금흐름 → 엔진
  └─ 실패: 진단(코드+위치+did-you-mean+시그니처)을 프롬프트에 되먹임 → 재생성
            (되돌리기 버퍼, 최대 3회. 더 나빠지면 롤백. 소진 & error 남으면 abstain)
```
- 트랙 A(현재): 생성 비제약 + P1~P4 거름망 + 강한 진단.
- 트랙 B(후속): Plan 부분집합 GBNF로 constrained decoding → P1·P2 구조적 0 위반 → 루프는 의미만.

---

## 9. 시간축 현금흐름 — lowering (핵심)

엔진(`dp.reach_probability`)은 이미 **월별 contrib 리스트 + `outflows={월:금액}`(음수=인플로우)**를 받는다.
→ 시간축 능력은 엔진에 이미 존재. lowering이 이벤트를 이 형태로 전개한다.

### 9.1 전개 규칙

| DSL 이벤트 | 월별 효과 |
|---|---|
| `Contribution(a, start, end)` | t∈[start,end) 동안 contrib[t] += a |
| `Inflow(_, a, at)` | outflows[at] += −a (유입) |
| `Expense(_, a, due)` | outflows[due] += +a |
| `RecurringExpense(a, start, end)` | t∈[start,end) 동안 outflows[t] += a |
| `Account(p, m, start, tier)` | 적립기간 t∈[start, start+mat) 동안 contrib[t] −= m (유동자금에서 계좌로 잠금); 만기 t=start+mat에 outflows[t] += −matured_value(카탈로그 해석) |

→ 산출: `contrib[0..T-1]`, `outflows{}`, `goals`(우선순위·기한). 엔진 코어 **거의 불변**(income·constraints 수용부만 소폭 확장).

### 9.2 청년상품 = 시간축의 한 사례 (Q1·Q2 통합)

DSL은 `Account("housing", monthly, start, tier)` + `Profile`만 담는다. 만기·매칭·잠금·수령액은
**엔진이 `youth.PRODUCTS`에서 해석**. `start="-12m"`면 24개월 만기는 **+12m 도래** →
그 인플로우는 **+24m 목표엔 기여, +6m 목표엔 잠겨 못 씀**. = 본 프로젝트의 유동성 논지 그 자체.

---

## 10. DSL → 엔진 IR 매핑 (하위호환 + 확장)

| DSL | 엔진 IR |
|---|---|
| `Goal(...)` | `goals:[{label,target,horizon_months,priority,flexible}]` |
| `Wealth(start)` | `wealth.start` |
| `Contribution/Inflow/Expense/RecurringExpense` | lowering → `contrib[]` + `outflows{}` |
| `Account(...)` | `youth={monthly,tier,product,start}` → 잠금/만기 인플로우 (휴면 해제) |
| `Profile(income)` | `income`(contrib≤income 검증) |
| `MaxVol/NoStock/LiquidOnly` | `constraints[]`(위험예산·자산필터) |

`lower.py`가 담당. 엔진은 이미 월별 흐름을 소비하므로 변경 최소.

---

## 11. LLM 교육 전략

- **시스템 프롬프트 = 타입 스텁**: 노드 시그니처(독스트링 포함) 그대로. 파이썬 시그니처가 곧 문법.
- **few-shot 3개**: 단일목표 / 복합(시간축+청약) / 정보부족(abstain).
- **금지 명시**: 정의된 생성자·리터럴만; 임포트·임의함수·실행문 금지.
- 작은 SLM 이점: 파이썬 분포에 강함 → EBNF 키워드보다 이 형태를 안정 생성.

---

## 12. 평가 영향

- DSL 유효율: 트랙 A=P1·P2 통과율, 트랙 B=구조적 100% → 지표 의미 변화.
- 핵심 지표 이동: **RRR(유효∧의미정합)·EX(판정일치)**가 본질. EM은 정규화 후 비교.
- validity vs execution 분리 보고(text-to-SQL 관행).

---

## 13. 마이그레이션 계획

1. **gold 변환기** `migrate_gold.py`: 기존 text `gold_dsl` → `Plan(...)` 소스(의미동일 1:1).
2. **엔진 IR 동결**: lower가 v2와 동일 핵심 dict 산출 → 엔진·테스트 영향 최소.
3. **점진 교체**: v3 모듈 추가 + 러너 `--dsl v3` 스위치로 A/B 동등비교.
4. 캘리브레이션 relabel과 독립(병행 가능).

---

## 14. 구현 모듈 계획 (다음 단계, 이번엔 미구현)

```
code/v3/
  nodes.py        # Plan/Goal/Contribution/Account/... dataclass + 시그니처(=프롬프트 소스)
  parse_ast.py    # P1 ast.parse + SyntaxError 진단
  allowlist.py    # P2 AST 화이트리스트 + DISALLOWED 진단
  semantic.py     # P3 타입/범위/상호참조 → typed IR
  lower.py        # P4 시점 이벤트 → 월별 contrib[]+outflows{} ; IR→엔진 dict
  diagnostics.py  # Diagnostic + 코드표 + difflib did-you-mean + 시그니처(--help)
  prompt.py       # 시스템 프롬프트(시그니처) + few-shot + 진단 되먹임 포맷
  migrate_gold.py # text gold_dsl → Plan(...) 변환
tests/test_v3_*.py
```

---

## 15. 한계 / 표현력 경계 (정직한 범위)

표현 **가능**: 결정론적·무조건·시점부 현금흐름(구간적립·일회유입·반복지출·계좌잠금/만기), 다목표·우선순위.

표현 **불가(의도적 — 엔진도 안 풂)**:
- 조건부 흐름("보너스 나오면 그때 더 저축") — 시나리오 분기.
- 확률적 사건(실직·이직 확률).
- 목표 간 조건의존(전세가 궤도에 오르면 여행) — priority/flexible로 부분 근사만.
- 월 미만(intra-month) 정밀도.

불확실성은 **오직 자산수익률(DP)**로만 들어온다. 이 경계는 "**DSL 표현력 = 엔진 모델**" 원칙의
직접 귀결이며, 보고서에 한계로 명시한다.

---

## 16. 부록 — 복잡 입력 스트레스 테스트 (트레이스)

입력: "통장 800만, 매달 120만 저축. 9월 보너스 500만, 내년 3월부터 월 170만. 청약 매달 50만(작년부터).
6개월 뒤 여행 600만, 2년 뒤 전세 5천만(전세 우선). 12개월 뒤 학자금 300만 상환, 월세 60만. 주식 무서움."

→ §4의 `Plan(...)`. lowering 결과(월별 순유동현금흐름 요지):

| 월 t | 구성 | 순유동 |
|---|---|---|
| 0–2 | +120(적립) −60(월세) −50(청약잠금) | **+10만** |
| 3 | 위 + **+500(보너스)** | **+510만** |
| 4–8 | 0–2와 동일 | +10만 |
| 9–11 | +170(승급) −60 −50 | +60만 |
| 12 | +170 −60 + **+1,230(청약만기)** **−300(학자금)** | **+1,040만** |
| 13–23 | +170 −60 | +110만 |

목표: europe(t6,600만,우선2), jeonse(t24,5,000만,우선1·flexible).
- 청약만기 인플로우(t12)는 **jeonse(t24)엔 기여, europe(t6)엔 잠겨 못 씀** → 정확한 유동성 진단.
- 순차 GBWM: 우선순위 높은 jeonse 충당을 먼저 예약, europe는 t6까지 유동자금으로.

결론: 강화된 v3는 시점이 다른 다중 현금흐름·계좌잠금·다목표를 **전부 표현·전개**한다.
표현 못 하는 것은 §15의 경계(=엔진 경계)와 일치한다.
