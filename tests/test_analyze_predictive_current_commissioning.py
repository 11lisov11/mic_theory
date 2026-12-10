from copy import deepcopy

import pytest

from test_analyze_two_timescale_commissioning import fixture as old_fixture
from tools import analyze_predictive_current_commissioning as subject
from tools.study_predictive_current_commissioning import FREQUENCIES, METHODS


def fixture(monkeypatch):
    old, nominal = old_fixture(monkeypatch)
    source = {(r["scenario"], r["profile"], r["frequency_hz"]): r for r in old["rows"]
              if r["rs_process_density"] == 1e-5}
    rows = []
    for case in old["cases"]:
        for profile in ("none", "ramp_100ms"):
            for frequency in FREQUENCIES:
                for arm in ("off", "on"):
                    row = deepcopy(source[(case, profile, 10 if frequency else 0)])
                    row.update(seed=107200, method=f"{profile}_f{frequency}_q00001_{arm}", frequency_hz=frequency,
                        projection_enabled=arm == "on", current_reference_limit_a=1.25, prediction_limit_a=1.25,
                        actual_current_envelope_a=1.35, actual_current_envelope_violated=False,
                        actual_envelope_breach_steps=0, prediction_residual_steps=25000,
                        filter_infeasible_events=0)
                    for k in subject.EXTRA:
                        row[k] = .01
                    rows.append(row)
    monkeypatch.setattr(subject, "derive", lambda r, n: deepcopy(r["rows"]))
    return dict(old, rows=rows, seeds=[107200], traces=[], methods=list(METHODS),
        stage="exploratory predicted-current commissioning", settings=dict(old["settings"],
            frequencies_hz=list(FREQUENCIES), rs_densities=dict(q00001=1e-5),
            current_reference_limit_a=1.25, prediction_limit_a=1.25, actual_current_envelope_a=1.35)), nominal


def test_paired_analysis_preserves_input_and_never_claims_confirmation(monkeypatch):
    r, nominal = fixture(monkeypatch)
    saved = deepcopy(r)
    a = subject.analyze(r, nominal)
    assert r == saved and not a["statistically_confirmed"] and not a["holdout_opened"]
    assert a["actual_envelope_breaches"] == dict(off=0, on=0)
    assert len(a["on_off_contrasts"]) == 32
    assert all(x["valid"] for x in a["on_off_contrasts"])


@pytest.mark.parametrize("change", ["missing", "pairing", "flag", "prediction"])
def test_unfair_or_inconsistent_pairing_rejected(monkeypatch, change):
    r, nominal = fixture(monkeypatch)
    if change == "missing":
        r["rows"].pop()
    elif change == "pairing":
        r["rows"][1]["load_level_nm"] = .6
    elif change == "flag":
        r["rows"][1]["actual_envelope_breach_steps"] = 1
    else:
        r["rows"][1]["prediction_limit_a"] = 1.5
    with pytest.raises(ValueError):
        subject.analyze(r, nominal)


def test_infeasibility_keeps_failure_and_invalidates_contrast(monkeypatch):
    r, nominal = fixture(monkeypatch)
    row = r["rows"][1]
    row.update(failure="supervisor stop", filter_infeasible_events=1, completed_steps=100,
        prediction_residual_steps=100)
    a = subject.analyze(r, nominal)
    assert a["failures"] == a["infeasible_events"] == 1
    pair = next(x for x in a["on_off_contrasts"] if x["case"] == row["scenario"]
                and x["method"] == row["method"][:-3])
    assert not pair["valid"] and pair["metrics"]["tracking_mae_rad_s"] is None
