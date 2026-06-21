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


def run(per_bucket, seed0=0, imax=1600, chunk=15, out="data/v3", cells=None, max_draws=400, progress=True):
    cells = cells or DEFAULT_CELLS
    if progress:
        print(f"생성 시작: {len(cells)}셀 × 버킷당 {per_bucket} (목표 {len(cells)*3*per_bucket}건), imax={imax}, max_draws={max_draws}")
    recs = generate(cells, per_bucket=per_bucket, seed0=seed0, imax=imax, max_draws=max_draws, progress=progress)
    write_dataset(recs, os.path.join(out, "cases.jsonl"))
    rdir = os.path.join(out, "render"); os.makedirs(rdir, exist_ok=True)
    batches = build_batches(recs, chunk)
    for i, b in enumerate(batches, 1):
        with open(os.path.join(rdir, f"batch_{i:02d}.txt"), "w", encoding="utf-8") as f:
            f.write(b)
    return recs, batches


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-bucket", type=int, required=True, help="버킷당 케이스 수(크기 결정). 총량=셀수×3×이값")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--imax", type=int, default=1600)
    ap.add_argument("--chunk", type=int, default=30)
    ap.add_argument("--max-draws", type=int, default=400)
    ap.add_argument("--out", default="data/v3")
    a = ap.parse_args()
    recs, batches = run(a.per_bucket, a.seed, a.imax, a.chunk, a.out, max_draws=a.max_draws)
    from collections import Counter
    print(f"생성 {len(recs)}건  버킷 {dict(Counter(r['bucket'] for r in recs))}")
    