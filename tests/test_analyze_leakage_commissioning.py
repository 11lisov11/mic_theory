from copy import deepcopy
from dataclasses import asdict

import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from control.leakage_commissioning_burst import PROFILES
from tools.analyze_leakage_commissioning import analyze, first_sustained_identification


def fixture():
    nominal = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    cases, seeds = ["nominal", "parameter_drift", "composite", "slow_composite"], [102200]
    rows, traces = [], []
    for c in cases:
        for m in PROFILES:
            row = dict(seed=102200, scenario=c, method=m, duration_s=2.5, completed_steps=25000,
                failure=None, current_limit_violated=False, probe_clipped_steps=0, recovery_s=None,
                actual_initial_parameters=asdict(nominal), load_start_s=1., load_level_nm=.3,
                base_method="joint_coupled", torque_limit_nm=.6, estimated_motor=dict(leakage=nominal.leakage*(1.1 if m == "none" else 1.005)),
                tracking_mae_rad_s=1., peak_current_a=1.2, copper_energy_j=20., steady_torque_std_nm=.005,
                steady_current_std_a=.01, runtime_s=1., probe_voltage_energy_v2s=0. if m == "none" else 36. if m == "continuous" else 1.6,
                burst_start_s=None if m in ("none", "continuous") else .25)
            rows.append(row)
            trace = [dict(time_s=k*.005+.0001, speed_true=4., speed_reference=3.,
                          parameter_logs=[0., 0., 0., .1 if m == "none" else 0.]) for k in range(500)]
            traces.append(dict(seed=102200, scenario=c, method=m, trace=trace))
    return dict(rows=rows, traces=traces, methods=list(PROFILES), cases=cases, seeds=seeds,
        settings=dict(dt_s=.0001), stage="exploratory leakage commissioning", confirmation_holdout_opened=False), nominal


def test_full_one_hundred_ms_is_required_not_twenty_samples_spanning_95ms():
    assert first_sustained_identification(np.arange(20)*.005, np.zeros(20)) is None
    assert first_sustained_identification(np.arange(21)*.005, np.zeros(21)) == 0.
    errors = np.zeros(42)
    errors[20] = .03
    assert first_sustained_identification(np.arange(42)*.005, errors) == pytest.approx(.105)


def test_pilot_identification_pass_is_not_a_control_or_confirmation_claim():
    r, motor = fixture()
    before = deepcopy(r)
    a = analyze(r, motor)
    assert all(x["identification_cost_pass"] for x in a["method_screens"])
    assert not any(x["control_gain_pass"] for x in a["method_screens"])
    assert not a["statistically_confirmed"] and not a["holdout_opened"]
    assert r == before


@pytest.mark.parametrize("mutation", ["missing_row", "duplicate_trace", "trace_grid", "pairing", "baseline", "holdout"])
def test_corrupted_or_unpaired_evidence_is_rejected(mutation):
    r, motor = fixture()
    if mutation == "missing_row":
        r["rows"].pop()
    elif mutation == "duplicate_trace":
        r["traces"].append(deepcopy(r["traces"][0]))
    elif mutation == "trace_grid":
        r["traces"][0]["trace"][3]["time_s"] += .001
    elif mutation == "pairing":
        r["rows"][1]["load_level_nm"] = .4
    elif mutation == "baseline":
        r["rows"][0]["probe_voltage_energy_v2s"] = .1
    else:
        r["confirmation_holdout_opened"] = True
    with pytest.raises(ValueError):
        analyze(r, motor)


def test_parameter_accuracy_does_not_excuse_late_control_cost():
    r, motor = fixture()
    for trace in r["traces"]:
        if trace["scenario"] == "parameter_drift" and trace["method"] == "ramp_100ms":
            for point in trace["trace"]:
                point["speed_true"] = 4.06
    a = analyze(r, motor)
    assert not next(x for x in a["method_screens"] if x["method"] == "ramp_100ms")["identification_cost_pass"]


def test_truncated_baseline_invalidates_identification_screen():
    r, motor = fixture()
    r["rows"][6]["completed_steps"] = 100
    assert not any(x["identification_cost_pass"] for x in analyze(r, motor)["method_screens"])
