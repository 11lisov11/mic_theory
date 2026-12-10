import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from control.four_parameter_current_information import predicted_parameter_history
from control.joint_current_task_information import joint_task_history, joint_posterior, speed_flux_task, task_variance
from control.leakage_adaptive_induction_ekf import motor_from_logs


def nominal():
    return ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)


def test_fourteen_state_current_and_future_task_derivatives_match_finite_differences():
    x = np.array([.7, .5, .35, .03, 120., .3, .1, -.1, -.16, .18])
    u = np.random.default_rng(310).normal(0., 5., (30, 2))
    before = x.copy()
    result = joint_task_history(x, u, .0001, nominal())
    currents, old = predicted_parameter_history(x, u, .0001, nominal())
    np.testing.assert_array_equal(x, before)
    np.testing.assert_allclose(result["currents"], currents, atol=1e-12)
    np.testing.assert_allclose(result["measurement_sensitivity"], old, atol=1e-11)
    h = speed_flux_task(result)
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
            values.append(joint_task_history(state, u, .0001, nominal(), voltage_bias=bias, current_offset=offset))
        np.testing.assert_allclose(result["state_sensitivity"][:, :, j],
            (values[1]["states"]-values[0]["states"])/(2*eps), rtol=3e-5, atol=3e-6)
        np.testing.assert_allclose(result["measurement_sensitivity"][:, :, j],
            (values[1]["currents"]-values[0]["currents"])/(2*eps), rtol=3e-5, atol=3e-6)
        task_values = [np.column_stack((v["states"][:, 4], np.linalg.norm(v["states"][:, 2:4], axis=1)/.02)) for v in values]
        np.testing.assert_allclose(h[:, :, j], (task_values[1]-task_values[0])/(2*eps), rtol=3e-5, atol=3e-6)


def test_joint_posterior_matches_direct_bayes_noise_monotonicity_and_no_data_prior():
    rng = np.random.default_rng(110)
    s = rng.normal(size=(30, 2, 14))
    r = np.array([[.03, .005], [.005, .02]])
    factor = rng.normal(size=(14, 14))
    prior = factor@factor.T+np.eye(14)
    p = joint_posterior(s, r, prior)["posterior"]
    fisher = np.einsum("nij,ik,nkl->jl", s, np.linalg.inv(r), s)
    expected = np.linalg.inv(np.linalg.inv(prior)+fisher)
    np.testing.assert_allclose(p, expected, rtol=1e-10, atol=1e-11)
    noisy = joint_posterior(s, 2*r, prior)["posterior"]
    assert np.linalg.eigvalsh(noisy-p).min() > -1e-10
    assert np.linalg.eigvalsh(prior-p).min() > -1e-10
    np.testing.assert_array_equal(joint_posterior(s, r, prior, accepted=np.zeros(30, dtype=bool))["posterior"], prior)
    with pytest.raises(ValueError):
        joint_posterior(s, r, prior, accepted=np.zeros(30))


def test_same_task_variance_cannot_change_when_sample_masked_data_change():
    rng = np.random.default_rng(111)
    s = rng.normal(size=(20, 2, 14))
    mask = np.arange(20) % 2 == 0
    p = joint_posterior(s, np.eye(2), np.eye(14), accepted=mask)["posterior"]
    s[~mask] *= 1000
    other = joint_posterior(s, np.eye(2), np.eye(14), accepted=mask)["posterior"]
    np.testing.assert_array_equal(p, other)
    h = rng.normal(size=(5, 2, 14))
    assert task_variance(h, p) == task_variance(h, other)


def test_zero_excitation_does_not_invent_parameter_or_absolute_angle_information():
    h = joint_task_history(np.zeros(10), np.zeros((20, 2)), .0001, nominal())
    p = joint_posterior(h["measurement_sensitivity"], np.eye(2), np.eye(14))["posterior"]
    np.testing.assert_allclose(p[6:10, 6:10], np.eye(4), atol=1e-14, rtol=0.)
    np.testing.assert_array_equal(h["state_sensitivity"][:, :, 12:14], np.zeros((20, 10, 2)))
    with pytest.raises(ValueError, match="not differentiable"):
        speed_flux_task(h)


def test_short_measurement_window_preserves_all_unobserved_directions():
    s = np.zeros((1, 2, 14))
    s[0, :, :2] = np.eye(2)*1e9
    p = joint_posterior(s, np.eye(2), np.eye(14))["posterior"]
    np.testing.assert_allclose(p[:2, :2], np.eye(2)*1e-18, atol=1e-30, rtol=1e-12)
    np.testing.assert_allclose(p[2:, 2:], np.eye(12), atol=1e-14)
    assert np.linalg.eigvalsh(p).min() > 0.


@pytest.mark.parametrize("speed", [-3., 0., 120.])
def test_state_and_parameter_tangents_match_structurally_independent_plant(speed):
    from tools.study_current_only_speed_loop import load_plant_module
    module = load_plant_module()
    x = np.array([.4, .3, .3, .06, speed, .1, .08, -.05, -.12, .1])
    commands = np.random.default_rng(112).normal(0., 5., (20, 2))
    result = joint_task_history(x, commands, .0001, nominal())
    def physical(state, bias):
        motor = motor_from_logs(nominal(), state[6:])
        params = module.CurrentFluxMotorParams(motor.rs, motor.rr, motor.ls, motor.lr,
            motor.lm, motor.inertia, motor.friction, motor.pole_pairs, current_limit_a=1000.)
        plant = module.CurrentFluxInductionMotorRk4(params,
            module.CurrentFluxMotorState(*state[:5], theta_m_rad=.72))
        values = []
        for voltage in commands:
            step = plant.step(*(voltage+bias), state[5], .0001).state
            values.append([step.i_s_alpha_a, step.i_s_beta_a, step.psi_r_alpha_wb, step.psi_r_beta_wb, step.omega_m_rad_s])
        return np.array(values)
    np.testing.assert_allclose(result["states"][:, :5], physical(x, np.zeros(2)), atol=1e-11, rtol=1e-11)
    eps = 1e-6
    for j in range(12):
        values = []
        for sign in (-1, 1):
            state, bias = x.copy(), np.zeros(2)
            if j < 10:
                state[j] += sign*eps
            else:
                bias[j-10] += sign*eps
            values.append(physical(state, bias))
        np.testing.assert_allclose(result["state_sensitivity"][:, :5, j],
            (values[1]-values[0])/(2*eps), rtol=5e-5, atol=3e-6)


@pytest.mark.parametrize("bad", ["covariance", "prior", "task_scale", "task_psd", "commands"])
def test_invalid_inputs_rejected(bad):
    s = np.zeros((3, 2, 14))
    if bad == "covariance":
        with pytest.raises(ValueError):
            joint_posterior(s, np.zeros((2, 2)), np.eye(14))
    elif bad == "prior":
        with pytest.raises(ValueError):
            joint_posterior(s, np.eye(2), -np.eye(14))
    elif bad == "task_scale":
        with pytest.raises(ValueError):
            speed_flux_task({}, speed_scale=0)
    elif bad == "task_psd":
        with pytest.raises(ValueError):
            task_variance(s, -np.eye(14))
    else:
        with pytest.raises(ValueError):
            joint_task_history(np.zeros(10), [[np.nan, 0.]], .0001, nominal())
