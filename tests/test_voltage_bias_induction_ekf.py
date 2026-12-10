from copy import deepcopy
from dataclasses import asdict

import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF
from control.voltage_bias_induction_ekf import VoltageBiasInductionEKF, bias_derivative, bias_transition
from control.bias_aware_coupled_preview import preview
from control.timestamped_current_observer import TimestampedCurrentObserver
from control.current_only_speed_foc import SpeedFocConfig
from tools.verify_voltage_bias_transition import check_anchor


def motor():
    return ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)


def snapshot(delay=0):
    return dict(estimated=[.7, .05, .35, 0., 3., .01, 0., 0., 0., 0.],
        covariance=(np.eye(10)*.001).tolist(), measurement_covariance=(np.eye(2)*.0001).tolist(),
        process_density=[1e-5]*10, nominal=asdict(motor()),
        config=asdict(SpeedFocConfig(speed_bandwidth=80., load_feedforward=True,
            torque_limit=.6, current_limit=1.25)), current_integral=[0., 0.], speed_integral=0.,
        speed_reference=3., vdc=325., time_s=.8, prediction_limit=1.25, delay_steps=delay)


@pytest.mark.parametrize('operation', [bias_derivative, lambda x, u, n: bias_transition(x, u, .0001, n)])
def test_twelve_state_analytic_jacobians_match_finite_differences(operation):
    x = np.array([.7, .05, .35, .03, 120., .3, .1, -.1, -.16, .18, .7, -.4])
    before = x.copy()
    _, jac = operation(x, np.array([5., 3.]), motor())
    for j in range(12):
        delta = np.zeros(12)
        delta[j] = 1e-6
        pair = [operation(x+sign*delta, np.array([5., 3.]), motor())[0] for sign in (-1, 1)]
        np.testing.assert_allclose(jac[:, j], (pair[1]-pair[0])/2e-6, rtol=4e-5, atol=3e-6)
    np.testing.assert_array_equal(x, before)


def test_full_transition_matches_independent_motor_and_all_twelve_directions():
    record = check_anchor(dict(seed=108200, scenario='synthetic', start_step=8000, snapshot=snapshot()))
    assert record['state_match']
    assert len(record['directions']) == 12
    assert all(d['passed'] for d in record['directions'])


def test_zero_bias_zero_variance_exactly_reduces_to_joint10_and_joseph_is_psd():
    old = LeakageAdaptiveInductionEKF(motor(), np.eye(2)*.0001)
    new = VoltageBiasInductionEKF(motor(), np.eye(2)*.0001, bias_variance=0.)
    old.x[:6] = [.7, .05, .35, .03, 3., .01]
    new.restore_joint10(old.x, old.p, old.q_spectral)
    for k in range(20):
        old.predict((5., 3.), .0001)
        new.predict((5., 3.), .0001)
        current = old.x[:2]+np.array([.001, -.001])
        old.correct(current)
        new.correct(current)
        np.testing.assert_allclose(new.x[:10], old.x, atol=1e-11)
        np.testing.assert_allclose(new.p[:10, :10], old.p, atol=1e-11)
        np.testing.assert_array_equal(new.x[10:], np.zeros(2))
        assert np.linalg.eigvalsh(new.p).min() >= -1e-10


def test_delayed_replay_keeps_twelve_state_covariance_and_static_bias_q():
    obs = VoltageBiasInductionEKF(motor(), np.eye(2)*.0001)
    replay = TimestampedCurrentObserver(obs, history_steps=16, robust_nis_limit=25.)
    for _ in range(4):
        replay.predict((.1, .2), .0001)
    replay.correct((.01, .02), 1)
    assert replay.replay_steps == 3
    assert obs.x.shape == (12,) and obs.p.shape == (12, 12)
    np.testing.assert_array_equal(obs.q_spectral[10:], np.zeros(2))
    assert np.linalg.eigvalsh(obs.p).min() >= -1e-10


@pytest.mark.parametrize('mode', ['bias_observer', 'bias_projected'])
def test_no_measured_currents_means_no_access_to_hypothetical_bias_or_speed(mode):
    source = snapshot(3)
    before = deepcopy(source)
    mask = np.zeros(20, dtype=bool)
    base = preview(source, mode=mode, frequency_hz=80, steps=20, received=mask)
    delta = np.zeros(14)
    delta[4], delta[6], delta[10] = 2., .02, 3.
    altered = preview(source, mode=mode, frequency_hz=80, steps=20, received=mask, perturbation=delta)
    assert base['failure'] is altered['failure'] is None
    np.testing.assert_array_equal(base['commands'], altered['commands'])
    np.testing.assert_array_equal(base['observer_estimates'], altered['observer_estimates'])
    assert not np.allclose(base['hypothetical_states'], altered['hypothetical_states'])
    assert source == before


@pytest.mark.parametrize('mode', ['joint10', 'bias_observer', 'bias_projected'])
def test_scope_restored_and_equal_reference_budget_with_complete_current_feedback(mode):
    from control import current_only_coupled_preview as frozen
    old_class, old_controller = frozen.LeakageAdaptiveInductionEKF, frozen.CurrentConstrainedCommissioningFOC
    result = preview(snapshot(), mode=mode, frequency_hz=80)
    assert result['failure'] is None and result['completed_steps'] == 1000
    assert result['flux_reference_norm_budget_wb2s'] == pytest.approx(.1*(.35*.05)**2/2, abs=1e-14)
    assert frozen.LeakageAdaptiveInductionEKF is old_class
    assert frozen.CurrentConstrainedCommissioningFOC is old_controller


@pytest.mark.parametrize('prior', [-1., float('nan')])
def test_invalid_bias_prior_rejected(prior):
    with pytest.raises(ValueError):
        VoltageBiasInductionEKF(motor(), np.eye(2), bias_variance=prior)


def test_invalid_restore_and_voltage_rejected():
    obs = VoltageBiasInductionEKF(motor(), np.eye(2))
    with pytest.raises(ValueError):
        obs.restore_joint10(np.zeros(9), np.eye(10), np.zeros(10))
    with pytest.raises(ValueError):
        obs.predict((float('nan'), 0.), .0001)
