import inspect

import numpy as np
import pytest

from control.holding_voltage_probe import holding_plans
from control.svm_sample_timing import (
    APERTURE, JITTER_BOUND, BLANKING, FIXED, feasible_times, temporal_covariance,
    prediction, fixed_positions, greedy_positions, update_design, estimate, transitions,
)
from tools.study_energy_probe import cases, make_case


def fixture():
    motor, anchor, covariance = make_case(cases()[35])
    _, plan = holding_plans(anchor, motor)
    times = feasible_times(plan)
    return covariance, plan, prediction(anchor, motor, plan, times)


def test_aperture_covariance_matches_numerical_noise_integration():
    times = np.array([0., 10e-6, 20e-6])
    covariance = temporal_covariance(times)
    grid = np.linspace(-APERTURE/2, APERTURE/2, 1001)
    for i in range(3):
        a = np.array([0.]) if i == 0 else grid
        for j in range(3):
            b = np.array([0.]) if j == 0 else grid
            kernel = np.exp(-np.abs(times[i]+a[:, None]-times[j]-b[None, :])/12e-6)
            integrated = kernel.mean() if i == 0 and j == 0 else (
                np.trapezoid(kernel[:, 0], a)/APERTURE if j == 0 else
                np.trapezoid(kernel[0], b)/APERTURE if i == 0 else
                np.trapezoid(np.trapezoid(kernel, b, axis=1), a)/APERTURE**2)
            assert covariance[i, j] == pytest.approx(integrated+(.25 if i == j else 0.), abs=1e-6)
    assert np.linalg.eigvalsh(covariance).min() > 0


def test_all_sampling_rules_obey_budget_aperture_blanking_and_gap():
    covariance, plan, model = fixture()
    edges, _ = transitions(plan)
    selections = [fixed_positions(model["times"], name) for name in FIXED]
    selections.append(greedy_positions(model, covariance))
    selections.append(greedy_positions(model, covariance, calibration_weight=.15))
    for selected in selections:
        assert len(selected) == 7 and len(set(selected)) == 7 and selected[0] == 0
        t = model["times"][selected]
        assert np.min(np.diff(t)) >= 4e-6-1e-12
        assert np.all(np.abs(t[1:, None]-edges) >= BLANKING+APERTURE/2+JITTER_BOUND-1e-12)


def test_initial_current_conditioning_zero_update_and_interface():
    covariance, _, model = fixture()
    np.testing.assert_allclose(model["sensitivity"][0, :, :2], 0., atol=1e-12)
    d = update_design(model, covariance, fixed_positions(model["times"], "spread"))
    np.testing.assert_allclose(estimate(d, model["predicted"]), 0., atol=1e-12)
    changed = model["predicted"].copy()
    unused = np.setdiff1d(np.arange(len(changed)), d["selected"])
    changed[unused] += 1e6
    np.testing.assert_allclose(estimate(d, changed), 0., atol=1e-12)
    assert np.linalg.eigvalsh(d["posterior"]).min() > 0
    assert tuple(inspect.signature(estimate).parameters) == ("design", "measured_pool")
    with pytest.raises(ValueError):
        temporal_covariance([0., 1e-6])
    with pytest.raises(ValueError):
        greedy_positions(model, covariance, calibration_weight=-.1)


def test_zero_flux_phase_keeps_prior_and_increased_noise_reduces_information():
    motor, anchor, covariance = make_case(cases()[0])
    _, plan = holding_plans(anchor, motor)
    model = prediction(anchor, motor, plan, feasible_times(plan))
    selected = fixed_positions(model["times"], "bracket")
    a = update_design(model, covariance, selected)
    b = update_design(model, covariance*4., selected)
    assert a["posterior"][0, 0] == pytest.approx(1.)
    assert np.all(a["gain"][0] == 0.)
    assert b["target_risk"] >= a["target_risk"]
