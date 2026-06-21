# -*- coding: utf-8 -*-
"""LLM이 뱉은 원시 텍스트(여러 {id,nl} 객체, 순서·줄바꿈 무관)를 받아 자동 매칭 → nl_in 저장 → dataset.jsonl 재생성.

LLM은 JSONL 형식·순서를 안 지키고 한 줄에 객체들을 공백으로 붙여 주기도 한다.
이 도구는 텍스트 어디에 있든 {"id":..,"nl":..} 를 전부 긁어 id로 매칭한다.

실행:
  PYTHONPATH=code python3 -m dataset.collect reply.txt          # 파일에서
  ... | PYTHONPATH=code python3 -m dataset.collect              # 표준입력(붙여넣고 Ctrl-D)
"""
import argparse
import json
import os
import re
import sys

_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def parse_text(text):
    """텍스트에서 {id,nl} 객체를 전부 추출(순서·공백·잡텍스트 무관). id→nl dict."""
    out = {}
    for m in re.findall(r"\{[^{}]*\}", text, re.S):     # nl 안에 중괄호 없다고 가정
        try:
            o = json.loads(m)
        except Exception:
            continue
        if isinstance(o, dict) and "id" in o and "nl" in o and str(o.get("nl", "")).strip():
            out[str(o["id"])] = str(o["nl"]).strip()
    return out


def collect(text, nl_dir, source="collected"):
    """파싱 결과를 nl_dir/<source>.jsonl 에 기존 것과 병합 저장(id 기준, 새 값 우선)."""
    parsed = parse_text(text)
    os.makedirs(nl_dir, exist_ok=True)
    path = os.path.join(nl_dir, source + ".jsonl")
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
            f.write(json.dumps({"id": i, "nl": nl}, ensure_ascii=False) + "\n")
    return parsed, path


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="LLM 원시 텍스트 → nl_in 자동 매칭 + dataset.jsonl 재생성")
    ap.add_argument("infile", nargs="?", help="LLM 응답 텍스트 파일(생략 시 표준입력)")
    ap.add_argument("--nl-dir", default=os.path.join(_DATA, "nl_in"))
    ap.add_argument("--cases", default=os.path.join(_DATA, "cases.jsonl"))
    ap.add_argument("--out", default=os.path.join(_DATA, "dataset.jsonl"))
    ap.add_argument("--source", default="collected", help="nl_in 저장 파일명(기본 collected)")
    ap.add_argument("--no-ingest", action="store_true", help="dataset.jsonl 재생성 생략")
    a = ap.parse_args()
    text = open(a.infile, encoding="utf-8").read() if a.infile else sys.stdin.read()
    parsed, path = collect(text, a.nl_dir, a.source)
    print("파싱 %d건 → %s" % (len(parsed), path))
    if not a.no_ingest:
        from dataset.ingest import ingest
        st = ingest(a.cases, a.nl_dir, a.out)
        print("dataset: 전체케이스 %d | NL매칭 %d | 미수령 %d | cases에 없는 잉여 %d → %s"
              % (st["total"], st["matched"], st["missing"], st["extra"], a.out))
        if st["extra"]:
            print("  ⚠ cases에 없는 id(LLM 환각?):", st["extra_ids"][:10])
