import numpy as np

from control.current_only_induction_ekf import ObserverMotor
from control.four_parameter_current_information import predicted_parameter_history, conditional_parameter_information


def nominal():
    return ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)


def test_all_fourteen_tangents_agree_with_direct_finite_differences():
    rng = np.random.default_rng(310)
    x = np.array([.7, .5, .35, .03, 120., .3, .1, -.1, -.16, .18])
    commands = rng.normal(0., 5., (20, 2))
    _, sensitivity = predicted_parameter_history(x, commands, .0001, nominal())
    eps = 1e-6
    for j in range(14):
        values = []
        for sign in (-1, 1):
            state, bias, offset = x.copy(), np.zeros(2), np.zeros(2)
            if j < 10:
                state[j] += sign*eps
            elif j < 12:
                bias[j-10] += sign*eps
            else:
                offset[j-12] += sign*eps
            values.append(predicted_parameter_history(state, commands, .0001, nominal(), voltage_bias=bias, current_offset=offset)[0])
        np.testing.assert_allclose(sensitivity[:, :, j], (values[1]-values[0])/(2*eps), rtol=3e-5, atol=3e-6)


def test_zero_excitation_cannot_identify_any_of_four_parameters():
    _, sensitivity = predicted_parameter_history(np.zeros(10), np.zeros((40, 2)), .0001, nominal())
    info = conditional_parameter_information(sensitivity, np.eye(2)*.001)
    np.testing.assert_allclose(info["conditional_fisher"], 0., atol=1e-15)
    np.testing.assert_allclose(info["target_posterior"], np.eye(4))


def test_covariance_rotation_nuisance_units_and_noise_monotonicity():
    rng = np.random.default_rng(31)
    sensitivity = rng.normal(size=(80, 2, 14))
    r = np.array([[.001, .0003], [.0003, .003]])
    info = conditional_parameter_information(sensitivity, r)
    noisier = conditional_parameter_information(sensitivity, 2.*r)
    assert noisier["posterior_trace"] > info["posterior_trace"]
    c, s = np.cos(.73), np.sin(.73)
    rotation = np.array([[c, -s], [s, c]])
    rotated = conditional_parameter_information(np.einsum("ij,njk->nik", rotation, sensitivity), rotation@r@rotation.T)
    np.testing.assert_allclose(rotated["conditional_fisher"], info["conditional_fisher"], rtol=1e-12, atol=1e-10)
    scaled = sensitivity.copy()
    scaled[:, :, 0] *= 1e9
    scaled[:, :, 11] *= 1e-9
    invariant = conditional_parameter_information(scaled, r)
    np.testing.assert_allclose(invariant["conditional_fisher"], info["conditional_fisher"], rtol=1e-12, atol=1e-10)


def test_unknown_leakage_target_does_not_create_fake_certainty_in_other_parameters():
    rng = np.random.default_rng(32)
    info = conditional_parameter_information(rng.normal(size=(60, 2, 14)), np.eye(2)*.001)
    known_leakage = np.linalg.inv(np.eye(3)+info["conditional_fisher"][:3, :3])
    difference = info["target_posterior"][:3, :3]-known_leakage
    assert np.linalg.eigvalsh(difference).min() >= -1e-10
