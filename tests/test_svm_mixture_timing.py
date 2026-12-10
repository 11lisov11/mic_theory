import numpy as np
import pytest

from control.holding_voltage_probe import holding_plans
from control.svm_sample_timing import feasible_times, fixed_positions
from control.svm_mixture_timing import mixture_model, design, estimate, component_design, phase_interval
from tools.study_energy_probe import cases, make_case


def fixture():
    motor, anchor, covariance = make_case(cases()[35])
    _, plan = holding_plans(anchor, motor)
    times = feasible_times(plan)
    return mixture_model(anchor, motor, plan, times, covariance)


def test_joint_likelihood_and_posterior_match_dense_gaussian_reference():
    model = fixture()
    selected = fixed_positions(model["times"], "spread")
    observer = design(model, selected)
    measured = model["predicted"]+np.random.default_rng(123).normal(0., .02, model["predicted"].shape)
    result = estimate(observer, measured)
    residual = (measured[selected]-model["predicted"][selected]).ravel()
    axes = np.array([[2*j, 2*j+1] for j in selected]).ravel()
    scores = []
    for c in model["components"]:
        s, r = c["s"][axes], c["noise"][np.ix_(axes, axes)]
        marginal = r+s@s.T
        scores.append(-.5*(np.linalg.slogdet(marginal)[1]+residual@np.linalg.solve(marginal, residual)))
        d = component_design(c, selected)
        expected = np.linalg.inv(np.eye(12)+s.T@np.linalg.solve(r, s))
        np.testing.assert_allclose(d["posterior"], expected, atol=1e-10)
    scores = np.array(scores)
    weights = np.exp(scores-scores.max())
    weights /= weights.sum()
    np.testing.assert_allclose(result["component_weights"], weights, atol=1e-11)
    assert result["component_weights"].sum() == pytest.approx(1.)
    assert np.linalg.eigvalsh(result["posterior"]).min() > 0
    interval = phase_interval(observer, result)
    assert interval[0] < result["mean"][0] < interval[1]


def test_unacquired_samples_cannot_change_estimate_and_zero_flux_has_no_phase():
    model = fixture()
    selected = fixed_positions(model["times"], "spread")
    observer = design(model, selected)
    changed = model["predicted"].copy()
    changed[np.setdiff1d(np.arange(len(changed)), selected)] += 1000.
    np.testing.assert_allclose(estimate(observer, changed)["mean"], 0., atol=1e-12)
    motor, anchor, covariance = make_case(cases()[0])
    _, plan = holding_plans(anchor, motor)
    empty = mixture_model(anchor, motor, plan, feasible_times(plan), covariance)
    e = design(empty, fixed_positions(empty["times"], "spread"))
    result = estimate(e, empty["predicted"])
    assert result["posterior"][0, 0] == pytest.approx(1.)
    assert result["mean"][0] == 0.
