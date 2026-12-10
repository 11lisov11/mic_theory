import numpy as np
import pytest

from control.temporal_contrast_probe import (
    TIMES, T, AMPLITUDE, BASE_OMEGA, coefficients, schedule, budgets, estimate_dc, design, geometry, plan,
)
from tools.study_temporal_contrast_probe import prerequisites, run_trial, sign_p, summarize, SEEDS, CASES, ARMS


def test_unprobed_exact_temporal_alias_abstains_not_pseudoinverse_truth():
    phase = BASE_OMEGA*TIMES
    x = design(TIMES, phase)
    np.testing.assert_allclose(x[:, 3], .5+.5*x[:, 1], atol=2e-15)
    result = estimate_dc(times=TIMES, commanded_probe_phase=phase, measured_response=np.ones((1000, 2)))
    assert not result['usable'] and result['rank'] < 5 and result['estimate'] is None


@pytest.mark.parametrize('x,signs', [(0., (1, 1, 1)), (1/3, (1, 1, 1)),
    (1/3, (1, 1, -1)), (2/3, (-1, -1, -1))])
def test_energy_derivative_and_endpoint_identities(x, signs):
    a = coefficients(x, signs)
    t = np.linspace(0., T, 10001)
    phase = schedule(t, a)
    p = phase-BASE_OMEGA*t
    b = budgets(a)
    assert p[0] == 0. and abs(p[-1]) < 1e-15
    assert np.trapezoid(p*p, t) == pytest.approx(.0025, abs=1e-14)
    derivative = AMPLITUDE*(2*np.pi/T)*(np.cos(2*np.pi*np.outer(t/T, [1., 3., 5.]))@(a*np.array([1., 3., 5.])))
    assert np.trapezoid(derivative*derivative, t) == pytest.approx(b['derivative_energy_rad2_per_s'], abs=1e-12)


def test_noisefree_bias_recovered_without_true_parameter_inputs():
    a = coefficients(1/3)
    p = schedule(TIMES, a)
    theta = np.arange(10).reshape(5, 2)*.03
    result = estimate_dc(times=TIMES, commanded_probe_phase=p, measured_response=design(TIMES, p)@theta)
    assert result['usable']
    np.testing.assert_allclose(result['estimate'], theta[0], atol=1e-13)
    with pytest.raises(TypeError):
        estimate_dc(times=TIMES, commanded_probe_phase=p, measured_response=design(TIMES, p)@theta, true_phase=p)


def test_phase_sign_changes_information_not_power_spectrum_or_rate_energy():
    plus, minus = coefficients(1/3), coefficients(1/3, (1, 1, -1))
    np.testing.assert_array_equal(plus**2, minus**2)
    assert budgets(plus) == budgets(minus)
    gp, gm = [geometry(TIMES, schedule(TIMES, a)) for a in (plus, minus)]
    assert gp['usable'] and gm['usable']
    assert gp['dc_variance_factor'] < gm['dc_variance_factor']


def test_planning_has_no_observation_interface_and_all_bounds_hold():
    result = plan()
    assert not result['observation_inputs_used'] and not result['hardware_legal_command_claim']
    for c in result['candidates']:
        assert c['budgets']['peak_deviation_upper_rad'] <= .18
        assert c['budgets']['peak_rate_deviation_upper_rad_s'] <= 6.


def test_prerequisite_keeps_strong_reference_and_effect_target_even_if_prediction_small():
    result = prerequisites(plan())
    assert result['prerequisites_passed']
    assert result['selected_is_strong_fixed_reference']
    assert result['primary_effect_target_unchanged'] == .85


def test_common_seed_determinism_without_model_truth_in_estimator():
    a = coefficients(0.)
    assert run_trial(820600, 'matched_ar', 'single3', a) == run_trial(820600, 'matched_ar', 'single3', a)


def test_seed_unit_sign_test_and_complete_registry():
    assert sign_p([-1.]*48)['p_one_sided'] == 2**-48
    assert sign_p([0.]*48)['p_one_sided'] == 1.
    with pytest.raises(ValueError):
        sign_p([-1.]*47)
    rows = [dict(seed=s, case=c, arm=a, usable=a != 'unprobed', failure=None,
        error_norm=None if a == 'unprobed' else (1. if a == 'single3' else .7),
        budgets=budgets(np.zeros(3) if a == 'unprobed' else coefficients(0.)))
        for s in SEEDS for c in CASES for a in ARMS]
    assert summarize(rows)['full_transfer_gate_passed']
    with pytest.raises(ValueError):
        summarize(rows[:-1])
    next(r for r in rows if r['case'] == 'matched_iid' and r['arm'] == 'planned').update(usable=False, error_norm=None)
    assert all(p['holm_p'] is None for p in summarize(rows)['primary'])


@pytest.mark.parametrize('rho', (1., -1., np.nan))
def test_invalid_declared_noise_model_rejected(rho):
    with pytest.raises(ValueError):
        estimate_dc(times=TIMES, commanded_probe_phase=BASE_OMEGA*TIMES, measured_response=np.ones((1000, 2)), noise_rho=rho)
