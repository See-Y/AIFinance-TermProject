# -*- coding: utf-8 -*-
"""자동 데이터셋 생성기: 표집→DP gold→버킷→거부표집(최선노력). NL은 외부 생성.
2-tier 비용절감: 거부표집 검색은 저해상도+E_ratio만(p_full skip), 채택된 케이스만 최종 풀계산(E_ratio 격자 + P_full MC).
말투는 사전 enum이 아니라 NL 생성 시 LLM이 자유 다양화(render_prompt 지시).
"""
import itertools
import json
import os
import numpy as np
from dataset.sample import sample_schema
from dataset.gold import gold
from dataset.render_prompt import render_prompt

# 버킷 임계(E_ratio 밴드) — 조정 가능 파라미터. 채점 τ와 별개의 '난이도 분류'용.
BUCKET_FEASIBLE = 0.95
BUCKET_INFEASIBLE = 0.70


def bucket_of(goals, feasible=BUCKET_FEASIBLE, infeasible=BUCKET_INFEASIBLE):
    e = min(g["E_ratio"] for g in goals)        # 가장 빡센 목표의 기대충족비율
    return "feasible" if e >= feasible else ("infeasible" if e < infeasible else "borderline")


def _record(cid, schema, goals, factors, bucket):
    gy = [{"label": g["label"], "priority": g["priority"],
           "E_ratio": round(g["E_ratio"], 3), "P_full": round(g["P_full"], 3)} for g in goals]
    return {"id": cid, "gold_schema": schema, "gold_Y": gy, "factor_tags": factors,
            "bucket": bucket, "render_prompt": render_prompt(schema)}


def build_cases(cells, per_bucket=3, seed0=0, search_imax=300, final_imax=800, max_draws=300, progress=False, on_record=None, init_counts=None):
    """셀마다 버킷별 per_bucket개를 거부표집(최선노력).
    검색=search_imax+E_ratio만(p_full skip), 채택=final_imax+P_full MC."""
    import sys
    records = []
    ncell = len(cells)
    for ci, (name, factors) in enumerate(cells):
        counts = {"feasible": 0, "borderline": 0, "infeasible": 0}
        if init_counts:
            counts.update(init_counts.get(name, {}))
        draw = 0
        while min(counts.values()) < per_bucket and draw < max_draws:
            rng = np.random.default_rng([seed0, ci, draw])
            draw += 1
            schema = sample_schema(factors, rng)
            sgoals = gold(schema, imax=search_imax, p_full="skip")["goals"]
            b = bucket_of(sgoals)
            if counts[b] < per_bucket:
                counts[b] += 1
                cid = "%s-%s%d" % (name, b[0], counts[b])
                fgoals = gold(schema, imax=final_imax, p_full="mc")["goals"]
                records.append(_record(cid, schema, fgoals, factors, b))
                if on_record is not None:
                    on_record(records[-1])
            if progress:
                sys.stdout.write("\r  [%d/%d] %-9s draw %3d | 가능 %d 경계 %d 불가 %d (%d/%d)   "
                                 % (ci + 1, ncell, name, draw, counts["feasible"], counts["borderline"],
                                    counts["infeasible"], sum(counts.values()), per_bucket * 3))
                sys.stdout.flush()
        if progress:
            tail = " 일부 미달(예산 소진)" if min(counts.values()) < per_bucket else " 완료"
            sys.stdout.write("\r  [%d/%d] %-9s%s: %d/%d건 (draws %d) 가능 %d 경계 %d 불가 %d        \n"
                             % (ci + 1, ncell, name, tail, sum(counts.values()), per_bucket * 3, draw,
                                counts["feasible"], counts["borderline"], counts["infeasible"]))
    return records


def write_dataset(records, path="data/v3/cases.jsonl"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return path


# ── 실험 복잡도 설계(독립변수) = 네가 정한다. ──
LEVELS = {
    "n_goals":  [1, 2, 3, 4],            # 목표 수
    "locked":   [0, 1, 2],               # 잠금 정책계좌 수
    "expenses": [1, 2, 3],               # 고정지출 수
    "incomes":  [1, 2],                  # 수입원 수(본업 포함)
    "pref":     ["none", "some", "all"], # 선호자산 모드
}


def cells_from_levels(levels=LEVELS):
    """factor levels의 전조합(factorial) → 셀 목록. 셀 = 복잡도 한 칸."""
    cells = []
    for ng, lk, ex, ic, pf in itertools.product(levels["n_goals"], levels["locked"],
                                                levels["expenses"], levels["incomes"], levels["pref"]):
        cells.append(("g%dL%dE%dI%d%s" % (ng, lk, ex, ic, pf[0]),
                      {"n_goals": ng, "locked": lk, "expenses": ex, "incomes": ic, "pref": pf}))
    return cells


DEFAULT_CELLS = cells_from_levels()

# 실행 진입점은 generate.py(1단계)·ingest.py(3단계). 이 파일은 라이브러리.
