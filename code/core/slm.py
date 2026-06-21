# -*- coding: utf-8 -*-
"""SLM 어댑터 — 모델 비종속 자연어→DSL 번역기.

build_prompt(text, patches): 문법(BNF) + few-shot + (재시도시 오류 피드백) 프롬프트.
extract_dsl(raw): 모델 출력에서 DSL 줄만 추출.
make_translator(generate_fn): translate(text, patches) 반환. generate_fn은 주입(가짜/Ollama/HF).
load_ollama / load_hf: 실제 로컬 모델 generate_fn (사용자 GPU에서 실행; 여기선 미실행).
"""
import re

GRAMMAR = """너는 한국어 재무목표를 아래 DSL로 '번역'만 한다(판단·설명 금지).
문법:
  GOAL "<label>" TARGET <정수원> KRW HORIZON <개월> PRIORITY <정수>   # 목표 1개 이상
  WEALTH START <정수원> KRW [CONTRIB <정수원> KRW/month]
  RISK <low|mid|high>                                               # 선택
  EXPENSE "<label>" <정수원> KRW DUE <+N months|YYYY-MM-DD>          # 선택, 0개 이상
규칙: 금액은 원 단위 정수(만=10000, 천만=10000000, 억=100000000). 우선순위는 1=최고, 서로 다른 정수.
GOAL/WEALTH의 모르는 필수값만 ?로 표기. RISK·EXPENSE는 입력에 없으면 그 줄을 출력하지 마라(특히 위험 성향 미언급 시 RISK 줄 생략). DSL 줄만 출력."""

FEWSHOT = """예시 입력: 지금 500만원 있고 매달 80만원 저축해서 1년 안에 여행자금 400만원, 3년 뒤 전세 3천만원 모으고 싶어요. 전세가 더 중요하고 안전하게요.
예시 출력:
GOAL "travel" TARGET 4000000 KRW HORIZON 12 PRIORITY 2
GOAL "jeonse" TARGET 30000000 KRW HORIZON 36 PRIORITY 1
WEALTH START 5000000 KRW CONTRIB 800000 KRW/month
RISK low"""


def build_prompt(text, patches=None):
    p = GRAMMAR + "\n\n" + FEWSHOT + "\n\n입력: " + text.strip() + "\n"
    if patches:
        p += "\n[오류 피드백] 직전 출력이 아래 제약을 위반했습니다. 정정해 다시 출력하세요:\n"
        for pt in patches:
            p += "- %s | %s\n" % (pt.get("invalid_token", ""), pt.get("instruction", ""))
    p += "출력(DSL만):"
    return p


def extract_dsl(raw):
    lines = []
    for ln in raw.splitlines():
        ln = ln.strip().strip("`").strip()
        if re.match(r"^(GOAL|WEALTH|RISK|EXPENSE)\b", ln, re.IGNORECASE):
            lines.append(ln)
    return "\n".join(lines)


def make_translator(generate_fn):
    """generate_fn(prompt)->str 를 받아 translate(text, patches)->dsl 반환."""
    def translate(text, patches=None):
        raw = generate_fn(build_prompt(text, patches))
        return extract_dsl(raw)
    return translate


# ---- 실제 로컬 모델 generate_fn (사용자 RTX 4070에서 실행; 여기선 미실행) ----
def load_ollama(model="gemma4:12b", url="http://localhost:11434/api/generate",
                temperature=0, seed=None):
    """Ollama 로컬 서버. 예) Gemma 4: 'gemma4:12b', Qwen: 'qwen2.5:7b-instruct'.

    temperature=0 -> 결정론적(헤드라인 1회 실행). 비결정성/다중시드 실험은
    temperature>0(예: 0.7) + seed를 시드마다 바꿔 호출한다.
    """
    import json
    import urllib.request

    def gen(prompt):
        options = {"temperature": temperature}
        if seed is not None:
            options["seed"] = seed
        body = json.dumps({"model": model, "prompt": prompt, "stream": False,
                           "options": options}).encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())["response"]
    return gen


def load_hf(model_id="google/gemma-3-12b-it", device="cuda", max_new_tokens=256):
    """HuggingFace transformers 로컬 로드(4bit 권장). RTX 4070(12GB)에 Gemma 4-12B Q4 적합."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForCausalLM.from_pretrained(model_id, torch_dtype=torch.float16,
                                                 device_map=device)

    def gen(prompt):
        msgs = [{"role": "user", "content": prompt}]
        ids = tok.apply_chat_template(msgs, return_tensors="pt", add_generation_prompt=True).to(model.device)
        out = model.generate(ids, max_new_tokens=max_new_tokens, do_sample=False)
        return tok.decode(out[0][ids.shape[1]:], skip_special_tokens=True)
    return gen
