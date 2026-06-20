# Financial-Plan DSL v3 — 설계 문서 (임베디드 파이썬 DSL)

> 상태: **설계 확정용 초안.** 구현 전 합의 문서. v2(정규식 + 키워드 줄)를 폐기하고
> **제약된 파이썬 임베디드 DSL(파싱하되 실행하지 않음)**로 교체한다.

---

## 0. 한 줄 결정

DSL은 **"우선순위 다목표 자산배분 OR 문제"의 인스턴스를 기술하는 모델링 언어**다.
표면 문법은 **파이썬처럼 보이는 선언적 호출**(`Goal(...)`, `Account(...)`)로 두고,
**`ast`로 진짜 파싱 + 노드 allowlist 검증 + 시맨틱 검사**를 거쳐 typed IR로 낮춘다.
LLM이 만든 코드는 **절대 실행하지 않는다**(안전 경계). validator의 1차 임무는
문법 통과가 아니라 **"어디가·왜 틀렸고·어떻게 고치라"는 정밀 진단을 자기수정 루프에 주는 것**이다.

---

## 1. 동기 — 왜 v2는 DSL이 아니었나

v2는 (a) 문법이 프롬프트 주석으로만 존재, (b) 파서가 정규식 줄 추출(`extract_dsl`),
(c) 연산자·합성·타입이 없는 평평한 키워드 레코드 = **사실상 JSON을 텍스트로 쓴 것**,
(d) 생성이 비제약이라 self-correct로 사후 땜질. 표현력도 4문장(GOAL/WEALTH/RISK/EXPENSE)뿐이라
청년정책·소득·제약·목표 간 관계를 담지 못했다(→ youth 기능이 휴면).

핵심 재정의: **이건 간이 OR 모델링이다.** 결정변수 = 시점별 자금배정, 목적 = 우선순위 가중
도달확률 최대화, 제약 = 현금흐름·유동성잠금·위험예산·소득. 따라서 우리 DSL의 비교 대상은
**대수적 모델링 언어**(AMPL·Pyomo·CVXPY·MiniZinc)와 **NL→최적화모델(Autoformulation)**이다.

---

## 2. 설계 원칙

1. **안전 thesis 보존** — LLM을 무제약 코드생성기로 두지 않는다. 생성물은 *파싱·검증*만 하고
   *실행하지 않는다*. (Hubble의 "연산자트리 DSL + AST 샌드박스"와 동일 철학.)
2. **표현력 = 엔진 모델** — DSL이 표현할 수 있는 것은 엔진이 풀 수 있는 것과 *정확히 일치*시킨다.
   더 유연하면 LLM이 엔진이 못 푸는 걸 쓰게 되어 의미오류만 늘어난다.
3. **LLM 친화** — 작은 로컬 SLM(Gemma/Qwen)이 가장 잘 아는 표면 = 파이썬. 새 언어를 발명하면
   모델이 본 적이 없어 few-shot 부담이 커진다. 파이썬-임베디드는 사전지식을 그대로 활용한다.
4. **진단 우선(compiler-as-teacher)** — 검증 실패는 boolean이 아니라 *구조화 진단*(코드+위치+수정지침)을
   반환해 자기수정 루프가 실효적으로 돌게 한다.
5. **결정론** — 모든 수치 판단은 엔진(결정론 DP)이. DSL/컴파일러는 번역·검증만.

---

## 3. 선행연구 근거 (조사)

- **Grammar-Constrained Decoding** (Outlines→XGrammar, llama.cpp GBNF): 매 토큰 문법위반 logit을 −∞로
  마스킹 → 문법위반 0 보장. → self-correct가 "문법" 때문에 돌 필요 없고 *의미*만 남는다.
- **PICARD** (EMNLP 2021, text-to-SQL): 디코딩 중 증분 파싱으로 문법 강제. validity vs execution 분리.
- **Grammar Prompting** (Wang, NeurIPS 2023): 최소 BNF 예측 + Earley 제약(우리 인용 앵커).
- **Hubble** (2026): 연산자트리 DSL + **AST 샌드박스 검증 + 진단 피드백 루프** — 본 설계의 직접 모델.
- **Autoformulation** (Astorga, ICML 2025): NL→최적화모델 정식화 — DSL을 "문제 모델링"으로 보는 근거.
- **컴파일러 정석**: 렉서 → 파서(AST) → 시맨틱 분석(타입/스코프/제약) → IR. "돈다 ≠ 의미가 맞다".

요지: 진지한 시스템은 **생성을 문법에 가두고**, **AST로 검증**하며, **구조화 진단으로 수선**한다.
우리는 v3에서 이 세 가지를 모두 도입한다(생성 제약은 트랙 B로 후속).

---

## 4. 언어 표면(surface) — 노드 스펙

LLM은 단 하나의 최상위 호출 `Plan(...)`을 생성한다. 인자는 키워드 전용(named) — 슬롯이 명확해
진단이 쉬워진다.

```python
Plan(
    wealth      = Wealth(start=5_000_000, contrib=800_000, income=3_000_000),
    goals       = [
        Goal("travel", target=4_000_000,  horizon=12, priority=1),
        Goal("jeonse", target=30_000_000, horizon=36, priority=2, flexible=True),
    ],
    accounts    = [ Account("housing", monthly=500_000, tier="우대") ],
    expenses    = [ Expense("tuition", amount=3_000_000, due="+12m") ],
    risk        = "low",
    constraints = [ MaxVol(0.08) ],          # 선택
)
```

### 노드 시그니처·타입·범위

| 노드 | 시그니처 | 필수/선택 | 타입·범위 |
|---|---|---|---|
| `Plan` | `Plan(wealth, goals, accounts=[], expenses=[], risk="mid", constraints=[])` | wealth·goals 필수 | goals ≥ 1 |
| `Wealth` | `Wealth(start, contrib=0, income=None)` | start 필수 | Money≥0; income은 contrib 검증용 |
| `Goal` | `Goal(label, target, horizon, priority, flexible=False)` | 모두 필수(flexible 선택) | Money>0; Months 1–120; Priority≥1(유일); bool |
| `Account` | `Account(product, monthly, tier="일반")` | 모두 | product∈{future,leap,housing}; Money>0≤cap; tier∈{일반,우대} |
| `Expense` | `Expense(label, amount, due)` | 모두 | Money>0; due=Date |
| `MaxVol` | `MaxVol(pct)` | — | 0<pct≤1 |
| `NoStock` / `LiquidOnly` | `NoStock()` / `LiquidOnly()` | — | 플래그 |

### 리터럴 / 허용 식(expression)

- **Money**: `5_000_000` 또는 산술식 `2 * 1_200_000`(상수 폴딩으로 평가). 단위 헬퍼 `만(400)`,
  `억(1)` 같은 *허용된 호출*도 가능(파서가 정의된 변환만 인식).
- **Months**: `12`, 또는 `+12m`/ISO `"2027-06-01"`(Date 리터럴은 문자열로).
- **이름참조**: `salary = 3_000_000` 선언 후 `target = 6 * salary` 가능(상수 환경에서만 평가).
- 금지: 함수정의, 임포트, 속성호출(`x.y`), 첨자대입, 루프, 람다 등 — *전부 allowlist 밖*.

---

## 5. 타입 시스템

| 타입 | 정의 | 검증 |
|---|---|---|
| `Money` | KRW 정수(≥0) | 음수·소수 거부 |
| `Months` | 정수 1–120 | 단기 범위(HORIZON_MAX) |
| `Priority` | 정수 ≥1, 목표 간 **유일** | 중복 검출 |
| `Tier` | enum {일반, 우대} | |
| `Risk` | enum {low, mid, high} | |
| `Product` | enum {future, leap, housing} | youth.PRODUCTS 키와 일치 |
| `Date` | `+Nm` 또는 ISO → 개월수로 정규화 | 과거/범위 검사 |

---

## 6. 컴파일러 아키텍처 — 3 패스

```
LLM 출력(파이썬 소스 문자열)
  └─[Pass 1: 구문]  ast.parse(src)  ──SyntaxError──▶ 진단(줄·열) → 자기수정
  └─[Pass 2: AST allowlist]  트리 워크  ──비허용 노드──▶ 진단 → 자기수정   ★안전 경계(비실행)
  └─[Pass 3: 시맨틱]  AST→typed IR + 검사  ──위반──▶ 진단 → 자기수정
  └─(통과) typed IR  ─────────────────────────▶ 엔진(결정론 DP)
```

### Pass 1 — 구문
`ast.parse(src, mode="eval"|"exec")`. 파이썬 문법오류면 `SyntaxError.lineno/offset/msg`를
그대로 구조화 진단으로. (정규식 파서 완전 폐기.)

### Pass 2 — AST allowlist 검증 (안전의 핵심, **절대 exec 안 함**)
화이트리스트 노드만 허용하고 나머지는 거부한다.

| 허용 AST 노드 | 비고 |
|---|---|
| `Module/Expression`, `Expr`, `Assign`(이름=상수식만) | 최상위 |
| `Call` — **단, func가 허용 이름**(Plan/Wealth/Goal/Account/Expense/MaxVol/NoStock/LiquidOnly/만/억) | 화이트리스트 |
| `keyword`, `Name`(상수참조), `Constant`(int/str/bool) | 인자 |
| `List`, `Tuple` | goals/accounts/… |
| `BinOp(+,-,*)`, `UnaryOp(-)` | 상수 산술만 |

거부 예: `Import`, `Attribute`(`os.system`), `Lambda`, `comprehension`, `Subscript` 대입,
허용목록 밖 `Call`(`open`,`eval`,…). → 진단코드 `DISALLOWED_NODE`.

### Pass 3 — 시맨틱 → typed IR
AST의 허용 `Call`을 typed IR 객체로 빌드(여전히 *해석*이지 *실행* 아님: 우리가 직접 노드명을 보고
인자를 읽어 dataclass를 만든다). 이후 검사:
- 타입·범위(§5), 필수 슬롯 누락 → `MISSING_SLOT`(needs_clarification),
- 상호참조: Priority 유일성, `contrib ≤ income`, `Account.monthly ≤ product.cap`, product/tier 자격,
- 모순: `target < start`(이미 달성), 동일 label 중복 등.
통과하면 **엔진 IR**로 낮춘다(§9).

---

## 7. 진단(Diagnostic) 설계 — 자기수정의 핵심

모든 패스는 실패 시 동일 구조의 진단 리스트를 낸다(v2 validator의 patch 구조를 계승·확장):

```python
Diagnostic(
    code      = "DUP_PRIORITY",          # 기계가독 코드
    severity  = "error",                 # error | clarify
    loc       = Loc(line=5, col=30),     # 소스 위치(가능하면)
    target    = 'Goal "jeonse".priority',# 어떤 슬롯
    message   = 'priority 1이 "travel"과 중복',
    fix       = 'priority를 서로 다른 정수로(예: jeonse→2)',
)
```

### 진단 코드 표(초안)

| code | 패스 | 트리거 | fix 지침 |
|---|---|---|---|
| `SYNTAX` | 1 | ast.parse 실패 | 줄·열의 구문 오류 수정 |
| `DISALLOWED_NODE` | 2 | allowlist 밖 노드 | 허용된 Plan/Goal/… 호출과 리터럴만 사용 |
| `UNKNOWN_CALL` | 2 | 미정의 생성자명 | 정의된 노드명으로 |
| `MISSING_SLOT` | 3 | 필수 인자 누락 | 해당 값을 채우거나 사용자에게 확인(clarify) |
| `TYPE` | 3 | 타입 불일치(예: target 문자열) | KRW 정수로 |
| `RANGE` | 3 | 범위 위반(0<HORIZON≤120 등) | 범위 내로 |
| `DUP_PRIORITY` | 3 | 우선순위 중복 | 서로 다른 정수로 |
| `CONTRIB_GT_INCOME` | 3 | 월적립>소득 | contrib≤income 또는 income 상향 |
| `CAP_EXCEEDED` | 3 | Account.monthly>한도 | 상품 월한도 이내로 |
| `INELIGIBLE` | 3 | 청년상품 자격 미달 | 자격 요건 확인/상품 변경 |
| `CONTRADICTION` | 3 | target<start 등 | 모순 해소 |

`severity=clarify`는 "정보부족"(abstain) 경로로 — 추측 대신 사용자 추가질문(안전).

---

## 8. 자기수정 루프 운영

```
generate(src) → Pass1 → Pass2 → Pass3
  ├─ 통과: IR → 엔진
  └─ 실패: 진단들을 프롬프트에 되먹임 → 재생성 (되돌리기 버퍼, 최대 3회)
            더 나빠지면 직전 최선으로 롤백. 3회 소진 & error 남으면 abstain.
```

- **트랙 A(현재 계획):** 생성 비제약 + Pass1~3가 거름망. 진단 품질이 수정 성공률을 좌우.
- **트랙 B(후속):** Plan 문법을 파이썬 부분집합 GBNF로 변환해 **constrained decoding** → Pass1·2가
  구조적으로 0 위반 → 루프는 *의미(Pass3)*만 담당. 보고서엔 설계+소규모 데모로.

---

## 9. DSL → 엔진 IR 매핑 (하위호환 + 확장)

엔진(`engine.diagnose`)이 현재 소비하는 구조를 그대로 생성하고, accounts/income/constraints를 더한다.

| DSL 노드 | 엔진 IR 필드 |
|---|---|
| `Goal(label,target,horizon,priority,flexible)` | `goals:[{label,target,horizon_months,priority, flexible}]` |
| `Wealth(start,contrib,income)` | `wealth:{start,contrib}` (+ `income` 신규) |
| `Expense(label,amount,due)` | `expenses:[{label,amount,due_months}]` |
| `Risk` | `risk` |
| `Account(product,monthly,tier)` | **`youth={monthly,tier,product}`** ← 휴면 기능 활성화 |
| `MaxVol/NoStock/LiquidOnly` | `constraints:[...]` (엔진 위험예산/자산필터로) |

→ `lower_to_engine(ir)`가 이 매핑을 담당. **엔진 코어는 거의 불변**, accounts·income·constraints
수용부만 소폭 확장. (이로써 "Account를 DSL에 쓰면 청년정책이 실제 작동"하게 된다.)

---

## 10. LLM 교육 전략

- **시스템 프롬프트 = 타입 스텁**: 노드들의 시그니처(독스트링 포함)를 그대로 제시.
  파이썬 시그니처가 곧 문법 명세라 별도 BNF 설명이 거의 필요 없다(LLM이 파이썬을 앎).
- **few-shot 2~3개**: 단일목표/다목표+청약/정보부족(abstain) 각 1개.
- **금지 명시**: "정의된 생성자와 숫자 리터럴만. 임포트·임의 함수·실행문 금지."
- 작은 SLM 이점: 파이썬 코드 분포에 강해 Gemma/Qwen이 EBNF 키워드보다 이 형태를 더 안정적으로 생성.

---

## 11. 평가 영향

- **DSL 유효율**: 트랙 A에선 Pass1·2 통과율, 트랙 B에선 구조적 100% → 지표 의미가 바뀜.
- **핵심 지표 이동**: "파싱된다"가 쉬워질수록 **RRR(유효 ∧ 의미정합)** 와 **EX(판정일치)** 가 본질지표.
- **EM(exact match)**: 임베디드 형식 기준으로 gold와 비교(정규화 후).
- text-to-SQL 관행대로 validity와 execution을 분리 보고(이미 채택).

---

## 12. 마이그레이션 계획

1. **gold 변환기**: 기존 text `gold_dsl`(GOAL/WEALTH/… 줄) → 새 `Plan(...)` 소스로 1:1 변환 스크립트.
   (의미 동일하므로 자동 변환 가능. nl.jsonl·adversarial.jsonl의 gold_dsl 갱신.)
2. **엔진 IR 동결**: lower_to_engine가 v2와 동일 dict를 내도록 하여 엔진·테스트 영향 최소화.
3. **점진 교체**: 새 파서/검증기를 v3 모듈로 추가 → 러너 스위치(`--dsl v3`)로 A/B 동등비교 가능.
4. **gold 재생성**과 충돌 주의: μ/Σ 캘리브레이션의 relabel과 순서 조정(먼저 캘리브레이션→relabel,
   DSL 변환은 라벨과 독립이므로 병행 가능).

---

## 13. 구현 모듈 계획 (다음 단계, 이번엔 미구현)

```
code/v3/
  nodes.py        # Plan/Goal/Account/... dataclass + 시그니처(=프롬프트 소스)
  parse_ast.py    # Pass1 ast.parse + SyntaxError 진단
  allowlist.py    # Pass2 AST 화이트리스트 워커
  semantic.py     # Pass3 타입/범위/상호참조 → typed IR + 진단
  diagnostics.py  # Diagnostic 구조 + 코드표
  lower.py        # IR → 엔진 dict (하위호환 매핑)
  prompt.py       # 시스템 프롬프트(시그니처) + few-shot + 진단 되먹임 포맷
  migrate_gold.py # 기존 text gold_dsl → Plan(...) 변환
tests/test_v3_*.py
```

---

## 14. 한계 / 위협

- 파이썬 부분집합 constrained decoding(트랙 B)은 EBNF 키워드보다 구현이 까다롭다 → 트랙 A 우선.
- 표현식 허용(이름참조·산술)은 편리하나 검증 표면을 넓힌다 → allowlist를 좁게 유지.
- 임베디드 형식이라 "코드처럼 보여" 사용자가 실행 가능하다 오해할 수 있음 → 문서에 "비실행 IR" 명시.
- 표현력을 엔진과 일치시키는 규율을 어기면 의미오류가 늘어남(원칙 2 준수).

---

## 15. 부록 — 자기수정 1회전 예시

LLM 1차 출력(오류 포함):
```python
Plan(
  wealth=Wealth(start=5_000_000, contrib=4_000_000, income=3_000_000),
  goals=[Goal("travel", target=4_000_000, horizon=12, priority=1),
         Goal("jeonse", target=30_000_000, horizon=36, priority=1)],
)
```
컴파일러 진단:
```
[CONTRIB_GT_INCOME] Wealth: 월적립 4,000,000 > 소득 3,000,000 → contrib ≤ income로 정정
[DUP_PRIORITY] Goal "travel"/"jeonse": priority 1 중복 → 서로 다른 정수로
```
되먹임 후 2차 출력(통과) → typed IR → 엔진 진단(목표별 도달확률·판정).
```
