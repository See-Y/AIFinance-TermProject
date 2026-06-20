# IE412 Term Project 실행 계획

**주제:** LLM을 활용한 사회초년생 단기 재무목표 현실성 진단 시스템
**마감:** 2026-06-24 24:00 (개인 프로젝트) · **남은 기간:** 약 2주
**산출물:** 작동 프로토타입 + 테스트케이스/평가 + PDF 보고서(4~8쪽)

---

## 1. 확정된 설계 결정

| 항목 | 결정 | 근거 |
|---|---|---|
| **핵심 기여물** | **Financial-Goal DSL** (자연어 → DSL → 해석/판정) | 평가기준 "창의성·독창성", 선행연구 카테고리 E와 정합 |
| LLM 구현 | 로컬 오픈소스 SLM (Qwen2.5-1.5B-Instruct) + 정규식 폴백 | Session3 노트북과 동일 모델·코드 재사용, 무료·재현가능 |
| 계산 | 결정론적 DSL 인터프리터(Python) | LLM 환각 차단, 검증 가능 → 평가기준 "한계·리스크" 부합 |
| 데모 | Jupyter 노트북(핵심) + Gradio 챗(선택) | 노트북은 단계별 로직 노출·보고서 첨부 최적 |
| 언어/통화 | 한국어 입력 + 원화(KRW) | 대상(사회초년생)에 범위 집중 |

**모델:** Qwen2.5-1.5B-Instruct(기본, Session3와 동일 — `transformers`/fp16/`slm_generate` 패턴 그대로).
DSL 번역 정확도 부족 시 동일 코드로 3B/7B 스케일업. Session3의 `make_prompt→generate→parse`
구조를 `make_dsl_prompt→generate→parse_dsl`로 재사용.

---

## 2. 시스템 아키텍처 (자연어 → DSL → 판정)

```
사용자 자연어 입력
   │
   ▼
[1] LLM Translator ──► Financial-Goal DSL 프로그램
   │   (로컬 LLM, few-shot)   GOAL / HAVE / EXPENSE / SAVE / RISK 문
   │                          + 정규식 폴백 파서
   ▼
[2] DSL Parser → AST  (문법 검증, 단위·날짜 정규화)
   │
   ▼
[3] DSL Interpreter (결정론적 계산 엔진)
   │   - 투자가능액 = HAVE − (EXPENSE 합 + 비상금 버퍼)
   │   - 저축만으로 필요한 월 저축액
   │   - 목표 도달에 필요한 요구수익률
   │   - 판정: 달성가능 / 조건부가능 / 비현실적
   ▼
[4] Response Generator (LLM)
       판정 결과 → 쉬운 한국어 설명 + 대안(연장/하향/저축확대/안전자산)
```

핵심 원칙: **"무엇을 살까"보다 "이 목표가 가능한가"를 먼저 답한다.**
DSL이 자연어와 계산 사이의 **검증 가능한 중간 표현**. LLM은 번역·설명만,
숫자 판단은 전부 결정론적 인터프리터가 담당.

### Financial-Goal DSL 명세 (초안)

```
GOAL    reach <amount> KRW BY <date|+N months>     # 목표 금액·시점 (필수)
HAVE    <amount> KRW                                # 현재 자금 (필수)
EXPENSE <label> <amount> KRW DUE <date|+N months>   # 예정 지출 (0개 이상)
SAVE    monthly up_to <amount> KRW                  # 월 저축 가능액 (선택)
RISK    <low|mid|high>                              # 위험 성향 (선택, 기본 mid)
```

- 미지정 슬롯은 인터프리터가 명시적 가정으로 처리하고 출력에 표기
- 문법은 EBNF로 보고서에 정의 → 파서/인터프리터 구현 근거
- LLM 번역 실패·문법 오류 시 정규식 폴백 또는 사용자 추가 질문

---

## 3. DSL 인터프리터 계산 로직 (초안)

- `investable = current_assets - reserved_expenses - emergency_buffer`
  (emergency_buffer 기본값: 월 생활비 또는 사용자 입력, 없으면 0 가정 + 가정 명시)
- `gap = target_amount - investable`
- `required_monthly_saving = gap / horizon_months` (저축 경로)
- `required_annual_return` = investable·월저축으로 목표 도달에 필요한 연환산 수익률
- **판정 규칙:**
  - 달성가능: required_return ≤ 위험성향 허용 상한(예: 저위험 ~3%, 중위험 ~7%)
  - 조건부가능: 저축액 조정/기간 소폭 연장으로 달성 가능
  - 비현실적: 요구수익률이 위험성향 상한을 크게 초과 or investable < 0
- 모든 임계값은 보고서에 가정으로 명시 (조정 가능한 파라미터)

---

## 4. 평가 설계

1. **NL→DSL 번역 정확도** — 손라벨링한 20~30개 입력문장의 정답 DSL vs SLM 출력
   (슬롯 단위 일치율 + DSL 문법 유효율)
2. **현실성 판정 정확도** — 사람 라벨(가능/조건부/불가) vs 인터프리터 판정 일치율
3. **대안 타당성** — 제시 대안이 계산상 gap과 일치하는지 규칙 체크
4. **설명 이해도** — 루브릭 기반 정성 평가(명료성·정확성·실행가능성)

추가 비교: **SLM 번역 vs 정규식 폴백** 성능 표 → 방법론 정당화.
(여유 시) 모델 크기별(1.5B vs 3B) DSL 번역 정확도 비교.

---

## 5. 보고서 구성 (PDF, 요구 컴포넌트 매핑)

1. Problem definition — 단기 목표에서 현금흐름이 수익률보다 중요한 이유
2. Motivation — 사람의 모호한 언어 + 목표·제약 혼재 + LLM 단독 자문의 위험
3. Proposed method — Financial-Goal DSL + 자연어→DSL→인터프리터 하이브리드 구조
4. Data & implementation — DSL 문법(EBNF), 테스트셋, SLM 프롬프트, 인터프리터, 데모
5. Results — 평가 4지표 결과 표/그래프
6. Discussion — 한계(임계값 가정, 단일 통화, 시장 미반영), 향후 개선
7. (부록) AI 도구 사용 명시, 선행연구 인용(35건 아카이브 활용)

---

## 6. 일정 (6/9 ~ 6/24)

**1주차 (6/9~6/16)**
- DSL 문법(EBNF) 확정 + 입력문장 20~30개 작성·정답 DSL 라벨링
- DSL 파서 + 인터프리터(계산 엔진) 구현 + 단위 테스트
- SLM 번역기(`make_dsl_prompt` few-shot) + 정규식 폴백 — Session3 로더 재사용
- 노트북에 전체 파이프라인 통합 (기본 프로토타입 동작)
- ⚠️ 6/17(수) 퀴즈 10:30~11:30 — 그 전 마무리 권장

**2주차 (6/17~6/24)**
- 테스트셋 전체 실행 + 평가 4지표 산출
- 오류 수정, 설명 문장 품질 개선
- Gradio 데모 + 스크린샷/데모 영상(선택)
- 보고서 작성·교정, 최종 PDF 제출
- (깃헙 공개는 보류 — 로컬 git으로 개발 이력만 관리)

---

## 7. 확정 / 진행 중 정할 것
**확정:** 로컬 SLM(Qwen2.5-1.5B-Instruct, Session3 재사용) · DSL 중심 설계 ·
한국어+KRW · 노트북+Gradio · 깃헙 보류(로컬 git)

**진행하며 정할 것:**
- 비상금 버퍼 기본 가정값 (0 / 월 생활비 입력받기)
- 위험성향별 수익률 상한 수치
- GPU VRAM 확인 → 필요 시 모델 크기 조정

## 8. 바로 다음 단계
1주차 첫 작업: **DSL 문법(EBNF) 초안 + 테스트 입력문장 20~30개 + 정답 DSL 라벨링.**
여기부터 시작하면 됨.
