# -*- coding: utf-8 -*-
import pytest
from v2.ingest import ingest_paraphrases

SC = {"S1": {"id": "S1", "gold_dsl": "GOAL ...", "verdicts": ["달성가능"],
             "scenario": {"wealth": {"start": 5_000_000, "contrib": 800_000},
                          "goals": [{"label": "travel", "target": 4_000_000,
                                     "horizon_months": 12, "priority": 1}],
                          "expenses": []}}}


def test_accept_faithful_reject_drift():
    paras = [
        {"id": "S1", "utterance": "지금 500만원 있고 매달 80만원 모아 1년 안에 여행자금 400만원 목표예요"},
        {"id": "S1", "utterance": "지금 500만원 있고 매달 80만원 모아 여행자금 900만원 목표예요"},  # drift
    ]
    acc, rej = ingest_paraphrases(paras, SC)
    assert len(acc) == 1 and len(rej) == 1
    assert acc[0]["base_id"] == "S1" and acc[0]["gold_dsl"] == "GOAL ..."
    assert 4_000_000 in rej[0]["verify"]["missing"]
