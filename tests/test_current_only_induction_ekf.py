"""Check EKF model derivatives and covariance numerics independently."""

import numpy as np
import pytest

from control.current_only_induction_ekf import (
    CurrentOnlyInductionEKF, ObserverMotor, derivative_and_jacobian, rk4_transition,
)


def motor():
    return ObserverMotor(7.8, 20.0, 0.485, 0.484, 0.482, 0.00015, 0.0001, 1)


def test_analytic_jacobian_matches_finite_difference():
    x = np.array([0.3, -0.4, 0.2, 0.1, 100.0, 0.2])
    voltage = np.array([12.0, 23.0])
    _, jac = derivative_and_jacobian(x, voltage, motor())
    numeric = np.column_stack([
        (derivative_and_jacobian(x + np.eye(6)[i] * 1e-6, voltage, motor())[0]
         - derivative_and_jacobian(x - np.eye(6)[i] * 1e-6, voltage, motor())[0]) / 2e-6
        for i in range(6)])
    np.testing.assert_allclose(jac, numeric, rtol=1e-6, atol=1e-5)


def test_transition_jacobian_matches_rk4_finite_difference():
    x = np.array([0.3, -0.4, 0.2, 0.1, 100.0, 0.2])
    voltage = np.array([12.0, 23.0])
    _, transition = rk4_transition(x, voltage, 1e-4, motor())
    numeric = np.column_stack([
        (rk4_transition(x + np.eye(6)[i] * 1e-6, voltage, 1e-4, motor())[0]
         - rk4_transition(x - np.eye(6)[i] * 1e-6, voltage, 1e-4, motor())[0]) / 2e-6
        for i in range(6)])
    np.testing.assert_allclose(transition, numeric, rtol=1e-6, atol=1e-7)


def test_zero_trajectory_keeps_psd_covariance():
    observer = CurrentOnlyInductionEKF(motor(), np.array([[0.0001, 0.0001], [0.0001, 0.0009]]))
    for _ in range(200):
        observer.correct((0.0, 0.0))
        observer.predict((0.0, 0.0), 1e-4)
    np.testing.assert_array_equal(observer.x, np.zeros(6))
    assert np.min(np.linalg.eigvalsh(observer.p)) >= -1e-10
    # With zero flux/current, these measurements cannot identify shaft speed.
    assert observer.p[4, 4] >= 30.0**2


def test_nonpositive_noise_covariance_rejected():
    with pytest.raises(ValueError, match="positive definite"):
        CurrentOnlyInductionEKF(motor(), np.zeros((2, 2)))
