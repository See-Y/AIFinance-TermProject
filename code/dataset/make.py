# -*- coding: utf-8 -*-
"""1단계: 균형 데이터셋 + LLM 투입용 배치 프롬프트 생성.
실행: PYTHONPATH=code python3 -m dataset.make --per-bucket 3 --chunk 30
2-tier: 검색은 --search-imax(저해상도, E_ratio만), 채택본은 --final-imax(E_ratio 격자 + P_full MC).
"""
import argparse
import json
import os
from dataset.build import build_cases, write_dataset, DEFAULT_CELLS
from dataset.render_prompt import batch_prompt


def build_batches(records, chunk=15):
    chunks = [records[i:i + chunk] for i in range(0, len(records), chunk)] or [[]]
    n = len(chunks)
    return [batch_prompt(c, i + 1, n) for i, c in enumerate(chunks)]


def make_dataset(per_bucket, seed0=0, search_imax=300, final_imax=800, chunk=15,
        out="data", cells=None, max_draws=400, progress=True):
    cells = cells or DEFAULT_CELLS
    if progress:
        print("생성 시작: %d셀 × 버킷당 %d (목표 %d건), 검색imax=%d 최종imax=%d, max_draws=%d"
              % (len(cells), per_bucket, len(cells) * 3 * per_bucket, search_imax, final_imax, max_draws))
    os.makedirs(out, exist_ok=True)
    cases_fh = open(os.path.join(out, "cases.jsonl"), "w", encoding="utf-8")

    def _save(rec):                              # 케이스가 나올 때마다 즉시 저장(중단해도 보존)
        cases_fh.write(json.dumps(rec, ensure_ascii=False) + "\n"); cases_fh.flush()

    recs = build_cases(cells, per_bucket=per_bucket, seed0=seed0, search_imax=search_imax,
                    final_imax=final_imax, max_draws=max_draws, progress=progress, on_record=_save)
    cases_fh.close()
    rdir = os.path.join(out, "render")
    os.makedirs(rdir, exist_ok=True)
    batches = build_batches(recs, chunk)
    for i, b in enumerate(batches, 1):
        with open(os.path.join(rdir, "batch_%02d.txt" % i), "w", encoding="utf-8") as f:
            f.write(b)
    return recs, batches


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-bucket", type=int, default=3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--search-imax", type=int, default=300, help="거부표집 검색 격자(E_ratio만)")
    ap.add_argument("--final-imax", type=int, default=800, help="채택본 최종 격자(E_ratio). P_full은 MC")
    ap.add_argument("--chunk", type=int, default=30)
    ap.add_argument("--max-draws", type=int, default=400)
    ap.add_argument("--out", default="data")
    a = ap.parse_args()
    recs, batches = make_dataset(a.per_bucket, a.seed, a.search_imax, a.final_imax, a.chunk, a.out, max_draws=a.max_draws)
    from collections import Counter
    print("생성 %d건  버킷 %s" % (len(recs), dict(Counter(r["bucket"] for r in recs))))
    print("→ %s/cases.jsonl  +  %s/render/batch_*.txt (%d개)" % (a.out, a.out, len(batches)))
    print("다음: batch_*.txt를 LLM에 붙여넣어 JSONL 응답을 data/nl_in/ 에 저장 → ingest 실행")
