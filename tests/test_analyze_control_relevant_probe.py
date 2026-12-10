from copy import deepcopy

import pytest

from tools.analyze_control_relevant_probe import analyze, METRICS
from control.control_relevant_probe_selector import WORDS


def fixture():
    methods = ["no_probe", *WORDS, "adaptive"]
    cases = ["nominal", "parameter_drift", "composite", "slow_composite"]
    seeds, rows = [100200, 100201], []
    for s in seeds:
        for c in cases:
            for m in methods:
                row = dict(seed=s, scenario=c, method=m, actual_initial_parameters=dict(rs=7.),
                    load_start_s=1., load_level_nm=.3, duration_s=2.5, completed_steps=25000,
                    torque_limit_nm=.6, base_method="joint_coupled", failure=None,
                    current_limit_violated=False, recovery_s=None, probe_clipped_steps=0,
                    probe_forecast_steps=0 if m == "no_probe" else 1000,
                    probe_applied_steps={name: 0 for name in ("none", *WORDS)})
                row.update({metric: 1. for metric in METRICS})
                row["probe_voltage_energy_v2s"] = 0. if m == "no_probe" else 16.
                if m == "adaptive" and c != "nominal":
                    row["tracking_mae_rad_s"] = .7
                rows.append(row)
    return dict(rows=rows, methods=methods, cases=cases, seeds=seeds,
        settings=dict(dt_s=.0001), stage="exploratory probe pilot/training", confirmation_holdout_opened=False)


def test_pilot_can_pass_screen_but_never_statistical_confirmation():
    a = analyze(fixture())
    assert a["practical_screen_pass"]
    assert not a["statistically_confirmed"] and not a["holdout_opened"]


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "pairing", "baseline", "holdout"])
def test_contract_changes_are_rejected(mutation):
    r = fixture()
    if mutation == "missing":
        r["rows"].pop()
    elif mutation == "duplicate":
        r["rows"].append(deepcopy(r["rows"][0]))
    elif mutation == "pairing":
        r["rows"][1]["load_level_nm"] = .4
    elif mutation == "baseline":
        r["rows"][0]["probe_voltage_energy_v2s"] = .1
    else:
        r["confirmation_holdout_opened"] = True
    with pytest.raises(ValueError):
        analyze(r)


@pytest.mark.parametrize("mutation", ["unequal_energy", "clipped", "cost", "failure", "current", "truncated_reference", "zero_energy"])
def test_large_mae_gain_does_not_excuse_cost_or_invalid_comparison(mutation):
    r = fixture()
    for row in r["rows"]:
        if row["scenario"] != "composite":
            continue
        if mutation == "zero_energy" and row["method"] != "no_probe":
            row["probe_voltage_energy_v2s"] = 0.
        if mutation == "truncated_reference" and row["method"] == "no_probe":
            row["completed_steps"] = 100
        if row["method"] != "adaptive":
            continue
        if mutation == "unequal_energy":
            row["probe_voltage_energy_v2s"] = 20.
        elif mutation == "clipped":
            row["probe_clipped_steps"] = 1
        elif mutation == "cost":
            row["copper_energy_j"] = 1.02
        elif mutation == "failure":
            row["failure"] = "diverged"
        elif mutation == "current":
            row["current_limit_violated"] = True
    a = analyze(r)
    assert not a["practical_screen_pass"]
