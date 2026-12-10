from copy import deepcopy

import numpy as np
import pytest

from control.coupled_finite_belief import latent_cubature, estimation_risk, aggregate_points


def test_cubature_reconstructs_captured_correlated_joint_prior_without_mutation():
    rng = np.random.default_rng(61)
    factor = rng.normal(size=(10, 10))
    snapshot = dict(covariance=(factor@factor.T+np.eye(10)).tolist())
    before = deepcopy(snapshot)
    cube = latent_cubature(snapshot)
    assert cube['points'].shape == (28, 14)
    np.testing.assert_allclose(cube['weights']@cube['points'], np.zeros(14), atol=1e-14)
    np.testing.assert_allclose((cube['points']*cube['weights'][:, None]).T@cube['points'], cube['prior'], atol=1e-12)
    assert snapshot == before


def test_task_risk_is_estimation_error_not_reference_tracking():
    physical = np.zeros((1000, 6))
    estimate = np.zeros((1000, 10))
    physical[:, 2], estimate[:, 2] = .35, .33
    physical[:, 4], estimate[:, 4] = 10., 8.
    result = dict(hypothetical_states=physical, observer_estimates=estimate, failure=None, completed_steps=1000)
    assert estimation_risk(result) == pytest.approx(dict(speed=4., flux=1., total=5.))
    result['failure'] = 'infeasible'
    with pytest.raises(ValueError):
        estimation_risk(result)


def records():
    return [dict(failure=None, completed_steps=1000, hypothetical_peak_current_a=.8,
        hypothetical_envelope_violated=False, solver_unsuccessful_steps=0, branch_changed=False,
        risk=dict(speed=float(i), flux=1., total=float(i)+1)) for i in range(28)]


def test_all_points_retained_failed_points_do_not_get_renormalized():
    points = records()
    result = aggregate_points(points, np.full(28, 1/28))
    assert result['diagnostic_feasible']
    assert result['risk']['total'] == pytest.approx(14.5)
    points[1].update(failure='infeasible', risk=None, completed_steps=0)
    result = aggregate_points(points, np.full(28, 1/28))
    assert result['risk'] is None and result['failed_points'] == 1
    assert not result['diagnostic_feasible']
    with pytest.raises(ValueError):
        aggregate_points(points[:-1], np.full(28, 1/28))


def test_current_and_solver_failures_preclude_diagnostic_feasibility():
    points = records()
    points[0].update(hypothetical_peak_current_a=1.36, hypothetical_envelope_violated=True)
    result = aggregate_points(points, np.full(28, 1/28))
    assert result['risk'] is not None and result['envelope_violations'] == 1
    assert not result['diagnostic_feasible']
    points = records()
    points[0]['solver_unsuccessful_steps'] = 1
    assert not aggregate_points(points, np.full(28, 1/28))['diagnostic_feasible']
