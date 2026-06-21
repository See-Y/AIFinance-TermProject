# -*- coding: utf-8 -*-
"""1단계: 균형 데이터셋 + LLM 투입용 배치 프롬프트 생성.
실행: PYTHONPATH=code python3 -m v3.casegen.generate --per-bucket 2 --chunk 15 --out data/v3
"""
import argparse
import os
from v3.casegen.build import generate, write_dataset, DEFAULT_CELLS
from v3.casegen.render_prompt import batch_prompt


def build_batches(records, chunk=15):
    chunks = [records[i:i + chunk] for i in range(0, len(records), chunk)] or [[]]
    n = len(chunks)
    return [batch_prompt(c, i + 1, n) for i, c in enumerate(chunks)]


def run(per_bucket=2, seed0=0, imax=600, chunk=15, out="data/v3", cells=None, max_draws=400):
    cells = cells or DEFAULT_CELLS
    recs = generate(cells, per_bucket=per_bucket, seed0=seed0, imax=imax, max_draws=max_draws)
    write_dataset(recs, os.path.join(out, "cases.jsonl"))
    rdir = os.path.join(out, "render"); os.makedirs(rdir, exist_ok=True)
    batches = build_batches(recs, chunk)
    for i, b in enumerate(batches, 1):
        with open(os.path.join(rdir, f"batch_{i:02d}.txt"), "w", encoding="utf-8") as f:
            f.write(b)
    return recs, batches


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-bucket", type=int, default=2)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--imax", type=int, default=600)
    ap.add_argument("--chunk", type=int, default=15)
    ap.add_argument("--max-draws", type=int, default=400)
    ap.add_argument("--out", default="data/v3")
    a = ap.parse_args()
    recs, batches = run(a.per_bucket, a.seed, a.imax, a.chunk, a.out, max_draws=a.max_draws)
    from collections import Counter
    print(f"생성 {len(recs)}건  버킷 {dict(Counter(r['bucket'] for r in recs))}")
    print(f"→ {a.out}/cases.jsonl  +  {a.out}/render/batch_*.txt ({len(batches)}개)")
    print("다음: batch_*.txt를 LLM에 붙여넣어 JSONL 응답을 data/v3/nl_in/ 에 저장 → ingest 실행")
