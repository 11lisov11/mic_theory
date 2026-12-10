import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from control.predictive_current_voltage_projection import current_voltage_map
from control.roundoff_isotropic_current_projection import isotropic_magnitude_squared, project_voltage


@pytest.mark.parametrize('scale', [1e-8, 1e-4, 1., 1e4, 1e8])
def test_roundoff_guard_is_scale_invariant(scale):
    a = .731
    rotation = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    assert isotropic_magnitude_squared(scale*rotation) == pytest.approx(scale*scale)
    with pytest.raises(ValueError):
        isotropic_magnitude_squared(scale*rotation@np.diag([1., 1.+1e-8]))


@pytest.mark.parametrize('gain', [np.zeros((2, 2)), np.eye(3), [[1., float('nan')], [0., 1.]],
                               [[1., .01], [0., 1.]], [[1., 0.], [0., 0.]]])
def test_invalid_or_anisotropic_map_rejected(gain):
    with pytest.raises(ValueError): isotropic_magnitude_squared(gain)


def test_all_forty_registered_legacy_draws_without_relaxing_prediction_budgets():
    rng = np.random.default_rng(120601)
    for _ in range(40):
        lm, ll1, ll2 = rng.uniform(.2, .7), rng.uniform(.001, .01), rng.uniform(.001, .01)
        m = ObserverMotor(rng.uniform(3., 20.), rng.uniform(5., 40.), lm+ll1, lm+ll2, lm, .00015, .0001, 1)
        x = np.r_[rng.normal(0., .7, 2), rng.normal(0., .25, 2), rng.uniform(-400., 400.), .3]
        offset, gain = current_voltage_map(x, m, .0001)
        magnitude = isotropic_magnitude_squared(gain)
        result = project_voltage([150., 120.], x, m, dt=.0001, vdc=325.)
        assert np.linalg.norm(result.command) <= .95*325/np.sqrt(3)+1e-7
        if result.feasible:
            assert np.linalg.norm(result.predicted_current) <= 1.25+1e-7
        else:
            center = -np.linalg.solve(gain, offset)
            assert np.linalg.norm(center) > .95*325/np.sqrt(3)+1.25/np.sqrt(magnitude)-1e-9
