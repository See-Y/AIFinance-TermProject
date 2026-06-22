# -*- coding: utf-8 -*-
"""LLM 원시 텍스트(여러 {id,nl} 객체, 순서·줄바꿈 무관) → 자동 매칭 → nl_in 저장 → dataset.jsonl 재생성.
모델명을 함께 받아 라벨링한다. **이미 NL이 있는 id는 건너뛰고(기존 유지), 없는 것만 채운다**(--overwrite로 강제).

실행:
  PYTHONPATH=code python3 -m dataset.collect reply.txt Gemini Pro 3.1
  PYTHONPATH=code python3 -m dataset.collect reply.txt "gemma4:12b" --overwrite
"""
import argparse
import json
import os
import re

_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def parse_text(text):
    """텍스트에서 {id,nl} 객체를 전부 추출(순서·공백·잡텍스트 무관). id→nl dict."""
    out = {}
    for m in re.findall(r"\{[^{}]*\}", text, re.S):
        try:
            o = json.loads(m)
        except Exception:
            continue
        if isinstance(o, dict) and "id" in o and "nl" in o and str(o.get("nl", "")).strip():
            out[str(o["id"])] = str(o["nl"]).strip()
    return out


def _safe(name):
    return re.sub(r"[^0-9A-Za-z._-]+", "_", str(name)).strip("_") or "model"


def _read_jsonl(path):
    d = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
                d[str(o["id"])] = o["nl"]
            except Exception:
                pass
    return d


def _all_ids(nl_dir):
    """nl_in 전체 파일에서 이미 NL이 있는 id 집합."""
    ids = set()
    if os.path.isdir(nl_dir):
        for fn in os.listdir(nl_dir):
            if fn.endswith((".jsonl", ".json", ".txt")):
                ids.update(_read_jsonl(os.path.join(nl_dir, fn)).keys())
    return ids


def collect(text, nl_dir, model="unknown", overwrite=False):
    """파싱 → 이미 NL 있는 id는 건너뛰고(없는 것만) nl_dir/<모델>.jsonl 에 저장.
    반환: (added{id:nl}, skipped, path)."""
    parsed = parse_text(text)
    os.makedirs(nl_dir, exist_ok=True)
    path = os.path.join(nl_dir, _safe(model) + ".jsonl")
    existing = set() if overwrite else _all_ids(nl_dir)
    own = _read_jsonl(path)
    added, skipped = {}, 0
    for cid, nl in parsed.items():
        if cid in existing:                 # 어느 모델이든 이미 NL 있음 → 무시(기존 유지)
            skipped += 1
            continue
        added[cid] = nl
    own.update(added)
    with open(path, "w", encoding="utf-8") as f:
        for i, nl in own.items():
            f.write(json.dumps({"id": i, "nl": nl, "model": model}, ensure_ascii=False) + "\n")
    return added, skipped, path


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="LLM 원시 텍스트 → nl_in(모델 라벨, 기존 유지) + dataset.jsonl 재생성")
    ap.add_argument("infile", help="LLM 응답 텍스트 파일")
    ap.add_argument("model", nargs="+", help="NL 생성 모델명 (예: Gemini Pro 3.1)")
    ap.add_argument("--nl-dir", default=os.path.join(_DATA, "nl_in"))
    ap.add_argument("--cases", default=os.path.join(_DATA, "cases.jsonl"))
    ap.add_argument("--out", default=os.path.join(_DATA, "dataset.jsonl"))
    ap.add_argument("--overwrite", action="store_true", help="이미 NL 있는 id도 이 모델 것으로 덮어씀")
    ap.add_argument("--no-ingest", action="store_true", help="dataset.jsonl 재생성 생략")
    a = ap.parse_args()
    model = " ".join(a.model)
    text = open(a.infile, encoding="utf-8").read()
    added, skipped, path = collect(text, a.nl_dir, model, overwrite=a.overwrite)
    print("모델 '%s' | 신규 %d건 추가 | 이미 NL있어 건너뜀 %d건 → %s" % (model, len(added), skipped, path))
    if not a.no_ingest:
        from dataset.ingest import ingest
        st = ingest(a.cases, a.nl_dir, a.out)
        print("dataset: 전체케이스 %d | NL매칭 %d | 미수령 %d | cases없는잉여 %d → %s"
              % (st["total"], st["matched"], st["missing"], st["extra"], a.out))
        if st["extra"]:
            print("  ⚠ cases에 없는 id:", st["extra_ids"][:10])
