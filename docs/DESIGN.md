> ⚠️ **혼재 문서.** 옛 프레이밍(과낙관 차단·DSL v2·달성/조건부/비현실 판정)이 섞여 있다. 현행 정의는 `PROJECT.md`. **지금도 유효 = §4 엔진(GBWM 도달확률 솔버)·§5 청년정책(유동성).** §1~3(DSL v2·validator 프레이밍)은 autoformulation 형식 확정 후 갱신.

# DESIGN — 시스템 설계 명세 (통합)

> dsl_spec_v2 + engine_spec + 자가수정 + 청년정책을 통합한 **현행 설계 단일 출처**.
> 정책 수치 상세·출처는 부록 `youth_policy_2026.md` 참조. 구현은 `code/v2/`.

## 1. 아키텍처
```
한국어 입력 →(전처리: 만/억 정규화)→ [SLM 번역, 문법제약] → DSL 후보
  → [validator: 문법→타입/범위→정합] --실패--> error-patch 되먹임 → 재생성(rollback, ≤3회)
  → (통과) [엔진: CMA μ + Ledoit-Wolf Σ → 순차 다목표 Backward DP 도달확률]
  → 목표별 달성가능/조건부/비현실적 + recourse(기간·저축·목표·우선순위)
  → [설명(숫자 생성 금지)]
```
원칙: **LLM=번역·설명만, 모든 수치판단=결정론 엔진**(과낙관 차단). 기여=DSL+자가수정 / 환경=엔진·자산(고정).

## 2. DSL v2 (다목표·우선순위)
```
GOAL "<label>" TARGET <원정수> KRW HORIZON <개월> PRIORITY <정수>   # 1개 이상
WEALTH START <원정수> KRW [CONTRIB <원정수> KRW/month]
RISK <low|mid|high>                                               # 선택(미언급=mid, 줄 생략)
EXPENSE "<label>" <원정수> KRW DUE <+N months|YYYY-MM-DD>          # 0개 이상
```
- 정규화: 만=1e4, 천만=1e7, 억=1e8. 우선순위 1=최고·유일. 필수값 미상=`?`→needs_clarification.
- 파서: `v2/parser.py`. 구현 산출물: `dsl_grammar`(문법제약 디코딩용 BNF는 `v2/slm.py` 프롬프트에 주입).

## 3. Validator (3층) + 자가수정 — `v2/validator.py`, `v2/self_correct.py`
- L0 문법 / L1 타입·범위(TARGET>0, 0<HORIZON≤120, PRIORITY 유일, CONTRIB 한도) / L2 정합.
- error-patch JSON `{error_class, invalid_token, constraint, instruction}` → SLM 되먹임.
- 루프: 생성→검증→실패 시 패치 재생성, **rollback 버퍼(최저오류 보존) + 최대 3회**.
  종료: valid / needs_clarification / exhausted. (RISK 등 선택항목 오류는 기본값 처리, 비차단.)

## 4. 엔진 (환경, 표준 채택·고정) — `v2/engine.py`, `v2/dp.py`, `v2/assets.py`
- **도달확률**: 목표 시점 T에 자산≥목표 확률 P(W_T≥G) 최대화(Das/Ostrov). **Backward DP**(wealth 격자,
  월 적립·지출 정확 반영, 로그정규 수익 가우스-에르미트 적분). MC 아님(단기·소액엔 DP가 정확·안전).
- **순차 다목표**: 우선순위 순 처리, 상위목표를 마감 시점 부채로 예약(현금흐름 매칭) → 목표별 P.
  (lexicographic GBWM 실용근사; 완전 joint DP는 향후.)
- **판정**: P≥0.90 달성 / 0.50≤P<0.90 조건부 / P<0.50 비현실(임계 tunable, 0.85 민감도).
- **recourse**: 0.90 되게 최소 기간연장·저축증액·목표하향 역산.
- **자산모형**: μ=공표 CMA, Σ=Ledoit-Wolf(constant-corr). long-only 3자산(예금/채권/주식). ⚠️ 현재 config는
  placeholder(실데이터 캘리브레이션 미정) → 민감도(E5)로 강건성 입증. 효율적 프론티어 = `assets.candidate_portfolios`.

## 5. 청년정책 (유동성 제약) — `v2/youth.py` (상세·출처: youth_policy_2026.md)
- **청년미래적금(2026 신규)**: 3년 만기, 월≤50만, 정부기여 6%(일반)/12%(우대), 비과세. 중도해지=기여금 환수.
- **청년도약계좌(2025 종료)**: 5년 만기(기존자 유지).
- 모델: 만기 전 잠금 → **목표 horizon≥만기일 때만 정부지원 포함 만기수령액 인정**, 만기 전 단기목표엔 미인정.
  데모: 단기 12개월 P 1.00→0.00(잠금), 장기 40개월 0.77→0.93(기여금). "단기엔 유동성 우선" 입증.

## 6. SLM 어댑터 — `v2/slm.py` (선택·실행: slm_choice.md → RESEARCH.md)
- `make_translator(generate_fn)`(주입형), `build_prompt`(문법+few-shot+오류 피드백), `extract_dsl`.
- `load_ollama("gemma4:12b")` / `load_hf(...)`. RTX 4070(12GB): **Gemma 4-12B 4bit** 권장.

## 7. 전체 플로우 — `v2/pipeline.py`
- `process(text, translate)`: 번역→검증·자가수정. `process_and_diagnose(text, translate, youth=)`: +엔진 진단.
- 검증: 가짜 SLM E2E + 실제 Gemma4-12B E2E 동작 확인(7케이스 정상).
