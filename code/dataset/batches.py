# -*- coding: utf-8 -*-
"""아직 NL을 받지 않은 케이스만 골라 LLM 투입용 배치 프롬프트를 emit (증분·재개).

병렬 워크플로: make가 cases.jsonl을 계속 키우는 동안, 이걸 반복 실행해 *새로 나온* 케이스의
배치만 뽑아 LLM에 넣는다. 이미 nl_in에 답이 있거나 이미 배치로 내보낸 id는 건너뛴다.
실행: PYTHONPATH=code python3 -m dataset.batches --cases data/cases.jsonl --nl-dir data/nl_in --render-dir data/render --chunk 30
"""
import argparse
import glob
import json
import os
import re
from dataset.render_prompt import batch_prompt

_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def build_batches(records, chunk=30):
    """records → 배치 프롬프트 문자열 리스트(각 chunk개)."""
    chunks = [records[i:i + chunk] for i in range(0, len(records), chunk)] or [[]]
    n = len(chunks)
    return [batch_prompt(c, i + 1, n) for i, c in enumerate(chunks)]


def _ids_in_dir(nl_dir):
    ids = set()
    if not os.path.isdir(nl_dir):
        return ids
    for fn in glob.glob(os.path.join(nl_dir, "*")):
        if not fn.endswith((".jsonl", ".json", ".txt")):
            continue
        for line in open(fn, encoding="utf-8"):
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
            if isinstance(o, dict) and "id" in o:
                ids.add(str(o["id"]))
    return ids


def pending(cases_path, nl_dir, render_dir):
    """NL 미수령 + 미배치 케이스 목록."""
    cases = [json.loads(l) for l in open(cases_path, encoding="utf-8") if l.strip()]
    done = _ids_in_dir(nl_dir)
    bpath = os.path.join(render_dir, "batched_ids.txt")
    batched = set(open(bpath, encoding="utf-8").read().split()) if os.path.exists(bpath) else set()
    return [c for c in cases if str(c["id"]) not in done and str(c["id"]) not in batched]


def emit(cases_path="data/cases.jsonl", nl_dir="data/nl_in", render_dir="data/render", chunk=30):
    todo = pending(cases_path, nl_dir, render_dir)
    if not todo:
        return []
    os.makedirs(render_dir, exist_ok=True)
    start = len(glob.glob(os.path.join(render_dir, "batch_*.txt"))) + 1   # 기존 배치 이어서 번호
    chunks = [todo[i:i + chunk] for i in range(0, len(todo), chunk)]
    written = []
    for k, c in enumerate(chunks):
        idx = start + k
        p = os.path.join(render_dir, "batch_%02d.txt" % idx)
        with open(p, "w", encoding="utf-8") as f:
            f.write(batch_prompt(c, idx, idx))
        written.append(p)
    with open(os.path.join(render_dir, "batched_ids.txt"), "a", encoding="utf-8") as f:
        for c in todo:
            f.write(str(c["id"]) + "\n")
    return written


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="NL 미수령 케이스 → 배치 프롬프트 emit(증분)")
    ap.add_argument("--cases", default=os.path.join(_DATA, "cases.jsonl"))
    ap.add_argument("--nl-dir", default=os.path.join(_DATA, "nl_in"))
    ap.add_argument("--render-dir", default=os.path.join(_DATA, "render"))
    ap.add_argument("--chunk", type=int, default=30)
    a = ap.parse_args()
    w = emit(a.cases, a.nl_dir, a.render_dir, a.chunk)
    if w:
        print("새 배치 %d개 → %s" % (len(w), a.render_dir))
        for p in w:
            print("  ", p)
        print("이 배치들을 LLM에 넣어 {\"id\",\"nl\"} JSONL을 %s 에 저장 → dataset.ingest → experiment.run --resume" % a.nl_dir)
    else:
        print("emit할 새 케이스 없음(모두 배치됨/NL수령). cases.jsonl이 더 자라면 다시 실행.")
