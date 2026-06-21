# -*- coding: utf-8 -*-
"""자동 데이터셋 생성기 (EXPERIMENT_PLAN §6.3): 표집→DP gold→버킷→거부표집 1:1:1.
NL은 외부 생성(각 레코드 render_prompt). 실행: PYTHONPATH=code python3 -m v3.casegen.build
"""
import json
import os
import numpy as np
from v3.casegen.sample import sample_schema
from v3.casegen.to_dp import gold
from v3.casegen.render_prompt import render_prompt

STYLE_BANK = ["구어체", "격식체", "오타 섞임", "이모지 사용", "단위혼용(만/억)",
              "생략·다중질문", "짧고 무뚝뚝", "장황한 사연체"]


def bucket_of(goals):
    e = min(g["E_ratio"] for g in goals)        # 가장 빡센 목표의 기대충족비율
    return "feasible" if e >= 0.95 else ("infeasible" if e < 0.70 else "borderline")


def _record(cid, schema, goals, factors, style, bucket):
    gy = [{"label": g["label"], "priority": g["priority"],
           "E_ratio": round(g["E_ratio"], 3), "P_full": round(g["P_full"], 3)} for g in goals]
    return {"id": cid, "gold_schema": schema, "gold_Y": gy, "factor_tags": factors,
            "style_tags": [style], "bucket": bucket, "render_prompt": render_prompt(schema, style)}


def generate(cells, per_bucket=3, seed0=0, imax=600, max_draws=300):
    """cells = [(name, factors), ...]. 셀마다 버킷별 per_bucket개 채울 때까지 거부표집."""
    records = []
    for ci, (name, factors) in enumerate(cells):
        counts = {"feasible": 0, "borderline": 0, "infeasible": 0}
        draw = 0
        while min(counts.values()) < per_bucket and draw < max_draws:
            rng = np.random.default_rng([seed0, ci, draw])
            draw += 1
            schema = sample_schema(factors, rng)
            goals = gold(schema, imax=imax)["goals"]
            b = bucket_of(goals)
            if counts[b] >= per_bucket:
                continue
            counts[b] += 1
            style = str(rng.choice(STYLE_BANK))
            cid = "%s-%s%d" % (name, b[0], counts[b])
            records.append(_record(cid, schema, goals, factors, style, b))
    return records


def write_dataset(records, path="data/v3/cases.jsonl"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return path


# 본 데이터셋 셀(요인 격자). 필요 시 확장.
DEFAULT_CELLS = [
    ("g1", {"n_goals": 1, "locked": 0, "expenses": 1, "pref": "none"}),
    ("g2L1", {"n_goals": 2, "locked": 1, "expenses": 2, "pref": "none"}),
    ("g3L2", {"n_goals": 3, "locked": 2, "expenses": 4, "pref": "none"}),
    ("prefS", {"n_goals": 1, "locked": 0, "expenses": 1, "pref": "some"}),
    ("prefA", {"n_goals": 2, "locked": 1, "expenses": 2, "pref": "all"}),
]

if __name__ == "__main__":
    recs = generate(DEFAULT_CELLS, per_bucket=2, seed0=0, imax=600)
    p = write_dataset(recs)
    from collections import Counter
    print("생성:", len(recs), "건  버킷", dict(Counter(r["bucket"] for r in recs)), "→", p)
