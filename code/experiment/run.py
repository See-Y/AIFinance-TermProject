# -*- coding: utf-8 -*-
"""실험 오케스트레이션: dataset(각 case = nl + gold_Y) × {A, B_off, B_on} → 결과 행.
gen은 주입형(prompt->str). 실제는 Ollama Gemma4-12B, 테스트는 mock.
"""
from experiment.run_a import run_a
from experiment.run_b import run_b
from experiment.grade import grade_case


def _scored(answer, gold, tau, exec_ok=True):
    if not exec_ok or answer is None:
        return {"SA": False, "mean_dE": None, "mean_dP": None}
    g = grade_case(answer, gold, tau)
    return {"SA": g["case_SA"], "mean_dE": g["mean_dE"], "mean_dP": g["mean_dP"]}


def run_case(case, gen, conditions=("A", "B_off", "B_on"), tau=0.05, imax=800):
    nl = case["nl"]; gold = case["gold_Y"]
    row = {"id": case.get("id"), "bucket": case.get("bucket"), "factor_tags": case.get("factor_tags", {})}
    if "A" in conditions:
        a = run_a(nl, gen)
        row["A"] = dict(_scored(a["answer"], gold, tau), exec_ok=True)
    if "B_off" in conditions:
        b = run_b(nl, gen, self_correct=False, imax=imax)
        row["B_off"] = dict(_scored(b["answer"], gold, tau, b["exec_ok"]), exec_ok=b["exec_ok"], iters=b["iters"])
    if "B_on" in conditions:
        b = run_b(nl, gen, self_correct=True, imax=imax)
        row["B_on"] = dict(_scored(b["answer"], gold, tau, b["exec_ok"]), exec_ok=b["exec_ok"], iters=b["iters"])
    return row


def run_experiment(dataset, gen, conditions=("A", "B_off", "B_on"), tau=0.05, imax=800, progress=False, on_result=None):
    import sys
    out = []
    for i, case in enumerate(dataset):
        row = run_case(case, gen, conditions, tau, imax)
        out.append(row)
        if on_result is not None:
            on_result(row)
        if progress:
            sys.stdout.write("\r  실험 %d/%d" % (i + 1, len(dataset))); sys.stdout.flush()
    if progress:
        sys.stdout.write("\n")
    return out


if __name__ == "__main__":
    import argparse, json
    ap = argparse.ArgumentParser(description="A vs B 실험 실행 → results.jsonl")
    ap.add_argument("--dataset", default="data/dataset.jsonl")
    ap.add_argument("--model", default="gemma4:12b", help="Ollama 모델명")
    ap.add_argument("--out", default="data/results.jsonl")
    ap.add_argument("--tau", type=float, default=0.05)
    ap.add_argument("--imax", type=int, default=800)
    ap.add_argument("--limit", type=int, default=0, help="앞 N건만(빠른 점검). 0=전체")
    ap.add_argument("--mock", action="store_true", help="모델 없이 더미 gen으로 파이프라인 점검")
    a = ap.parse_args()
    data = [json.loads(l) for l in open(a.dataset, encoding="utf-8") if l.strip()]
    if a.limit:
        data = data[:a.limit]
    if a.mock:
        gen = lambda p: '{"goals":[]}'
    else:
        from core.slm import load_ollama
        gen = load_ollama(a.model)
    rf = open(a.out, "w", encoding="utf-8")

    def _save(row):                              # 결과가 나올 때마다 즉시 저장(중단해도 보존)
        rf.write(json.dumps(row, ensure_ascii=False) + "\n"); rf.flush()

    res = run_experiment(data, gen, tau=a.tau, imax=a.imax, progress=True, on_result=_save)
    rf.close()
    print("결과 %d건 → %s" % (len(res), a.out))
    from experiment.analyze import summary
    print("요약:", summary(res))
    print("분석: PYTHONPATH=code python3 -m experiment.analyze --results %s" % a.out)
