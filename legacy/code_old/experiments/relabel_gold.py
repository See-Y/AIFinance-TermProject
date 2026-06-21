# -*- coding: utf-8 -*-
"""gold 라벨 재생성 (엔진 파라미터 변경 후 필수).

배경: nl.jsonl / adversarial.jsonl의 정답(class, verdicts)은 gold_dsl을 '엔진'에 통과시켜
만든 값이다. calibrate.py로 엔진 파라미터(mu/Sigma)를 바꾸면 이 정답이 옛 엔진 기준이라
어긋난다 → 실험 전에 라벨만 새 엔진으로 재계산해야 한다(NL 발화는 그대로 보존; Opus 생성물
재생성 불필요).

동작: 각 레코드의 gold_dsl을 parse → diagnose(recourse=False) → primary=class, 전체=verdicts.
  - "정보부족"(abstain) 등 엔진 3분류가 아닌 라벨은 건드리지 않는다(어드버서리얼 abstain 테스트).
  - 원본은 *.bak로 백업 후 제자리 덮어쓰기.
  - 바뀐 라벨 수를 리포트(E5 민감도상 소수만 바뀌는 게 정상).

실행(캘리브레이션 후):
    python experiments/relabel_gold.py
"""
import os
import sys
import json
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "code"))
from v2.parser import parse_dsl
from v2.engine import diagnose
from v2 import config

ENGINE_VERDICTS = ("달성가능", "조건부가능", "비현실적")
DATA = os.path.join(HERE, "..", "data", "v2")
FILES = ["nl.jsonl", "adversarial.jsonl"]


def _labels_from_gold(gold_dsl):
    """gold_dsl → (class=primary verdict, verdicts=[goal별])."""
    res = diagnose(parse_dsl(gold_dsl), recourse=False)
    goals = res.get("goals", [])
    if not goals:
        return None, None
    primary = min(goals, key=lambda g: g["priority"] if g["priority"] else 999)
    return primary["verdict"], [g["verdict"] for g in goals]


def relabel_file(path, write=True):
    recs = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    changed, skipped = 0, 0
    for r in recs:
        if r.get("class") not in ENGINE_VERDICTS or not r.get("gold_dsl"):
            skipped += 1          # abstain/정보부족 등은 보존
            continue
        cls, vds = _labels_from_gold(r["gold_dsl"])
        if cls is None:
            skipped += 1
            continue
        if cls != r.get("class") or vds != r.get("verdicts"):
            changed += 1
        r["class"], r["verdicts"] = cls, vds
    if write:
        shutil.copyfile(path, path + ".bak")
        with open(path, "w", encoding="utf-8") as f:
            for r in recs:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    dist = dict(Counter(r["class"] for r in recs))
    return {"n": len(recs), "changed": changed, "skipped": skipped, "class_dist": dist}


def main():
    print("엔진 캘리브레이션:", "ON(calibrated)" if config.CALIBRATED else "OFF(placeholder)")
    for fn in FILES:
        path = os.path.join(DATA, fn)
        if not os.path.exists(path):
            print(f"  - {fn}: 없음(건너뜀)")
            continue
        st = relabel_file(path)
        print(f"  - {fn}: n={st['n']} | 바뀐 라벨 {st['changed']}개 | 보존(abstain 등) {st['skipped']}개")
        print(f"      class 분포: {st['class_dist']}  (백업: {fn}.bak)")
    print("완료. 이제 실험을 실행하세요(run_3arm / run_multiseed ...).")


if __name__ == "__main__":
    main()
