from copy import deepcopy

import numpy as np
import pytest

from test_analyze_predictive_current_commissioning import fixture as previous_fixture
from tools import analyze_conditional_spectral_commissioning as subject
from control.conditional_spectral_commissioning import MODES


def fixture(monkeypatch):
    previous, nominal = previous_fixture(monkeypatch)
    source = {r["scenario"]: r for r in previous["rows"] if r["method"] == "none_f80_q00001_on"}
    rows = []
    for s in (108200, 108201):
        for case in previous["cases"]:
            for mode in MODES:
                row = deepcopy(source[case])
                row.update(seed=s, method=mode, spectral_mode=mode, preview_runtime_s=0., forecast_failures=0,
                    flux_reference_norm_budget_wb2s=0. if mode == "fixed0" else .000153125,
                    flux_reference_deviation_integral_wbs=0.)
                row["tracking_mae_rad_s"] = .6 if mode.startswith("adaptive") else 1.
                choices = []
                for step in range(3000, 13000, 1000):
                    candidates = []
                    if mode.startswith("adaptive"):
                        for f in (10, 40, 80):
                            fisher = np.eye(4)*(100/f)
                            posterior = np.linalg.inv(np.eye(4)+fisher)
                            mapping = np.ones((2, 4))
                            candidates.append(dict(frequency_hz=f, failure=None,
                                information_score=float(np.trace(posterior)), command_risk_v2=float(np.trace(mapping@posterior@mapping.T)),
                                conditional_fisher=fisher.tolist(), command_map=mapping.tolist()))
                    choices.append(dict(start_step=step, time_s=step*.0001,
                        selected_frequency_hz=int(mode[5:]) if mode.startswith("fixed") else 10, candidates=candidates))
                row["spectral_decisions"] = choices
                rows.append(row)
    monkeypatch.setattr(subject, "derive", lambda r, n: deepcopy(r["rows"]))
    return dict(previous, rows=rows, methods=list(MODES), seeds=[108200, 108201],
        settings=deepcopy(subject.EXPECTED_SETTINGS), stage="exploratory conditional spectral commissioning"), nominal


def test_complete_causal_risk_grid_remains_training_not_confirmation(monkeypatch):
    result, nominal = fixture(monkeypatch)
    before = deepcopy(result)
    a = subject.analyze(result, nominal)
    assert all(a["practical_screens"].values()) and not a["statistically_confirmed"]
    assert result == before and len(a["aggregates"]) == 24


@pytest.mark.parametrize("change", ["seed", "missing", "pairing", "choice", "score", "budget"])
def test_contract_choice_score_and_budget_corruption_rejected(monkeypatch, change):
    r, nominal = fixture(monkeypatch)
    row = next(x for x in r["rows"] if x["method"] == "adaptive_command")
    if change == "seed":
        r["seeds"][0] = 110200
    elif change == "missing":
        r["rows"].pop()
    elif change == "pairing":
        row["load_level_nm"] = .5
    elif change == "choice":
        row["spectral_decisions"][0]["selected_frequency_hz"] = 80
    elif change == "score":
        row["spectral_decisions"][0]["candidates"][0]["command_risk_v2"] += 5
    else:
        row["flux_reference_norm_budget_wb2s"] *= 2
    with pytest.raises(ValueError):
        subject.analyze(r, nominal)


def test_candidate_physical_current_breach_cannot_be_hidden_by_proxy_gain(monkeypatch):
    r, nominal = fixture(monkeypatch)
    row = next(x for x in r["rows"] if x["method"] == "adaptive_command" and x["scenario"] == "composite")
    row.update(peak_current_a=1.36, actual_current_envelope_violated=True, actual_envelope_breach_steps=1)
    a = subject.analyze(r, nominal)
    assert not a["practical_screens"]["adaptive_command"]
