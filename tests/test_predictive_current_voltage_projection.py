import numpy as np
import pytest
from scipy.integrate import solve_ivp

from control.current_only_induction_ekf import ObserverMotor, derivative_and_jacobian
from control.predictive_current_voltage_projection import current_voltage_map, project_voltage


def motor():
    return ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)


def state():
    return np.array([.7, .5, .35, .02, 120., .3])


def test_affine_map_matches_independent_frozen_speed_electrical_integration():
    x, request, dt = state(), np.array([12., 48.]), .0001
    c, m = current_voltage_map(x, motor(), dt)
    drop = (1.+.05*np.linalg.norm(x[:2]))*x[:2]/np.linalg.norm(x[:2])
    def derivative(t, electrical):
        full = np.r_[electrical, x[4:]]
        return derivative_and_jacobian(full, request-drop, motor())[0][:4]
    integrated = solve_ivp(derivative, (0., dt), x[:4], rtol=1e-11, atol=1e-13).y[:2, -1]
    np.testing.assert_allclose(c+m@request, integrated, rtol=1e-10, atol=1e-11)


def test_already_feasible_request_and_estimated_state_are_unchanged():
    x = state()
    before = x.copy()
    c, m = current_voltage_map(x, motor(), .0001)
    hold = np.linalg.solve(m, x[:2]-c)
    result = project_voltage(hold, x, motor(), dt=.0001, vdc=325.)
    assert result.feasible and not result.limited
    np.testing.assert_array_equal(result.command, hold)
    np.testing.assert_array_equal(x, before)


def test_large_request_is_projected_to_both_model_current_and_voltage_constraints():
    result = project_voltage([200., 100.], state(), motor(), dt=.0001, vdc=325.)
    assert result.feasible and result.limited
    assert np.linalg.norm(result.predicted_current) <= 1.25+1e-7
    assert np.linalg.norm(result.command) <= .95*325/np.sqrt(3)+1e-7


def test_infeasible_tiny_bus_is_not_reported_as_safe():
    x = state()
    x[:2] = [20., 20.]
    result = project_voltage([0., 0.], x, motor(), dt=.0001, vdc=.01, predicted_current_limit=.001)
    assert not result.feasible
    assert np.linalg.norm(result.command) <= .95*.01/np.sqrt(3)+1e-7


def test_invalid_request_or_budget_is_rejected():
    with pytest.raises(ValueError):
        project_voltage([float("nan"), 0.], state(), motor(), dt=.0001, vdc=325.)
    with pytest.raises(ValueError):
        project_voltage([0., 0.], state(), motor(), dt=.0001, vdc=325., predicted_current_limit=-1.)
