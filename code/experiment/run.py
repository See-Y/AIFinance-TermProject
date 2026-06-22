# -*- coding: utf-8 -*-
"""실험 오케스트레이션: dataset(각 case = nl + gold_Y) × {A, B_off, B_on} → 결과 행.
gen은 주입형(prompt->str). 실제는 Ollama Gemma4-12B, 테스트는 mock.
"""
import os
import json

_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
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
    b_off = None
    if "B_off" in conditions:
        b_off = run_b(nl, gen, self_correct=False, imax=imax)
        row["B_off"] = dict(_scored(b_off["answer"], gold, tau, b_off["exec_ok"]),
                            exec_ok=b_off["exec_ok"], iters=b_off["iters"])
    if "B_on" in conditions:
        if b_off is not None and b_off["exec_ok"]:
            b_on = b_off                     # 첫 시도 성공 → 자가수정 결과 동일 → LLM·DP 재실행 생략
        else:
            b_on = run_b(nl, gen, self_correct=True, imax=imax)
        row["B_on"] = dict(_scored(b_on["answer"], gold, tau, b_on["exec_ok"]),
                           exec_ok=b_on["exec_ok"], iters=b_on["iters"])
    return row


def run_experiment(dataset, gen, conditions=("A", "B_off", "B_on"), tau=0.05, imax=800,
                   progress=False, on_result=None, workers=1):
    import sys
    out = []
    n = len(dataset)
    done = [0]

    def _emit(row):                          # 메인 스레드에서 순차 호출(저장·진행도 안전)
        out.append(row)
        if on_result is not None:
            on_result(row)
        done[0] += 1
        if progress:
            sys.stdout.write("\r  실험 %d/%d" % (done[0], n)); sys.stdout.flush()

    if workers and workers > 1:              # 케이스 병렬(LLM 대기와 DP 계산 겹침)
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=workers) as ex:
            for row in ex.map(lambda c: run_case(c, gen, conditions, tau, imax), dataset):
                _emit(row)
    else:
        for case in dataset:
            _emit(run_case(case, gen, conditions, tau, imax))
    if progress:
        sys.stdout.write("\n")
    return out


def _done_ids(path):
    ids = set()
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                ids.add(json.loads(line)["id"])
            except Exception:
                pass
    return ids


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="A vs B 실험 실행 → results.jsonl (재개 가능)")
    ap.add_argument("--dataset", default=os.path.join(_DATA, "dataset.jsonl"))
    ap.add_argument("--model", default="gemma4:12b", help="Ollama 모델명")
    ap.add_argument("--out", default=os.path.join(_DATA, "results.jsonl"))
    ap.add_argument("--tau", type=float, default=0.05)
    ap.add_argument("--imax", type=int, default=800)
    ap.add_argument("--limit", type=int, default=0, help="앞 N건만(빠른 점검). 0=전체")
    ap.add_argument("--mock", action="store_true", help="모델 없이 더미 gen으로 파이프라인 점검")
    ap.add_argument("--fresh", action="store_true", help="기존 results.jsonl 무시하고 새로(기본=재개)")
    ap.add_argument("--workers", type=int, default=1, help="동시 처리 케이스 수(병렬). Ollama 부하 보며 2~4 권장")
    a = ap.parse_args()
    data = [json.loads(l) for l in open(a.dataset, encoding="utf-8") if l.strip()]
    if a.limit:
        data = data[:a.limit]
    done = set() if a.fresh else _done_ids(a.out)
    todo = [c for c in data if c.get("id") not in done]
    print("dataset %d건 | 이미 완료 %d | 이번 실행 %d" % (len(data), len(done), len(todo)))
    if a.mock:
        gen = lambda p: '{"goals":[]}'
    else:
        from core.slm import load_ollama
        gen = load_ollama(a.model)
    rf = open(a.out, "w" if a.fresh else "a", encoding="utf-8")

    def _save(row):                              # 결과가 나올 때마다 즉시 저장(중단/재개 안전)
        rf.write(json.dumps(row, ensure_ascii=False) + "\n"); rf.flush()

    run_experiment(todo, gen, tau=a.tau, imax=a.imax, progress=True, on_result=_save, workers=a.workers)
    rf.close()
    print("→ %s (재실행하면 새로 들어온 케이스만 이어서 처리)" % a.out)
    print("분석: PYTHONPATH=code python3 -m experiment.analyze --results %s" % a.out)
    print("분석: PYTHONPATH=code python3 -m experiment.analyze --results %s" % a.out)
