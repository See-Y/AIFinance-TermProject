> ⚠️ **혼재 문서.** 옛 프레이밍(C1~C5·unsafe-optimism·3-arm 데이터 방법론)이 섞여 있다. 현행 정의는 `PROJECT.md`, 신규성은 `prior_art.md`. **지금도 유효 = §2 이론앵커(GBWM·autoformulation·추정)·§4 SLM 선택.** §1,3,5,6은 갱신 예정.

# RESEARCH — 관련연구·신규성·방법론·SLM·데이터 (통합)

> related_works + deep_research(요약) + slm_choice + dataset_plan_v2 통합.
> 원문 로그 상세는 부록 `deep_research_results.md`. 모든 인용은 최종 보고서 전 원문 재확인.

## 1. 좌표 & 신규성 (검증됨)
파이프라인 구성요소 C1(한국어 NL) · C2(LLM→DSL) · C3(validator 자가수정) · C4(목표 feasibility 진단) · C5(안전).
- **부분점유(신뢰도 高)**: C2+C3(컴파일러-인-더-루프)는 퀀트/OR에서 성숙(**Hubble** arXiv 2604.09601),
  C4(목표 feasibility)는 비-LLM 자산관리에 존재 — **둘을 잇는 NL→DSL+자가수정→목표진단 통합은 공백.**
- ⚠️ **Sarkar et al.(2025)** 는 LLM·DSL 미사용(LSTM/RL/MC) + 약한 저널 → **핵심 인용 금지**(외부 자동조사가
  과잉귀속했음을 원문 확인으로 정정 — 본 연구의 인용 검증 사례).

## 2. 검증된 이론 앵커 (원문 확인 완료)
- 도달확률·DP: **Das, Ostrov, Radhakrishnan, Srivastav** — A New Approach to GBWM(JOIM, Markowitz Best Paper 2019); Dynamic GBWM(2020).
- 다기간·우선순위(지도교수): **Kim, Kwon, Lee 외** QF 20(3) 2020 (MSGP); **Kim, Lee 외** Ann. Oper. Res. 313 2022 (robust).
- NL→DSL: **Grammar Prompting**(Wang 외, NeurIPS 2023, 2305.19234), **Autoformulation**(Astorga 외, ICML 2025, 2411.01679).
- 자가수정·평가: SolverLLM/OptiRepair/ReLoop(IIS 수리·feasibility–correctness gap). text-to-SQL EM/EX.
- 추정: **Ledoit-Wolf** 수축(constant-corr), **Chopra-Ziemba(1993)**(μ오차가 Σ오차보다 10~20배 지배).

## 3. 우리 적용(스코프 정합)
- 채택: Grammar Prompting(C2), validator 되먹임 루프(C3), DP 도달확률(엔진), CMA μ + LW Σ.
- 우리만의 단순화 이점: **gold DSL 라벨 보유** → IIS·MCTS·CPT/OPT 행동검증 불필요(correctness 직접 측정).
- 지표: **유효율(RR) vs 정답일치(RRR/EX)** 분리, **unsafe-optimism**(안전 특화), 다중시드+CI, McNemar.

## 4. SLM 선택 (RTX 4070 12GB)
- 구글 신규 오픈모델 = **Gemma 4**(2026.4, Apache 2.0, 다운로드 가능). "Gemini"는 폐쇄·API전용(불가).
- **권장: Gemma 4-12B 4bit(Q4_K_M) ≈ 8~10GB** → 12GB 적합. 26B/31B 부적합. 140+ 언어(한국어).
- 공유 GPU 메모리(시스템 RAM)는 느린 예비공간 → 전용 12GB 내로. 다운로드: **Ollama `ollama pull gemma4:12b`**(권장,
  토큰 불필요) / HF는 gated(라이선스+토큰). 어댑터 `v2/slm.load_ollama`.
- 실험 스윕: Gemma4 E4B(4B)·12B + Qwen2.5-7B(교차). 작을수록 번역오류↑ → 자가수정·DSL 효과 부각.
- ✅ 실제 Gemma4-12B 연결·7케이스 E2E 동작 확인(번역·단위·우선순위·정보부족 처리 정상).

## 5. 데이터셋 방법론 (OVERNIGHT식 gold-first)
- 표준(Wang·Berant·Liang, ACL 2015): **문법→canonical→paraphrase**. 우리는 사람 대신 **다른 LLM** paraphrase.
- 파이프라인(`v2/datagen.py`, `gen_verify.py`, `ingest.py`):
  1. 시나리오 표집 → gold DSL + canonical(우리 코드) + 엔진 판정(계층화).
  2. **생성자 LLM**(테스트 모델 제외)로 canonical→자연어.
  3. **round-trip 검증**(번호보존)으로 드리프트 폐기 → `nl.jsonl`.
  4. 인간 스팟체크 + 사람–엔진 일치율 + 실제발화 소수(외적타당도).
- 현황: gold 300건(`data/v2/scenarios.jsonl`, 균형 100/100/100), canonical round-trip 100% 통과.
  **✅ paraphrase 전량 300건(Opus 생성) → round-trip 300/300 통과 → `data/v2/nl.jsonl`(균형 100/100/100).
  러너가 자동 사용.** 남은 것: adversarial/real 세트(외적타당도), 다중 생성자(선택).
- 표본: base 300(비현실 100 → unsafe-optimism CI ±0.10), 목표 1~3개 혼합(153/105/42).

### paraphrase 생성자 결정 (정직히 기록)
- **생성자 = Opus(별개 모델), 테스트 모델(Gemma/Qwen) 아님.** → 테스트 대상이 자기 테스트셋을
  만드는 누수/순환을 회피(권장 구성; OVERNIGHT 크라우드워커·KFinEval GPT-4 생성에 대응).
- gold(DSL·판정)는 코드 생성 유지(Opus는 표면 문장만) + round-trip 번호보존 검증 → 비순환.
- **한계(보고서 명시)**: 단일 생성자(Opus) 말투 편향 가능 → 완화: 가능 시 생성자 2개+, 실제발화
  소수 세트로 외적타당도 보강. 합성↔실제 격차도 한계로 기술. AI 도구 사용(생성자·검증) 명시.

## 6. Threats to Validity (보고서 섹션)
- LLM 비결정성 → 시드·CI. 순환평가 회피=강점(gold 라벨·결정론 검증자, LLM-judge 미사용).
- 합성데이터 현실성=주요 한계(adversarial/real로 완화). look-ahead bias=비해당(LLM 수익률 예측 안 함).
- 자산가정=placeholder → 민감도(E5). 소표본 → CI로 정직 보고.

(상세 Q1~Q6 로그: 부록 deep_research_results.md / 신규성 검증 프롬프트도 거기에.)
