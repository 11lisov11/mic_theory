import numpy as np
import pytest

from control.energy_probe_design import (
    candidates, equilibrium_anchor, flux_from_current_rotor, latent_map, design, select_design, estimate_latents,
)
from models.energy_saturated_induction import EnergyMotor, magnetic_quantities, output_and_jacobian
from control.current_only_induction_ekf import ObserverMotor


def model():
    return EnergyMotor(ObserverMotor(8., 21., .485, .484, .482, 8e-5, .0001, 1), .4)


def test_candidate_voltage_energy_dwell_and_switch_budgets_match():
    plans = candidates()
    assert len(plans) == 12 and len({p["name"] for p in plans}) == 12
    budgets = []
    for p in plans:
        np.testing.assert_allclose(np.sum(p["voltages"]*p["dwells"][:, None], axis=0), 0., atol=1e-17)
        assert p["events"] == 8 and min(p["dwells"]) >= 25e-6
        budgets.append(np.sum(p["dwells"]*np.sum(p["voltages"]**2, axis=1)))
    np.testing.assert_allclose(budgets, budgets[0], rtol=1e-14)


def test_current_conditioning_and_equilibrium_are_not_flux_angle_oracles():
    m = model()
    x = equilibrium_anchor(.25, .7, m)
    _, currents, _, _ = magnetic_quantities(x[:4], m)
    np.testing.assert_allclose(currents[2:], 0., atol=1e-9)
    np.testing.assert_allclose(flux_from_current_rotor(currents[:2], x[2:4], m), x[:2], atol=1e-10)
    mapping = latent_map(x, m)
    _, dx, dp = output_and_jacobian(x, m)
    instantaneous = dx@mapping[:6]+dp@mapping[6:]
    expected = np.zeros((2, 9))
    expected[:, 2:4] = np.eye(2)*.01
    np.testing.assert_allclose(instantaneous, expected, atol=1e-12)


def test_zero_flux_phase_retains_prior_and_higher_noise_cannot_increase_information():
    m = model()
    x = np.zeros(6)
    plan = candidates()[0]
    a = design(x, m, np.eye(2)*1e-4, plan)
    b = design(x, m, np.eye(2)*4e-4, plan)
    assert a["posterior"][0, 0] == pytest.approx(1.)
    assert np.all(a["gain"][0] == 0.)
    assert b["target_risk"] >= a["target_risk"]
    assert select_design([a, b])["robust_risk"] <= min(a["robust_risk"], b["robust_risk"])+1e-10


def test_posterior_update_and_estimator_interface_exclude_true_state():
    import inspect
    m = model()
    x = equilibrium_anchor(.2, .3, m)
    d = design(x, m, np.eye(2)*1e-4, candidates()[0])
    np.testing.assert_allclose(estimate_latents(d, d["predicted"]), 0.)
    assert np.linalg.eigvalsh(d["posterior"]).min() > 0
    assert tuple(inspect.signature(estimate_latents).parameters) == ("design", "measured")
    assert tuple(inspect.signature(select_design).parameters) == ("designs",)
    with pytest.raises(ValueError):
        estimate_latents(d, np.zeros((3, 2)))


def test_rotated_gray_plan_preserves_information_with_isotropic_noise():
    m = model()
    angle = np.pi/3
    rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    original = equilibrium_anchor(.25, .31, m)
    rotated = equilibrium_anchor(.25, .31+angle, m)
    a = design(original, m, np.eye(2)*1e-4, candidates()[0])
    b = design(rotated, m, np.eye(2)*1e-4, candidates()[1])
    np.testing.assert_allclose(b["predicted"], a["predicted"]@rotation.T, atol=1e-10)
    np.testing.assert_allclose(b["posterior"][:2, :2], a["posterior"][:2, :2], atol=1e-9)
    assert a["robust_risk"] == pytest.approx(b["robust_risk"], abs=1e-9)
