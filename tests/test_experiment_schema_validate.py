# -*- coding: utf-8 -*-
import copy
import numpy as np
from experiment.schema_validate import schema_validate
from dataset.sample import sample_schema


def _valid():
    return sample_schema({"n_goals": 2, "locked": 1, "expenses": 2, "incomes": 1, "pref": "none"},
                         np.random.default_rng(1))


def test_sampled_schema_is_valid():
    assert schema_validate(_valid()) == []


def test_not_dict():
    assert schema_validate("nope")


def test_missing_goals():
    s = _valid(); s["goals"] = []
    assert any("goals" in e for e in schema_validate(s))


def test_bad_target():
    s = _valid(); s["goals"][0]["target"] = -5
    assert any("target" in e for e in schema_validate(s))


def test_duplicate_priority():
    s = _valid()
    for g in s["goals"]:
        g["priority"] = 1
    assert any("중복" in e for e in schema_validate(s))


def test_unknown_product():
    s = _valid()
    if not s["accounts_locked"]:
        s["accounts_locked"] = [{"product": "ghost", "tier": "일반", "balance_start": 0, "contributions": []}]
    else:
        s["accounts_locked"][0]["product"] = "ghost"
    assert any("미존재" in e for e in schema_validate(s))


def test_contribution_cap_exceeded():
    s = sample_schema({"n_goals": 1, "locked": 1, "expenses": 1, "incomes": 1, "pref": "none"},
                      np.random.default_rng(2))
    if s["accounts_locked"]:
        s["accounts_locked"][0]["contributions"] = [{"amount": 99_000_000, "start": 0, "end": 36}]
        assert any("한도" in e for e in schema_validate(s))


def test_bad_preferred():
    s = _valid(); s["preferred_assets"] = ["gold_bars"]
    assert any("preferred_assets" in e for e in schema_validate(s))
