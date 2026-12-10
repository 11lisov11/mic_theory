"""Independent plant equivalence and measured-signal speed-loop smoke tests."""

import numpy as np

from control.current_only_induction_ekf import derivative_and_jacobian, rk4_transition
from tools.study_current_only_speed_loop import (
    DEFAULT_BUNDLE, load_plant_module, nominal_motor, run_trial,
)
import json


def test_observer_rk4_matches_independent_plant_with_known_test_state():
    nominal = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    module = load_plant_module()
    plant_params = module.CurrentFluxMotorParams(
        nominal.rs, nominal.rr, nominal.ls, nominal.lr, nominal.lm,
        nominal.inertia, nominal.friction, nominal.pole_pairs)
    x = np.array([0.3, -0.4, 0.2, 0.1, 100.0, 0.2])
    state = module.CurrentFluxMotorState(*x[:5], 0.0)
    plant = module.CurrentFluxInductionMotorRk4(plant_params, state)
    expected_derivative = plant._derivative(state, 12.0, 23.0, x[5])
    derivative, _ = derivative_and_jacobian(x, np.array([12.0, 23.0]), nominal)
    np.testing.assert_allclose(derivative[:5], expected_derivative[:5], rtol=1e-12)
    predicted, _ = rk4_transition(x, np.array([12.0, 23.0]), 1e-4, nominal)
    output = plant.step(12.0, 23.0, x[5], 1e-4).state
    np.testing.assert_allclose(predicted[:5], [output.i_s_alpha_a, output.i_s_beta_a,
                                            output.psi_r_alpha_wb, output.psi_r_beta_wb,
                                            output.omega_m_rad_s], rtol=1e-12)


def test_current_only_trial_smoke():
    motor = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    result, _ = run_trial(nominal=motor, seed=73001, method="full_covariance_ekf",
                          scenario="startup_load", duration_s=0.02)
    assert result["failure"] is None
    assert result["completed_steps"] == 200
    assert result["peak_current_a"] < 3.1


def test_methods_receive_same_exogenous_parameters_and_load():
    motor = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    rows = [run_trial(nominal=motor, seed=73500, method=method,
            scenario="startup_load", duration_s=.002, parameter_span=.05)[0]
            for method in ("fixed_load_q_001", "energy_bounded_gate")]
    for key in ("actual_parameters", "load_start_s", "load_level_nm", "measurement_covariance"):
        assert rows[0][key] == rows[1][key]


def test_policy_call_has_only_estimated_state():
    import ast
    from pathlib import Path
    source = Path(__file__).resolve().parents[1] / "tools/study_current_only_speed_loop.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute) and node.func.attr == "command"]
    assert len(calls) == 1
    assert ast.unparse(calls[0].args[0]) == "observer.x"
    for keyword in calls[0].keywords:
        assert "plant" not in ast.unparse(keyword.value)
