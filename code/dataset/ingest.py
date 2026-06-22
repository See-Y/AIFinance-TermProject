# -*- coding: utf-8 -*-
"""3단계: LLM이 생성한 NL(JSONL) + cases.jsonl → 토탈 데이터셋 dataset.jsonl.
여러 LLM 결과를 nl_in/ 폴더에 모으면 파일명을 source로 태깅해 병합.
실행: PYTHONPATH=code python3 -m dataset.ingest --cases data/cases.jsonl --nl-dir data/nl_in --out data/dataset.jsonl
"""
import argparse
import json
import os
import re

_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def parse_nl_file(path):
    """관대한 파서: 코드펜스/잡텍스트 무시, 줄마다 {id,nl} 추출."""
    out = {}
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("```"):
            continue
        obj = None
        try:
            obj = json.loads(line)
        except Exception:
            m = re.search(r"\{.*\}", line)
            if m:
                try:
                    obj = json.loads(m.group(0))
                except Exception:
                    obj = None
        if isinstance(obj, dict) and "id" in obj and "nl" in obj and str(obj["nl"]).strip():
            out[str(obj["id"])] = str(obj["nl"]).strip()
    return out


def _records(path):
    """파일에서 {id, nl, model?} 레코드 추출(관대)."""
    recs = []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("```"):
            continue
        o = None
        try:
            o = json.loads(line)
        except Exception:
            m = re.search(r"\{.*\}", line)
            if m:
                try:
                    o = json.loads(m.group(0))
                except Exception:
                    o = None
        if isinstance(o, dict) and "id" in o and "nl" in o and str(o["nl"]).strip():
            recs.append((str(o["id"]), str(o["nl"]).strip(), o.get("model")))
    return recs


def ingest(cases_path, nl_dir, out_path):
    cases = {}
    for line in open(cases_path, encoding="utf-8"):
        line = line.strip()
        if line:
            r = json.loads(line); cases[r["id"]] = r
    nl = {}
    if os.path.isdir(nl_dir):
        for fn in sorted(os.listdir(nl_dir)):
            if fn.endswith((".jsonl", ".json", ".txt")):
                for cid, text, model in _records(os.path.join(nl_dir, fn)):
                    if cid not in nl:                 # 기존 유지(덮어쓰지 않음)
                        nl[cid] = (text, model or fn)
    rows, matched, missing = [], 0, 0
    for cid, r in cases.items():
        if cid in nl:
            text, src = nl[cid]; matched += 1
            rows.append({"id": cid, "nl": text, "source": src,
                         "gold_schema": r["gold_schema"], "gold_Y": r["gold_Y"],
                         "factor_tags": r["factor_tags"], "bucket": r["bucket"]})
        else:
            missing += 1
    extra = sorted(set(nl) - set(cases))
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return {"total": len(cases), "matched": matched, "missing": missing,
            "extra": len(extra), "extra_ids": extra}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default=os.path.join(_DATA, "cases.jsonl"))
    ap.add_argument("--nl-dir", default=os.path.join(_DATA, "nl_in"))
    ap.add_argument("--out", default=os.path.join(_DATA, "dataset.jsonl"))
    a = ap.parse_args()
    st = ingest(a.cases, a.nl_dir, a.out)
    print(f"토탈 {st['total']}  매칭 {st['matched']}  누락 {st['missing']}  잉여 {st['extra']}")
    if st["missing"]:
        print("⚠ 누락(NL 없는 케이스) 있음 — 해당 batch 재생성 필요")
    if st["extra"]:
        print("⚠ 잉여 id(케이스에 없음):", st["extra_ids"][:10])
    print("→", a.out)
