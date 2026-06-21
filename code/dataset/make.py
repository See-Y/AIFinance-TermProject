# -*- coding: utf-8 -*-
"""1단계: 균형 데이터셋 생성(증분 저장 + 재개). 배치 프롬프트는 dataset.batches로 분리(병렬·재개).
실행: PYTHONPATH=code python3 -m dataset.make --per-bucket 3
  - 중단 후 다시 실행하면 cases.jsonl을 읽어 이미 채운 셀은 건너뛰고 이어붙인다(--fresh로 새로).
  - 생성 중에도 dataset.batches/ingest/experiment.run을 병렬로 돌릴 수 있다.
2-tier: 검색 --search-imax / 채택 --final-imax (P_full은 MC).
"""
import argparse
import json
import os
from dataset.build import build_cases, DEFAULT_CELLS

_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")

_BMAP = {"f": "feasible", "b": "borderline", "i": "infeasible"}


def _load_counts(cases_path):
    """기존 cases.jsonl에서 셀별 버킷 카운트 복원(재개용). id 형식 'name-<f/b/i><n>'."""
    counts = {}
    if not os.path.exists(cases_path):
        return counts
    for line in open(cases_path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            cid = json.loads(line)["id"]
        except Exception:
            continue
        name, _, tag = cid.rpartition("-")
        if not name or not tag:
            continue
        bucket = _BMAP.get(tag[0])
        if bucket:
            counts.setdefault(name, {"feasible": 0, "borderline": 0, "infeasible": 0})
            counts[name][bucket] += 1
    return counts


def make_dataset(per_bucket, seed0=0, search_imax=300, final_imax=800,
                 out=None, cells=None, max_draws=400, progress=True, resume=True):
    cells = cells or DEFAULT_CELLS
    out = out or _DATA
    os.makedirs(out, exist_ok=True)
    cases_path = os.path.join(out, "cases.jsonl")
    init_counts = _load_counts(cases_path) if (resume and os.path.exists(cases_path)) else {}
    if progress:
        have = sum(sum(v.values()) for v in init_counts.values())
        print("생성: %d셀 × 버킷당 %d (목표 %d건). 기존 %d건 이어서%s. 검색imax=%d 최종imax=%d"
              % (len(cells), per_bucket, len(cells) * 3 * per_bucket, have,
                 "" if init_counts else "(새로)", search_imax, final_imax))
    fh = open(cases_path, "a" if init_counts else "w", encoding="utf-8")

    def _save(rec):
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n"); fh.flush()

    recs = build_cases(cells, per_bucket=per_bucket, seed0=seed0, search_imax=search_imax,
                       final_imax=final_imax, max_draws=max_draws, progress=progress,
                       on_record=_save, init_counts=init_counts)
    fh.close()
    return recs


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="균형 데이터셋 생성(증분·재개)")
    ap.add_argument("--per-bucket", type=int, default=3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--search-imax", type=int, default=300)
    ap.add_argument("--final-imax", type=int, default=800)
    ap.add_argument("--max-draws", type=int, default=400)
    ap.add_argument("--out", default=_DATA)
    ap.add_argument("--fresh", action="store_true", help="기존 cases.jsonl 무시하고 새로 시작")
    a = ap.parse_args()
    recs = make_dataset(a.per_bucket, a.seed, a.search_imax, a.final_imax, a.out,
                        max_draws=a.max_draws, resume=not a.fresh)
    print("이번 실행 신규 %d건 → %s/cases.jsonl" % (len(recs), a.out))
    print("다음: PYTHONPATH=code python3 -m dataset.batches   (생성 중에도 반복 실행 가능)")
