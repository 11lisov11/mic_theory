import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from control.parameter_adaptive_induction_ekf import ParameterAdaptiveInductionEKF, augmented_derivative as original_derivative
from control import leakage_adaptive_induction_ekf as leak


def nominal():
    return ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)


def state():
    return np.array([.7, .5, .35, .03, 120., .3, .1, -.1, -.16, .18])


def test_analytic_continuous_and_rk4_jacobians_match_finite_differences():
    x, voltage, eps = state(), np.array([12., 48.]), 1e-6
    for function, args in ((leak.augmented_derivative, (nominal(),)),
                           (leak.augmented_transition, (.0001, nominal()))):
        value, jac = function(x, voltage, *args)
        finite = np.empty_like(jac)
        for k in range(10):
            shifted = np.eye(10)[k]*eps
            finite[:, k] = (function(x+shifted, voltage, *args)[0]-function(x-shifted, voltage, *args)[0])/(2*eps)
        np.testing.assert_allclose(jac, finite, rtol=3e-5, atol=3e-5)
        assert np.all(np.isfinite(value))


def test_zero_leakage_log_recovers_old_nine_state_dynamics():
    x = state()
    x[-1] = 0.
    f9, a9 = original_derivative(x[:9], np.array([5., 52.]), nominal())
    f10, a10 = leak.augmented_derivative(x, np.array([5., 52.]), nominal())
    np.testing.assert_allclose(f10[:9], f9, rtol=1e-12, atol=1e-10)
    np.testing.assert_allclose(a10[:9, :9], a9, rtol=1e-10, atol=1e-7)


def test_inactive_leakage_state_preserves_frozen_observer_predictions_and_corrections():
    r = np.eye(2)*.001
    old, new = ParameterAdaptiveInductionEKF(nominal(), r), leak.LeakageAdaptiveInductionEKF(nominal(), r, active=(True, True, True, False))
    for k in range(50):
        current = (.3*np.sin(.2*k), .15*np.cos(.2*k))
        old.correct(current)
        new.correct(current)
        voltage = (2.*np.sin(.2*k), 3.*np.cos(.2*k))
        old.predict(voltage, .0001)
        new.predict(voltage, .0001)
    np.testing.assert_allclose(new.x[:9], old.x, rtol=1e-8, atol=1e-9)
    np.testing.assert_allclose(new.p[:9, :9], old.p, rtol=1e-7, atol=1e-9)
    assert new.x[-1] == 0. and new.p[-1, -1] == 0.


def test_positive_inductance_family_covariance_and_validation():
    for values in ([.7]*4, [-.7]*4, [.2, -.2, -.7, .7]):
        m = leak.motor_from_logs(nominal(), values)
        assert m.ls*m.lr > m.lm**2 and m.leakage > 0.
        assert (m.ls-m.lm)/(m.lr-m.lm) == pytest.approx((nominal().ls-nominal().lm)/(nominal().lr-nominal().lm))
    obs = leak.LeakageAdaptiveInductionEKF(nominal(), np.eye(2)*.001)
    for k in range(30):
        obs.predict((1., 2.), .0001)
        obs.correct((.05, .08))
    np.testing.assert_allclose(obs.p, obs.p.T)
    assert np.linalg.eigvalsh(obs.p).min() >= -1e-10
    with pytest.raises(ValueError):
        obs.correct((float("nan"), 0.))
    with pytest.raises(ValueError):
        obs.predict((0., 0.), -1.)
    with pytest.raises(ValueError):
        leak.LeakageAdaptiveInductionEKF(nominal(), np.eye(2), active=(True, True, True))
