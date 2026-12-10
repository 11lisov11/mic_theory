from copy import deepcopy

import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF, motor_from_logs
from control.voltage_bias_induction_ekf import VoltageBiasInductionEKF
from control.odd_voltage_induction_ekf import (
    OddVoltageInductionEKF, nuisance_derivative, nuisance_transition, CURRENT_SCALE_A,
)
from control.odd_voltage_observer_replay import MODES, replay_tape
from control.timestamped_current_observer import TimestampedCurrentObserver
from tools.study_common_command_observers import capture_tape


def motor():
    return ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)


def state(constant, current):
    return np.r_[current, [.35, .03, 120., .3, .1, -.1, -.16, .18],
                 [.7, -.4] if constant else [], [.3, -.6]]


@pytest.mark.parametrize('constant', [False, True])
@pytest.mark.parametrize('current', [[0., 0.], [.012, -.024], [.7, -.8]])
@pytest.mark.parametrize('discrete', [False, True])
def test_jacobians_all_directions(constant, current, discrete):
    x, u = state(constant, current), np.array([5., 3.])
    before = x.copy()
    def operation(v):
        if discrete:
            return nuisance_transition(v, u, .0001, motor(), constant=constant)
        return nuisance_derivative(v, u, motor(), constant=constant)
    _, jac = operation(x)
    for j in range(len(x)):
        delta = np.zeros(len(x)); delta[j] = 1e-6
        finite = (operation(x+delta)[0]-operation(x-delta)[0])/2e-6
        np.testing.assert_allclose(jac[:, j], finite, rtol=5e-5, atol=4e-6)
    np.testing.assert_array_equal(x, before)


def independent_state_derivative(x, u, constant):
    m = motor_from_logs(motor(), x[6:10])
    odd = x[12:14] if constant else x[10:12]
    v = u+odd*np.tanh(x[:2]/CURRENT_SCALE_A)+(x[10:12] if constant else 0.)
    i, flux, w, load = x[:2], x[2:4], x[4], x[5]
    dflux = m.rr/m.lr*(m.lm*i-flux)+m.pole_pairs*w*np.array([-flux[1], flux[0]])
    di = (v-m.rs*i-m.lm/m.lr*dflux)/m.leakage
    torque = 1.5*m.pole_pairs*m.lm/m.lr*(flux[0]*i[1]-flux[1]*i[0])
    return np.r_[di, dflux, (torque-load-m.friction*w)/m.inertia, np.zeros(len(x)-5)]


@pytest.mark.parametrize('constant', [False, True])
def test_independent_state_only_rk4(constant):
    x, u, dt = state(constant, [.015, -.025]), np.array([5., 3.]), .0001
    k1 = independent_state_derivative(x, u, constant)
    k2 = independent_state_derivative(x+.5*dt*k1, u, constant)
    k3 = independent_state_derivative(x+.5*dt*k2, u, constant)
    k4 = independent_state_derivative(x+dt*k3, u, constant)
    expected = x+dt*(k1+2*k2+2*k3+k4)/6
    np.testing.assert_allclose(nuisance_transition(x, u, dt, motor(), constant=constant)[0],
                               expected, rtol=1e-13, atol=1e-13)


@pytest.mark.parametrize('constant', [False, True])
def test_zero_nuisance_prior_reduces_to_joint10(constant):
    old = LeakageAdaptiveInductionEKF(motor(), np.eye(2)*.0001)
    new = OddVoltageInductionEKF(motor(), old.r, constant=constant,
                                odd_variance=0., constant_variance=0.)
    old.x[:6] = [.7, .05, .35, .03, 3., .01]
    new.restore_joint10(old.x, old.p, old.q_spectral)
    for _ in range(20):
        for obs in (old, new): obs.predict((5., 3.), .0001)
        current = old.x[:2]+np.array([.001, -.001])
        for obs in (old, new): obs.correct(current)
        np.testing.assert_allclose(new.x[:10], old.x, rtol=1e-12, atol=1e-11)
        np.testing.assert_allclose(new.p[:10, :10], old.p, rtol=1e-12, atol=1e-11)
        np.testing.assert_array_equal(new.x[10:], np.zeros(len(new.x)-10))
        assert np.linalg.eigvalsh(new.p).min() >= -1e-10


def test_constant_only_reduces_to_historical_joint12():
    old = VoltageBiasInductionEKF(motor(), np.eye(2)*.0001)
    new = OddVoltageInductionEKF(motor(), old.r, constant=True, odd_variance=0.)
    for _ in range(20):
        for obs in (old, new):
            obs.predict((.1, .2), .0001); obs.correct((.01, .02))
        np.testing.assert_allclose(new.x[:12], old.x, rtol=1e-12, atol=1e-11)
        np.testing.assert_allclose(new.p[:12, :12], old.p, rtol=1e-12, atol=1e-11)
        np.testing.assert_array_equal(new.x[12:], np.zeros(2))


@pytest.mark.parametrize('constant', [False, True])
def test_delayed_replay_dimensions_psd_and_q(constant):
    obs = OddVoltageInductionEKF(motor(), np.eye(2)*.0001, constant=constant)
    replay = TimestampedCurrentObserver(obs, history_steps=16, robust_nis_limit=25.)
    for _ in range(4): replay.predict((.1, .2), .0001)
    replay.correct((.01, .02), 1)
    assert replay.replay_steps == 3
    assert len(obs.x) == (14 if constant else 12)
    assert obs.p.shape == (len(obs.x), len(obs.x))
    assert np.linalg.eigvalsh(obs.p).min() >= -1e-10
    np.testing.assert_array_equal(obs.q_spectral[10:], np.zeros(len(obs.x)-10))


@pytest.fixture
def tape():
    return capture_tape(motor(), 108204, 'composite', 'constant', duration=.002)[1]


@pytest.mark.parametrize('mode', MODES)
def test_replay_readonly_causal_prefix(tape, mode):
    original, changed = deepcopy(tape), deepcopy(tape)
    for step in changed['steps'][10:]:
        step['command'] = [100., -100.]
        if step['measurement']: step['measurement']['current'] = [5., -5.]
    result = replay_tape(tape, mode, stop_index=10)
    assert result['failure'] is None and result['completed_steps'] == 10
    assert result == replay_tape(changed, mode, stop_index=10)
    assert tape == original


@pytest.mark.parametrize('field', ['true_speed', 'true_angle', 'distortion', 'physical_voltage'])
def test_hidden_inputs_rejected(tape, field):
    tape[field] = 0.
    with pytest.raises(ValueError): replay_tape(tape, MODES[0])


@pytest.mark.parametrize('kwargs', [{'odd_variance': -1.}, {'constant_variance': float('nan')}, {'constant': 1}])
def test_invalid_priors_rejected(kwargs):
    with pytest.raises(ValueError): OddVoltageInductionEKF(motor(), np.eye(2), **kwargs)


def test_invalid_prefix_voltage_interval_restore_and_mode(tape):
    for index in (0, 21, True, 1.5):
        with pytest.raises(ValueError): replay_tape(tape, MODES[0], stop_index=index)
    with pytest.raises(ValueError): replay_tape(tape, 'oracle')
    obs = OddVoltageInductionEKF(motor(), np.eye(2))
    with pytest.raises(ValueError): obs.predict((float('nan'), 0.), .0001)
    with pytest.raises(ValueError): obs.predict((0., 0.), -.1)
    with pytest.raises(ValueError): obs.restore_joint10(np.zeros(9), np.eye(10), np.zeros(10))
