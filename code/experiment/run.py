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


def run_experiment(dataset, gen, conditions=("A", "B_off", "B_on"), tau=0.05, imax=800, progress=False):
    import sys
    out = []
    for i, case in enumerate(dataset):
        out.append(run_case(case, gen, conditions, tau, imax))
        if progress:
            sys.stdout.write("\r  실험 %d/%d" % (i + 1, len(dataset))); sys.stdout.flush()
    if progress:
        sys.stdout.write("\n")
    return out
