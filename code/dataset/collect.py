# -*- coding: utf-8 -*-
"""LLM 원시 텍스트(여러 {id,nl} 객체, 순서·줄바꿈 무관)를 받아 자동 매칭 → nl_in 저장 → dataset.jsonl 재생성.
모델명을 함께 받아 각 NL에 라벨링한다(다중 LLM 비교용).

실행:
  PYTHONPATH=code python3 -m dataset.collect reply.txt Gemini Pro 3.1
  PYTHONPATH=code python3 -m dataset.collect reply.txt "gemma4:12b"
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


def collect(text, nl_dir, model="unknown"):
    """파싱 결과를 nl_dir/<모델>.jsonl 에 병합 저장. 각 레코드에 model 라벨 포함."""
    parsed = parse_text(text)
    os.makedirs(nl_dir, exist_ok=True)
    path = os.path.join(nl_dir, _safe(model) + ".jsonl")
    merged = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
                merged[str(o["id"])] = o["nl"]
            except Exception:
                pass
    merged.update(parsed)
    with open(path, "w", encoding="utf-8") as f:
        for i, nl in merged.items():
            f.write(json.dumps({"id": i, "nl": nl, "model": model}, ensure_ascii=False) + "\n")
    return parsed, path


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="LLM 원시 텍스트 → nl_in(모델 라벨) + dataset.jsonl 재생성")
    ap.add_argument("infile", help="LLM 응답 텍스트 파일")
    ap.add_argument("model", nargs="+", help="NL 생성 모델명 (예: Gemini Pro 3.1)")
    ap.add_argument("--nl-dir", default=os.path.join(_DATA, "nl_in"))
    ap.add_argument("--cases", default=os.path.join(_DATA, "cases.jsonl"))
    ap.add_argument("--out", default=os.path.join(_DATA, "dataset.jsonl"))
    ap.add_argument("--no-ingest", action="store_true", help="dataset.jsonl 재생성 생략")
    a = ap.parse_args()
    model = " ".join(a.model)
    text = open(a.infile, encoding="utf-8").read()
    parsed, path = collect(text, a.nl_dir, model)
    print("모델 '%s' | 파싱 %d건 → %s" % (model, len(parsed), path))
    if not a.no_ingest:
        from dataset.ingest import ingest
        st = ingest(a.cases, a.nl_dir, a.out)
        print("dataset: 전체케이스 %d | NL매칭 %d | 미수령 %d | cases없는잉여 %d → %s"
              % (st["total"], st["matched"], st["missing"], st["extra"], a.out))
        if st["extra"]:
            print("  ⚠ cases에 없는 id:", st["extra_ids"][:10])
