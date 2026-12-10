from copy import deepcopy

import numpy as np
import pytest

from test_analyze_predictive_current_commissioning import fixture as pilot_fixture
from tools import analyze_predictive_current_validation as subject
from tools.study_predictive_current_validation import METHODS, CANDIDATE


def fixture(monkeypatch):
    pilot, nominal = pilot_fixture(monkeypatch)
    selected = [r for r in pilot["rows"] if r["method"] in METHODS]
    rows = [dict(deepcopy(r), seed=s) for s in range(107202, 107210) for r in selected]
    for r in rows:
        if r["method"] == CANDIDATE:
            r["tracking_mae_rad_s"] = .6
    monkeypatch.setattr(subject, "derive", lambda r, n: deepcopy(r["rows"]))
    return dict(pilot, rows=rows, seeds=list(range(107202, 107210)), methods=list(METHODS),
        frozen_candidate=CANDIDATE, stage="prospective eight-seed predicted-current validation",
        settings=dict(dt_s=.0001, duration_s=2.5, torque_limit_nm=.6, current_reference_limit_a=1.25,
            prediction_limit_a=1.25, actual_current_envelope_a=1.35)), nominal


def test_seed_paired_bootstrap_is_deterministic_and_keeps_correlated_pairs():
    a = np.array([1., 2., 4., 8.])
    result = subject.bootstrap_ratio(.6*a, a)
    assert result == subject.bootstrap_ratio(.6*a, a)
    assert result["ratio"] == pytest.approx(.6)
    np.testing.assert_allclose(result["interval_975"], [.6, .6])
    with pytest.raises(ValueError):
        subject.bootstrap_ratio([1.], [2.])


def test_frozen_global_candidate_and_all_strong_references_are_retained(monkeypatch):
    r, nominal = fixture(monkeypatch)
    saved = deepcopy(r)
    a = subject.analyze(r, nominal)
    assert len(a["comparisons"]) == 24 and len(a["aggregates"]) == 28
    assert a["primary_point_screen_pass"] and a["exploratory_interval_screen_pass"]
    assert not a["statistically_confirmed"] and r == saved


@pytest.mark.parametrize("change", ["seed", "missing", "candidate", "budget"])
def test_frozen_validation_contract_cannot_be_tuned(monkeypatch, change):
    r, nominal = fixture(monkeypatch)
    if change == "seed":
        r["seeds"][0] = 110200
    elif change == "missing":
        r["rows"].pop()
    elif change == "candidate":
        r["frozen_candidate"] = "none_f10_q00001_on"
    else:
        r["rows"][0]["flux_reference_norm_budget_wb2s"] = .0001
    with pytest.raises(ValueError):
        subject.analyze(r, nominal)


def test_a_single_candidate_actual_envelope_breach_prevents_point_pass(monkeypatch):
    r, nominal = fixture(monkeypatch)
    row = next(x for x in r["rows"] if x["method"] == CANDIDATE and x["scenario"] == "composite")
    row.update(peak_current_a=1.36, actual_current_envelope_violated=True, actual_envelope_breach_steps=1)
    a = subject.analyze(r, nominal)
    assert not a["primary_point_screen_pass"]
