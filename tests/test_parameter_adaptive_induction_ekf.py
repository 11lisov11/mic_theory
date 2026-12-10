import numpy as np
import pytest

from control.parameter_adaptive_induction_ekf import (
    ParameterAdaptiveInductionEKF, augmented_derivative, augmented_transition, motor_from_logs,
)
from control.current_only_induction_ekf import ObserverMotor


def motor():
    return ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)


@pytest.mark.parametrize("transition", [False, True])
def test_all_nine_tangents_match_independent_finite_difference(transition):
    x = np.array([.3, -.4, .2, .1, 100., .2, .13, -.1, -.15])
    voltage = np.array([12., 23.])
    fn = (lambda z: augmented_transition(z, voltage, 1e-4, motor())) if transition else (
        lambda z: augmented_derivative(z, voltage, motor()))
    _, jac = fn(x)
    numerical = np.column_stack([(fn(x+np.eye(9)[i]*1e-6)[0]-fn(x-np.eye(9)[i]*1e-6)[0])/2e-6
                                 for i in range(9)])
    np.testing.assert_allclose(jac, numerical, rtol=2e-5, atol=2e-5)


def test_unexcited_measurements_do_not_identify_parameters():
    obs = ParameterAdaptiveInductionEKF(motor(), np.eye(2)*1e-4)
    for _ in range(100):
        obs.correct((0., 0.))
        obs.predict((0., 0.), 1e-4)
    np.testing.assert_array_equal(obs.x, np.zeros(9))
    assert np.all(np.diag(obs.p)[6:] >= .04)
    assert np.linalg.eigvalsh(obs.p).min() >= -1e-10


def test_positive_inductance_and_confidence_conditioning():
    obs = ParameterAdaptiveInductionEKF(motor(), np.eye(2)*1e-4, active=(True, False, False))
    obs.x[6] = .2
    assert obs.controller_motor(confidence=True).rs == motor().rs
    obs.p[6, 6] *= .5
    assert obs.controller_motor(confidence=True).rs == pytest.approx(motor().rs*np.exp(.1))
    updated = motor_from_logs(motor(), [.5, -.5, -.7])
    assert updated.leakage > 0
    assert updated.ls-updated.lm == pytest.approx(motor().ls-motor().lm)
    with pytest.raises(ValueError):
        ParameterAdaptiveInductionEKF(motor(), np.eye(2), parameter_density=-1)
