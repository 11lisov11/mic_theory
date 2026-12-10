from dataclasses import replace

import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor, rk4_transition
from control.current_residual_sensitivity import predicted_current_sensitivity, conditional_information


MOTOR = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
STATE = np.array([.4, .2, .14, .05, 10., .03])


def outputs(state, commands, motor):
    currents = []
    for voltage in commands:
        state, _ = rk4_transition(state, voltage, .0001, motor)
        currents.append(state[:2])
    return np.array(currents)


def test_all_seven_tangents_match_independent_central_differences():
    commands = np.array([[4., 5.], [2., -3.], [-2., 7.], [8., 1.]]*4)
    predictions, sensitivity = predicted_current_sensitivity(STATE, commands, .0001, MOTOR)
    np.testing.assert_allclose(predictions, outputs(STATE.copy(), commands, MOTOR), atol=1e-14)
    for j in range(7):
        eps = 1e-6
        if j == 6:
            a = outputs(STATE.copy(), commands, replace(MOTOR, rs=MOTOR.rs+eps))
            b = outputs(STATE.copy(), commands, replace(MOTOR, rs=MOTOR.rs-eps))
        else:
            perturbation = np.eye(6)[j]*eps
            a = outputs(STATE+perturbation, commands, MOTOR)
            b = outputs(STATE-perturbation, commands, MOTOR)
        np.testing.assert_allclose(sensitivity[:, :, j], (a-b)/(2*eps), rtol=3e-5, atol=2e-8)


def test_unexcited_zero_state_has_no_load_or_rs_information():
    _, sensitivity = predicted_current_sensitivity(np.zeros(6), np.zeros((32, 2)), .0001, MOTOR)
    info = conditional_information(sensitivity, np.eye(2)*.0001, [.05, .05, .02, .02, 5., .05, 1.])
    assert info["smallest_singular_value"] == 0.
    assert not info["local_rank_two"]
    assert info["residual_cosine"] is None


def test_information_is_invariant_to_rotating_alpha_beta_axes():
    commands = np.array([[4., 5.], [2., -3.], [-2., 7.], [8., 1.]]*8)
    r = np.array([[.0001, .00008], [.00008, .0009]])
    _, sensitivity = predicted_current_sensitivity(STATE, commands, .0001, MOTOR)
    a = conditional_information(sensitivity, r, [.05, .05, .02, .02, 5., .05, 1.])
    angle = .7
    rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    rotated = np.einsum("ij,njk->nik", rotation, sensitivity)
    b = conditional_information(rotated, rotation@r@rotation.T, [.05, .05, .02, .02, 5., .05, 1.])
    np.testing.assert_allclose(a["conditional_fisher"], b["conditional_fisher"], rtol=1e-6, atol=1e-8)


def test_invalid_inputs_rejected():
    with pytest.raises(ValueError):
        predicted_current_sensitivity(STATE, np.zeros((0, 2)), .0001, MOTOR)
    with pytest.raises(ValueError):
        predicted_current_sensitivity(STATE, [[0., 0.]], 0., MOTOR)
    with pytest.raises(ValueError):
        conditional_information(np.zeros((2, 2, 7)), np.eye(2), [1.]*6)
    with pytest.raises(ValueError):
        conditional_information(np.zeros((2, 2, 7)), np.array([[1., 2.], [2., 1.]]), [1.]*7)


def test_targets_hidden_in_nuisance_directions_have_zero_conditional_rank():
    rng = np.random.default_rng(192)
    nuisance = rng.normal(size=(32, 5))
    targets = nuisance@rng.normal(size=(5, 2))
    s = np.column_stack((nuisance, targets)).reshape(16, 2, 7)
    info = conditional_information(s, np.eye(2), [1.]*7)
    assert info["nuisance_rank"] == 5
    assert not info["local_rank_two"]
    assert info["smallest_singular_value"] == 0.


def test_extra_independent_samples_cannot_reduce_conditional_fisher():
    rng = np.random.default_rng(193)
    s = rng.normal(size=(32, 2, 7))
    a = conditional_information(s[:16], np.eye(2), [1.]*7)
    b = conditional_information(s, np.eye(2), [1.]*7)
    extra = np.array(b["conditional_fisher"])-np.array(a["conditional_fisher"])
    assert np.linalg.eigvalsh(extra).min() > -1e-10
