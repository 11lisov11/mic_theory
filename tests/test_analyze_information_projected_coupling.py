from copy import deepcopy

import pytest

from tools.analyze_information_projected_coupling import analyze, METRICS


def fixture():
    seeds = [98200, 98201]
    cases = ["nominal", "parameter_drift", "composite", "slow_composite"]
    methods = ["direct", "projected_bias"]
    rows = []
    for s in seeds:
        for c in cases:
            for m in methods:
                row = dict(seed=s, scenario=c, method=m, actual_initial_parameters=dict(rs=7.),
                    load_start_s=1., load_level_nm=.3, duration_s=2.5, completed_steps=25000,
                    torque_limit_nm=.6, failure=None, current_limit_violated=False, recovery_s=None)
                row.update({k: 1. for k in METRICS})
                if m == "projected_bias" and c != "nominal":
                    row["tracking_mae_rad_s"] = .7
                rows.append(row)
    return dict(seeds=seeds, cases=cases, methods=methods, rows=rows,
                settings=dict(dt_s=.0001), stage="exploratory pilot/training")


def test_successful_pilot_screen_never_claims_confirmation():
    a = analyze(fixture())
    assert a["screens"][0]["practical_screen_pass"]
    assert not a["screens"][0]["statistically_confirmed"]
    assert not a["holdout_opened"]


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "pairing", "cap"])
def test_incomplete_or_unpaired_evidence_is_rejected(mutation):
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


def test_failure_or_current_breach_cannot_pass_screen():
    r = fixture()
    r["rows"][-1]["current_limit_violated"] = True
    assert not analyze(r)["screens"][0]["practical_screen_pass"]
    r["rows"][-1]["failure"] = "diverged"
    r["rows"][-1]["completed_steps"] = 200
    a = analyze(r)
    assert a["aggregates"][-1]["tracking_mae_rad_s"] is None
    assert not a["screens"][0]["practical_screen_pass"]


def test_truncated_baseline_cannot_produce_a_valid_comparison():
    r = fixture()
    r["rows"][2]["completed_steps"] = 100
    a = analyze(r)
    assert not a["screens"][0]["eligible"]
    assert not a["screens"][0]["practical_screen_pass"]
