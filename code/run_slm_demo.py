# -*- coding: utf-8 -*-
"""SLM 전체 프로세스 E2E 하니스 (사용자 RTX 4070에서 실행).

사전:  ollama pull gemma4:12b   (또는 qwen2.5:7b-instruct)
실행:  python code/run_slm_demo.py gemma4:12b
검증용: python code/run_slm_demo.py mock     # Ollama 없이 배선만 점검
"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2.slm import make_translator, load_ollama, build_prompt, extract_dsl
from v2.pipeline import process_and_diagnose

CASES = [
    "지금 500만원 있고 매달 80만원 저축해서 1년 안에 여행자금 400만원 모으고, 3년 뒤엔 전세 3천만원 만들고 싶어요. 전세가 더 중요하고 위험한 건 싫어요.",
    "200만원밖에 없는데 6개월 안에 2천만원 만들고 싶어요.",
    "통장에 천만원 있고 매달 50만원씩 모아서 2년 뒤에 천만원 모으는 게 목표예요.",
    "비상금 300만원이랑 시드머니 1000만원 모으고 싶은데 지금 500만원 있고 월 60만원 저축돼요. 비상금이 우선이에요.",
    "5천만원 모으고 싶어요.",
    "지금 2천만원 있고 1년 뒤 차 사려고 1500만원 필요해요. 공격적으로 굴려도 돼요.",
    "매달 100만원씩 3년 모으면 종잣돈 5천만원 될까요? 지금 1천만원 있어요.",
]


def _mock_generate(prompt):
    # 배선 점검용: 프롬프트의 '입력:' 문장과 무관하게 그럴듯한 유효 DSL 반환
    return ("```\nGOAL \"goal\" TARGET 10000000 KRW HORIZON 12 PRIORITY 1\n"
            "WEALTH START 5000000 KRW CONTRIB 500000 KRW/month\n```")


def get_generate(model):
    if model == "mock":
        return _mock_generate
    gen = load_ollama(model)
    # 연결 점검
    t = time.time()
    out = gen("한 단어로 답해: 대한민국의 수도는?")
    print("[연결 OK] model=%s | 응답 일부=%r | %.1fs" % (model, out[:40], time.time() - t))
    return gen


def main():
    model = sys.argv[1] if len(sys.argv) > 1 else "gemma4:12b"
    try:
        gen = get_generate(model)
    except Exception as e:
        print("[연결 실패] Ollama 서버/모델 확인 필요: %r" % e)
        print("  - 'ollama pull %s' 했는지, Ollama 앱이 실행 중인지 확인." % model)
        return
    translate = make_translator(gen)

    results = []
    ok = 0
    for i, text in enumerate(CASES, 1):
        print("=" * 72)
        print("[%d] 입력: %s" % (i, text))
        try:
            r = process_and_diagnose(text, translate)
        except Exception as e:
            print("  ! 처리 오류: %r" % e)
            results.append({"input": text, "error": repr(e)})
            continue
        print("  status: %s | 자가수정 %d회" % (r["status"], r["iters"]))
        print("  DSL:\n    " + r["final_dsl"].replace("\n", "\n    "))
        if r["status"] == "needs_clarification":
            print("  추가질문 필요:", r["parsed"]["needs_clarification"])
        if r.get("diagnosis"):
            for g in r["diagnosis"]["goals"]:
                print("    -> [%s P%s] P_reach=%.2f | %s | recourse=%s"
                      % (g["label"], g["priority"], g["p_reach"], g["verdict"], g["recourse"]))
            ok += 1
        results.append({"input": text, "status": r["status"], "iters": r["iters"],
                        "dsl": r["final_dsl"],
                        "diagnosis": r.get("diagnosis")})
    print("=" * 72)
    print("요약: %d/%d 진단 성공 (valid)" % (ok, len(CASES)))
    outp = os.path.join(os.path.dirname(__file__), "..", "data", "v2", "e2e_%s.json" % model.replace(":", "_").replace("/", "_"))
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    json.dump(results, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("결과 저장:", os.path.relpath(outp, os.path.join(os.path.dirname(__file__), "..")))


if __name__ == "__main__":
    main()
