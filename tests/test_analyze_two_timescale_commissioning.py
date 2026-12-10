from copy import deepcopy
from dataclasses import asdict

import pytest

from control.current_only_induction_ekf import ObserverMotor
from tools import analyze_two_timescale_commissioning as analysis
from tools.study_two_timescale_commissioning import METHODS, FREQUENCIES, DENSITIES


def fixture(monkeypatch):
    nominal = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    cases, rows = ["nominal", "parameter_drift", "composite", "slow_composite"], []
    for c in cases:
        for m in METHODS:
            p, f, q = m.rsplit("_", 2)
            frequency = int(f[1:])
            row = dict(seed=104200, scenario=c, method=m, profile=p, frequency_hz=frequency,
                rs_process_density=DENSITIES[q], actual_initial_parameters=asdict(nominal),
                load_start_s=1., load_level_nm=.3, base_method="joint_coupled", torque_limit_nm=.6,
                duration_s=2.5, completed_steps=25000, failure=None, current_limit_violated=False,
                probe_clipped_steps=0, recovery_s=None, leakage_identification_s=None,
                final_leakage_relative_error=.01, late_speed_mae_trace_rad_s=1., peak_current_a=1.2,
                copper_energy_j=20., steady_torque_std_nm=.005, steady_current_std_a=.01,
                actual_flux_peak_wb=.35, runtime_s=1.,
                probe_voltage_energy_v2s=0. if p == "none" else 1.6,
                flux_reference_norm_budget_wb2s=.000153125 if frequency else 0.,
                flux_reference_deviation_integral_wbs=0., max_flux_reference_deviation_wb=.0175 if frequency else 0.,
                estimated_motor=dict(rs=nominal.rs*(1. if c == "nominal" else 1.3), rr=nominal.rr, lm=nominal.lm))
            row["tracking_mae_rad_s"] = (1. if not frequency else .7)+(.1 if p != "none" else 0.)+(.2 if q == "q1" else 0.)
            rows.append(row)
    monkeypatch.setattr(analysis, "derive", lambda r, n: deepcopy(r["rows"]))
    return dict(rows=rows, methods=list(METHODS), cases=cases, seeds=[104200],
        settings=dict(dt_s=.0001, rs_densities=DENSITIES.copy(), frequencies_hz=list(FREQUENCIES)),
        stage="exploratory two-timescale commissioning", confirmation_holdout_opened=False), nominal


def test_practical_pilot_pass_remains_training_not_statistical_confirmation(monkeypatch):
    r, motor = fixture(monkeypatch)
    before = deepcopy(r)
    a = analysis.analyze(r, motor)
    assert a["practical_screen_pass"] and not a["statistically_confirmed"]
    assert not a["holdout_opened"] and r == before


@pytest.mark.parametrize("mutation", ["missing", "pairing", "frequency", "budget", "probe"])
def test_unpaired_or_unfair_physical_contract_is_rejected(monkeypatch, mutation):
    r, motor = fixture(monkeypatch)
    if mutation == "missing":
        r["rows"].pop()
    elif mutation == "pairing":
        r["rows"][1]["load_level_nm"] = .4
    elif mutation == "frequency":
        r["rows"][1]["frequency_hz"] = 20
    elif mutation == "budget":
        r["rows"][2]["flux_reference_norm_budget_wb2s"] *= 2
    else:
        r["rows"][0]["probe_voltage_energy_v2s"] = .1
    with pytest.raises(ValueError):
        analysis.analyze(r, motor)


def test_flux_peak_cost_cannot_be_hidden_by_speed_gain(monkeypatch):
    r, motor = fixture(monkeypatch)
    for row in r["rows"]:
        if row["frequency_hz"]:
            row["actual_flux_peak_wb"] = .38
    a = analysis.analyze(r, motor)
    assert not a["practical_screen_pass"]
    assert all(not x["costs_pass"] for x in a["selected_slow_vs_strong_no_slow"])
