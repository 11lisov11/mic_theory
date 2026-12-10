import inspect

import numpy as np
import pytest

from control.energy_probe_design import candidates, design
from models.energy_saturated_induction import dynamics_and_jacobians, magnetic_quantities
from tools.study_energy_probe import cases, make_case, actual_initial, independent_history, choose_fixed


def test_predictor_matches_independent_integrator_and_dc_prior_is_equilibrium():
    for index in (0, 12, 20, 35):
        motor, anchor, covariance = make_case(cases()[index])
        _, current, _, _ = magnetic_quantities(anchor[:4], motor)
        f, _, _ = dynamics_and_jacobians(anchor, motor.linear.rs*current[:2], motor)
        np.testing.assert_allclose(f, 0., atol=1e-7)
        plan = candidates()[index % 12]
        predicted = design(anchor, motor, covariance, plan)["predicted"]
        actual, costs = independent_history(anchor, plan, motor)
        np.testing.assert_allclose(predicted, actual, rtol=3e-6, atol=3e-7)
        assert costs["events"] == 8 and costs["copper_energy_j"] >= 0


def test_generator_respects_current_conditioning_and_positive_parameters():
    motor, anchor, _ = make_case(cases()[35])
    latent = np.random.default_rng(12).normal(size=10)
    actual, state = actual_initial(motor, anchor, latent, "drift")
    expected = magnetic_quantities(anchor[:4], motor)[1][:2]+.01*latent[2:4]
    np.testing.assert_allclose(magnetic_quantities(state[:4], actual)[1][:2], expected, atol=1e-10)
    assert actual.linear.rs > 0 and actual.linear.rr > 0 and actual.saturation >= 0
    assert "angle" not in inspect.signature(design).parameters


def test_training_selects_stratum_fixed_from_energized_rows_only():
    rows = [dict(stratum=s, method=p["name"], energized=True, normalized_loss=float(i))
            for s in ("nominal_scale", "drift") for i, p in enumerate(candidates())]
    selected, _ = choose_fixed(rows)
    assert selected == dict(nominal_scale="forward_0", drift="forward_0")
    with pytest.raises(ValueError):
        choose_fixed([])
