# -*- coding: utf-8 -*-
"""LLM 원시출력 → JSON 관대 파싱(코드펜스·잡텍스트 허용)."""
import json
import re


def extract_json(raw):
    if not isinstance(raw, str):
        return None
    s = raw.strip()
    s = re.sub(r"^```[a-zA-Z]*\n?", "", s)
    s = re.sub(r"\n?```$", "", s).strip()
    try:
        return json.loads(s)
    except Exception:
        pass
    m = re.search(r"(\{.*\}|\[.*\])", s, re.S)
    if m:
        try:
            return json.loads(m.group(0))
        except Exception:
            return None
    return None
