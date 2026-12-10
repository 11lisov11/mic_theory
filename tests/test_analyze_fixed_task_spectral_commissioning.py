from copy import deepcopy

import pytest

from test_analyze_conditional_spectral_commissioning import fixture as previous_fixture
from control.fixed_task_spectral_commissioning import fixed_task_candidates
from tools import analyze_fixed_task_spectral_commissioning as subject


def fixture(monkeypatch):
    previous, nominal = previous_fixture(monkeypatch)
    rows = []
    for original in previous["rows"]:
        if original["method"] not in subject.MODES[:3]:
            continue
        row = deepcopy(original)
        row["seed"] += 2
        rows.append(row)
        if row["method"] == "adaptive_command":
            common = deepcopy(row)
            common.update(method="adaptive_common_command", spectral_mode="adaptive_common_command", planning_failures=0)
            for d in common["spectral_decisions"]:
                d.update(task_frequency_hz=80, planning_failure=None, candidates=fixed_task_candidates(d["candidates"]))
            rows.append(common)
    monkeypatch.setattr(subject, "derive", lambda r, n: deepcopy(r["rows"]))
    return dict(previous, rows=rows, seeds=[108202, 108203], methods=list(subject.MODES),
        settings=dict(subject.EXPECTED_SETTINGS, task_frequency_hz=80), stage=subject.STAGE,
        hardware_claim=False, novelty_claim=False), nominal


def test_common_task_contract_preserves_training_status(monkeypatch):
    result, nominal = fixture(monkeypatch)
    before = deepcopy(result)
    analysis = subject.analyze(result, nominal)
    assert result == before
    assert all(analysis["practical_screens"].values())
    assert not analysis["statistically_confirmed"] and len(analysis["aggregates"]) == 16


@pytest.mark.parametrize("change", ["seed", "pair", "missing", "risk", "choice", "budget", "failure", "task"])
def test_corrupt_risk_pairing_constraints_or_failure_rejected(monkeypatch, change):
    result, nominal = fixture(monkeypatch)
    row = next(r for r in result["rows"] if r["method"] == "adaptive_common_command")
    d = row["spectral_decisions"][0]
    if change == "seed":
        result["seeds"][0] = 110200
    elif change == "pair":
        row["load_level_nm"] += .1
    elif change == "missing":
        result["rows"].pop()
    elif change == "risk":
        d["candidates"][0]["fixed_task_risk_v2"] += 1.
    elif change == "choice":
        d["selected_frequency_hz"] = 80
    elif change == "budget":
        row["flux_reference_norm_budget_wb2s"] *= 2
    elif change == "failure":
        row["planning_failures"] = 1
    else:
        d["task_frequency_hz"] = 40
    with pytest.raises(ValueError):
        subject.analyze(result, nominal)


def test_measured_envelope_breach_disqualifies_common_task(monkeypatch):
    result, nominal = fixture(monkeypatch)
    row = next(r for r in result["rows"] if r["method"] == "adaptive_common_command" and r["scenario"] == "composite")
    row.update(peak_current_a=1.36, actual_current_envelope_violated=True, actual_envelope_breach_steps=1)
    assert not subject.analyze(result, nominal)["practical_screens"]["adaptive_common_command"]


def test_incomplete_all_failed_planner_cell_is_retained_not_used_for_gain(monkeypatch):
    result, nominal = fixture(monkeypatch)
    row = next(r for r in result["rows"] if r["method"] == "adaptive_common_command" and r["scenario"] == "composite")
    row.update(failure="simulated supervisor stop", completed_steps=3000, prediction_residual_steps=3000,
        forecast_failures=3, planning_failures=1)
    row["spectral_decisions"] = [dict(start_step=3000, time_s=.3, selected_frequency_hz=None,
        task_frequency_hz=80, planning_failure="no healthy80 forecast",
        candidates=[dict(frequency_hz=f, failure="injected fault") for f in (10, 40, 80)])]
    analysis = subject.analyze(result, nominal)
    aggregate = next(r for r in analysis["aggregates"] if r["method"] == "adaptive_common_command" and r["scenario"] == "composite")
    assert not aggregate["complete"] and aggregate["failures"] == 1 and aggregate["forecast_failures"] == 3
    assert aggregate["tracking_mae_rad_s"] is None
    comparisons = [r for r in analysis["comparisons"] if r["candidate"] == "adaptive_common_command" and r["case"] == "composite"]
    assert all(not r["valid"] and r["metrics"]["tracking_mae_rad_s"] is None for r in comparisons)
    assert not analysis["practical_screens"]["adaptive_common_command"]
