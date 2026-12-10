from dataclasses import asdict

import pytest

from control.current_only_induction_ekf import ObserverMotor
from tools import analyze_commissioning_rs_density as analysis
from tools.study_commissioning_rs_density import METHODS, DENSITIES


def fixture(monkeypatch):
    nominal = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    cases, rows = ["nominal", "parameter_drift", "composite", "slow_composite"], []
    for c in cases:
        for m in METHODS:
            p, q = m.rsplit("_", 1)
            row = dict(seed=103200, scenario=c, method=m, profile=p, rs_process_density=DENSITIES[q],
                actual_initial_parameters=asdict(nominal), load_start_s=1., load_level_nm=.3,
                base_method="joint_coupled", torque_limit_nm=.6, duration_s=2.5, completed_steps=25000,
                failure=None, current_limit_violated=False, probe_clipped_steps=0, recovery_s=None,
                leakage_identification_s=None, final_leakage_relative_error=.1 if p == "none" else .01,
                late_speed_mae_trace_rad_s=1., peak_current_a=1.2, copper_energy_j=20.,
                steady_torque_std_nm=.005, steady_current_std_a=.01, runtime_s=1.,
                probe_voltage_energy_v2s=0. if p == "none" else 1.6,
                estimated_motor=dict(rs=nominal.rs*(1. if c == "nominal" else 1.3)))
            row["tracking_mae_rad_s"] = {"q00001": 1., "q001": .5, "q01": .2, "q1": .4}[q] if p == "none" else .7
            rows.append(row)
    monkeypatch.setattr(analysis, "derive", lambda r, n: r["rows"])
    return dict(rows=rows, methods=list(METHODS), cases=cases, seeds=[103200],
        settings=dict(dt_s=.0001, rs_densities=DENSITIES.copy()),
        stage="exploratory commissioning/Rs-density factorial", confirmation_holdout_opened=False), nominal


def test_probe_cannot_claim_weak_baseline_win_when_calibrated_no_probe_is_stronger(monkeypatch):
    r, motor = fixture(monkeypatch)
    a = analysis.analyze(r, motor)
    assert all(x["none"] == "none_q01" for x in a["training_selection"].values())
    assert all(not x["control_gain_pass"] for x in a["selected_burst_vs_strong_unprobed"])
    assert not a["statistically_confirmed"] and not a["holdout_opened"]


@pytest.mark.parametrize("mutation", ["missing", "density", "profile", "pairing"])
def test_grid_or_physical_contract_corruption_is_rejected(monkeypatch, mutation):
    r, motor = fixture(monkeypatch)
    if mutation == "missing":
        r["rows"].pop()
    elif mutation == "density":
        r["rows"][1]["rs_process_density"] = .5
    elif mutation == "profile":
        r["rows"][1]["profile"] = "ramp_100ms"
    else:
        r["rows"][1]["load_level_nm"] = .4
    with pytest.raises(ValueError):
        analysis.analyze(r, motor)


def test_truncated_best_density_is_not_selected(monkeypatch):
    r, motor = fixture(monkeypatch)
    for row in r["rows"]:
        if row["method"] == "none_q01":
            row["completed_steps"] = 100
    a = analysis.analyze(r, motor)
    assert all(x["none"] == "none_q1" for x in a["training_selection"].values())
