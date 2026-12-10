import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from control.current_only_speed_foc import CurrentOnlySpeedFOC, SpeedFocConfig
from control.parameter_adaptive_induction_ekf import augmented_transition
from control.control_relevant_parameter_information import (
    predicted_parameter_history, conditional_parameter_information,
    controller_parameter_map, command_uncertainty,
)


def motor():
    return ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)


def test_all_state_parameter_voltage_and_offset_tangents():
    x = np.array([.3, -.4, .2, .1, 100., .2, .1, -.1, -.15])
    commands = np.tile([12., 23.], (12, 1))
    _, s = predicted_parameter_history(x, commands, 1e-4, motor())
    columns = []
    for j in range(13):
        predictions = []
        for sign in (-1, 1):
            state = x.copy()
            voltage = commands.copy()
            if j < 9:
                state[j] += sign*1e-6
            elif j < 11:
                voltage[:, j-9] += sign*1e-6
            history = []
            for u in voltage:
                state, _ = augmented_transition(state, u, 1e-4, motor())
                observed = state[:2].copy()
                if j >= 11:
                    observed[j-11] += sign*1e-6
                history.append(observed)
            predictions.append(np.array(history))
        columns.append((predictions[1]-predictions[0])/2e-6)
    np.testing.assert_allclose(s, np.stack(columns, axis=2), rtol=3e-5, atol=3e-6)


def test_zero_excitation_and_noise_monotonicity():
    _, s = predicted_parameter_history(np.zeros(9), np.zeros((30, 2)), 1e-4, motor())
    info = conditional_parameter_information(s, np.eye(2)*1e-4)
    np.testing.assert_array_equal(info["conditional_fisher"], np.zeros((3, 3)))
    np.testing.assert_allclose(info["target_posterior"], np.eye(3))
    s = np.random.default_rng(1).normal(size=(30, 2, 13))
    a = conditional_parameter_information(s, np.eye(2))
    b = conditional_parameter_information(s, np.eye(2)*4)
    np.testing.assert_allclose(a["conditional_fisher"], b["conditional_fisher"]*4)
    assert np.linalg.eigvalsh(b["target_posterior"]-a["target_posterior"]).min() > 0


def test_nuisance_span_invariance_and_confounding():
    rng = np.random.default_rng(2)
    s = rng.normal(size=(30, 2, 13))
    info = conditional_parameter_information(s, np.eye(2))
    changed = s.copy()
    nuisance = [0, 1, 2, 3, 4, 5, 9, 10, 11, 12]
    mixing = rng.normal(size=(10, 10))
    changed[:, :, nuisance] = s[:, :, nuisance]@mixing
    np.testing.assert_allclose(info["conditional_fisher"],
        conditional_parameter_information(changed, np.eye(2))["conditional_fisher"], atol=1e-12)
    s[:, :, 6:9] = s[:, :, :3]
    np.testing.assert_array_equal(conditional_parameter_information(s, np.eye(2))["conditional_fisher"], np.zeros((3, 3)))
    with pytest.raises(ValueError):
        conditional_parameter_information(s, np.zeros((2, 2)))


def test_controller_map_does_not_mutate_live_integrators():
    controller = CurrentOnlySpeedFOC(motor(), SpeedFocConfig(load_feedforward=True))
    controller.current_integral[:] = [1., -2.]
    controller.speed_integral = .1
    x = np.array([.7, .4, .35, 0., 30., .2, 0., 0., 0.])
    g = controller_parameter_map(controller, x, motor(), speed_reference=30., vdc=325., time_s=1., dt=1e-4)
    assert np.linalg.norm(g) > 0
    np.testing.assert_array_equal(controller.current_integral, [1., -2.])
    assert controller.speed_integral == .1
    info = dict(target_posterior=np.eye(3))
    assert command_uncertainty(info, g)["information_reduction_fraction"] == pytest.approx(0.)


def test_joint_rotation_and_extra_nuisance_cannot_create_information():
    rng = np.random.default_rng(4)
    sensitivity = rng.normal(size=(30, 2, 13))
    covariance = np.array([[.0001, .00012], [.00012, .0009]])
    angle = .731
    rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    base = conditional_parameter_information(sensitivity, covariance)
    turned = conditional_parameter_information(np.einsum("ij,njk->nik", rotation, sensitivity), rotation@covariance@rotation.T)
    np.testing.assert_allclose(base["conditional_fisher"], turned["conditional_fisher"], rtol=1e-12)
    known = conditional_parameter_information(sensitivity, covariance, sensor_offsets=False, voltage_bias=False)
    assert np.linalg.eigvalsh(known["conditional_fisher"]-base["conditional_fisher"]).min() >= -1e-9
    assert np.linalg.eigvalsh(base["target_posterior"]-known["target_posterior"]).min() >= -1e-12
    g = rng.normal(size=(2, 3))
    assert command_uncertainty(base, g)["conditional_command_variance_v2"] == pytest.approx(
        command_uncertainty(turned, rotation@g)["conditional_command_variance_v2"])
