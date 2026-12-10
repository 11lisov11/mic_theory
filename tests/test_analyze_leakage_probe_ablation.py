from copy import deepcopy

import pytest

from tools.analyze_leakage_probe_ablation import analyze
from tools.analyze_control_relevant_probe import METRICS
from tools.study_leakage_probe_ablation import METHODS


def fixture():
    cases, seeds, rows = ["nominal", "parameter_drift", "composite", "slow_composite"], [101200, 101201], []
    for s in seeds:
        for c in cases:
            for m in METHODS:
                actual = dict(rs=7., rr=20., lm=.4, ls=.403, lr=.402)
                row = dict(seed=s, scenario=c, method=m, actual_initial_parameters=actual,
                    load_start_s=1., load_level_nm=.3, duration_s=2.5, completed_steps=25000,
                    torque_limit_nm=.6, base_method="joint_coupled", failure=None,
                    current_limit_violated=False, recovery_s=None, probe_clipped_steps=0,
                    estimated_motor=dict(rs=7.*(1 if c == "nominal" else 1.3), rr=20., lm=.4,
                                         leakage=.403-.4**2/.402))
                row.update({metric: 1. for metric in METRICS})
                row["probe_voltage_energy_v2s"] = 0. if m.endswith("none") else 36.
                if m == "joint10_d_axis" and c != "nominal":
                    row["tracking_mae_rad_s"] = .7
                rows.append(row)
    return dict(rows=rows, methods=list(METHODS), cases=cases, seeds=seeds,
        stage="exploratory leakage/probe factorial", settings=dict(dt_s=.0001), confirmation_holdout_opened=False)


def test_descriptive_success_never_becomes_confirmation_and_truth_is_metrics_only():
    r = fixture()
    a = analyze(r)
    assert a["practical_screen_pass"] and not a["statistically_confirmed"]
    assert all(all(value == 0. for value in row["mean_absolute_relative_error"].values()) for row in a["parameter_diagnostics"])
    assert r == fixture()


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "pairing", "cap"])
def test_corrupted_factorial_evidence_is_rejected(mutation):
    r = fixture()
    if mutation == "missing":
        r["rows"].pop()
    elif mutation == "duplicate":
        r["rows"].append(deepcopy(r["rows"][0]))
    elif mutation == "pairing":
        r["rows"][1]["load_level_nm"] = .4
    else:
        r["rows"][1]["torque_limit_nm"] = .8
    with pytest.raises(ValueError):
        analyze(r)


def test_beating_old_model_probe_is_not_a_useful_input_policy_against_new_unprobed_model():
    r = fixture()
    for row in r["rows"]:
        if row["method"] == "joint9_d_axis":
            row["tracking_mae_rad_s"] = 5.
        elif row["method"] == "joint10_d_axis":
            row["tracking_mae_rad_s"] = 1.05
    assert not analyze(r)["practical_screen_pass"]


def test_truncated_primary_baseline_invalidates_screen():
    r = fixture()
    r["rows"][5]["completed_steps"] = 100
    assert not analyze(r)["practical_screen_pass"]
