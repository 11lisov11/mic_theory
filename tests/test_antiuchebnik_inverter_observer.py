import numpy as np
from control.current_only_induction_ekf import ObserverMotor
from control.antiuchebnik_inverter_observer import signed_derivative, signed_transition, SignedVoltageInductionEKF
from control.leakage_adaptive_induction_ekf import augmented_transition

MOTOR = ObserverMotor(8., 20., .485, .484, .482, .00008, .00012, 1)


def test_signed_jacobian_and_discrete_transition():
    x = np.array([.013, -.03, .15, .12, 30., .3, .03, -.02, .04, -.01, .8, -.6])
    u = np.array([20., 10.])
    for fun in (lambda z: signed_derivative(z, u, MOTOR), lambda z: signed_transition(z, u, 1e-4, MOTOR)):
        _, analytic = fun(x)
        numeric = np.column_stack([(fun(x+np.eye(12)[j]*1e-6)[0]-fun(x-np.eye(12)[j]*1e-6)[0])/2e-6 for j in range(12)])
        np.testing.assert_allclose(analytic, numeric, rtol=2e-5, atol=2e-5)


def test_zero_nuisance_reduces_to_joint10_and_covariance_is_psd():
    x = np.array([.2, -.1, .12, .07, 25., .1, 0., 0., 0., 0.])
    a, _ = augmented_transition(x, np.array([15., 8.]), 1e-4, MOTOR)
    b, _ = signed_transition(np.r_[x, 0., 0.], np.array([15., 8.]), 1e-4, MOTOR)
    np.testing.assert_allclose(a, b[:10], atol=1e-12, rtol=1e-12)
    observer = SignedVoltageInductionEKF(MOTOR, np.eye(2)*.0001)
    for _ in range(30):
        observer.correct((.05, -.03))
        observer.predict((2., 1.), 1e-4)
    assert np.linalg.eigvalsh(observer.p).min() >= -1e-10
