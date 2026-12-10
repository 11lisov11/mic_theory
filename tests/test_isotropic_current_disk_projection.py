import numpy as np
import pytest
from scipy.optimize import minimize

from control.current_only_induction_ekf import ObserverMotor
from control.predictive_current_voltage_projection import current_voltage_map
from control.isotropic_current_disk_projection import project_two_disks, project_voltage


def test_disk_projection_matches_independent_convex_optimizer_in_random_intersections():
    rng = np.random.default_rng(120600)
    for _ in range(80):
        r0, r1 = rng.uniform(.2, 3., 2)
        theta = rng.uniform(-np.pi, np.pi)
        center = rng.uniform(0., .99*(r0+r1))*np.array([np.cos(theta), np.sin(theta)])
        request = rng.normal(0., 5., 2)
        result, feasible = project_two_disks(request, center, r0, r1)
        assert feasible
        constraints = [dict(type="ineq", fun=lambda p: r0*r0-p@p, jac=lambda p: -2*p),
            dict(type="ineq", fun=lambda p: r1*r1-(p-center)@(p-center), jac=lambda p: -2*(p-center))]
        reference = minimize(lambda p: .5*((p-request)@(p-request)), result,
            jac=lambda p: p-request, constraints=constraints, method="SLSQP",
            options=dict(ftol=1e-11, maxiter=100))
        # The feasible geometric optimum is also a stationary optimum for the
        # independent convex solver. No random motor or holdout is consumed.
        assert np.linalg.norm(result) <= r0+1e-9 and np.linalg.norm(result-center) <= r1+1e-9
        assert (result-request)@(result-request) == pytest.approx((reference.x-request)@(reference.x-request), abs=1e-7)


@pytest.mark.parametrize("center,r0,r1,voltage,expected,feasible", [
    ([0., 0.], 1., 2., [3., 0.], [1., 0.], True),
    ([.5, 0.], 4., 1., [5., 0.], [1.5, 0.], True),
    ([2., 0.], 1., 1., [0., 3.], [1., 0.], True),
    ([3., 0.], 1., 1., [0., 3.], [0., 1.], False)])
def test_concentric_contained_tangent_and_disjoint_disks(center, r0, r1, voltage, expected, feasible):
    result, valid = project_two_disks(voltage, center, r0, r1)
    assert valid is feasible
    np.testing.assert_allclose(result, expected, atol=1e-12)


def test_induction_voltage_map_is_isotropic_across_estimated_speeds_and_params():
    rng = np.random.default_rng(120601)
    for _ in range(40):
        lm, ll1, ll2 = rng.uniform(.2, .7), rng.uniform(.001, .01), rng.uniform(.001, .01)
        motor = ObserverMotor(rng.uniform(3., 20.), rng.uniform(5., 40.), lm+ll1, lm+ll2, lm, .00015, .0001, 1)
        x = np.r_[rng.normal(0., .7, 2), rng.normal(0., .25, 2), rng.uniform(-400., 400.), .3]
        c, gain = current_voltage_map(x, motor, .0001)
        scalar = np.trace(gain.T@gain)/2
        np.testing.assert_allclose(gain.T@gain, np.eye(2)*scalar, rtol=1e-11, atol=1e-18)
        result = project_voltage([150., 120.], x, motor, dt=.0001, vdc=325.)
        if result.feasible:
            assert np.linalg.norm(result.predicted_current) <= 1.25+1e-7
            assert np.linalg.norm(result.command) <= .95*325/np.sqrt(3)+1e-7
        else:
            center = -np.linalg.solve(gain, c)
            assert np.linalg.norm(center) > .95*325/np.sqrt(3)+1.25/np.sqrt(scalar)-1e-9
