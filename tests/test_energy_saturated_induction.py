from dataclasses import replace

import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor, derivative_and_jacobian
from models.energy_saturated_induction import (
    EnergyMotor, magnetic_quantities, dynamics, dynamics_and_jacobians, output_and_jacobian, predicted_history,
)


def model(kappa=.4):
    return EnergyMotor(ObserverMotor(8., 21., .485, .484, .482, 8e-5, .0001, 1), kappa)


def test_currents_and_hessian_are_energy_derivatives_and_positive():
    rng = np.random.default_rng(31)
    for saturation in (0., .4, 2.):
        motor = model(saturation)
        for _ in range(8):
            flux = rng.normal(0., .3, 4)
            energy, current, h, _ = magnetic_quantities(flux, motor)
            step = 1e-6
            gradient = np.array([(magnetic_quantities(flux+np.eye(4)[j]*step, motor)[0]
                                  -magnetic_quantities(flux-np.eye(4)[j]*step, motor)[0])/(2*step) for j in range(4)])
            numerical = np.column_stack([(magnetic_quantities(flux+np.eye(4)[j]*step, motor)[1]
                                         -magnetic_quantities(flux-np.eye(4)[j]*step, motor)[1])/(2*step) for j in range(4)])
            np.testing.assert_allclose(current, gradient, rtol=1e-7, atol=1e-8)
            np.testing.assert_allclose(h, numerical, rtol=1e-7, atol=1e-8)
            assert energy >= 0 and np.linalg.eigvalsh(h).min() > 0
            np.testing.assert_allclose(h, h.T)


def test_zero_saturation_matches_existing_linear_state_equations():
    motor = model(0.)
    x = np.array([.3, -.1, .29, -.11, 3., .02])
    current, _, _ = output_and_jacobian(x, motor)
    old = np.concatenate((current, x[2:]))
    f, _, _ = dynamics_and_jacobians(x, [12., -5.], motor)
    _, _, h, _ = magnetic_quantities(x[:4], motor)
    current_derivative = h[:2]@f[:4]
    reference, _ = derivative_and_jacobian(old, np.array([12., -5.]), motor.linear)
    np.testing.assert_allclose(np.concatenate((current_derivative, f[2:])), reference, rtol=1e-11, atol=1e-8)


def test_power_balance_and_rotation_covariance():
    motor = model()
    x = np.array([.30, .1, .29, .095, -3., .02])
    u = np.array([12., -5.])
    f, _, _ = dynamics_and_jacobians(x, u, motor)
    _, current, _, _ = magnetic_quantities(x[:4], motor)
    total_derivative = 1.5*current@f[:4]+motor.linear.inertia*x[4]*f[4]
    expected = 1.5*(current[:2]@u-motor.linear.rs*(current[:2]@current[:2])
                    -motor.linear.rr*(current[2:]@current[2:]))-motor.linear.friction*x[4]**2-x[5]*x[4]
    assert total_derivative == pytest.approx(expected, abs=1e-10)
    angle = .714
    rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    rotated = np.concatenate((rotation@x[:2], rotation@x[2:4], x[4:]))
    rf, _, _ = dynamics_and_jacobians(rotated, rotation@u, motor)
    np.testing.assert_allclose(rf, np.concatenate((rotation@f[:2], rotation@f[2:4], f[4:])), atol=1e-10)


def test_state_parameter_and_history_jacobians_match_finite_differences():
    motor = model()
    x = np.array([.20, .08, .199, .079, 1., .002])
    u = np.array([8., -4.])
    _, jac, params = dynamics_and_jacobians(x, u, motor)
    np.testing.assert_allclose(dynamics(x, u, motor), dynamics_and_jacobians(x, u, motor)[0], atol=1e-12)
    eps = 1e-6
    numeric = np.column_stack([(dynamics_and_jacobians(x+np.eye(6)[j]*eps, u, motor)[0]
                               -dynamics_and_jacobians(x-np.eye(6)[j]*eps, u, motor)[0])/(2*eps) for j in range(6)])
    np.testing.assert_allclose(jac, numeric, rtol=2e-6, atol=2e-5)
    variants = [(replace(motor, linear=replace(motor.linear, **{name: getattr(motor.linear, name)+eps})),
                 replace(motor, linear=replace(motor.linear, **{name: getattr(motor.linear, name)-eps}))) for name in ("rs", "rr")]
    variants.append((replace(motor, saturation=motor.saturation+eps), replace(motor, saturation=motor.saturation-eps)))
    numeric_p = np.column_stack([(dynamics_and_jacobians(x, u, plus)[0]-dynamics_and_jacobians(x, u, minus)[0])/(2*eps)
                                for plus, minus in variants])
    np.testing.assert_allclose(params, numeric_p, rtol=2e-6, atol=2e-5)
    commands = np.tile(u, (3, 1))
    dwell = np.full(3, 5e-5)
    _, s, _ = predicted_history(x, commands, dwell, motor)
    for j in range(9):
        if j < 6:
            plus = predicted_history(x+np.eye(6)[j]*eps, commands, dwell, motor)[0]
            minus = predicted_history(x-np.eye(6)[j]*eps, commands, dwell, motor)[0]
        else:
            plus = predicted_history(x, commands, dwell, variants[j-6][0])[0]
            minus = predicted_history(x, commands, dwell, variants[j-6][1])[0]
        np.testing.assert_allclose(s[:, :, j], (plus-minus)/(2*eps), rtol=5e-5, atol=1e-6)


def test_unexcited_zero_flux_has_no_instantaneous_saturation_direction():
    _, _, h0, _ = magnetic_quantities(np.zeros(4), model(0.))
    _, _, h1, _ = magnetic_quantities(np.zeros(4), model(.8))
    np.testing.assert_allclose(h0, h1)
    assert np.all(magnetic_quantities(np.zeros(4), model())[3] == 0.)
    with pytest.raises(ValueError):
        model(-1.)
