"""Checks for measured-current noise-asymmetry study."""

import math

import pytest

from tools.study_asymmetric_current_noise import (
    fit_ellipse, generate_trajectory, run_study,
)


def _trajectory(sigma_a, sigma_b):
    return generate_trajectory(seed=91, steps=12, burn_in=5,
                               sensor_sigma_a=sigma_a,
                               sensor_sigma_b=sigma_b,
                               sensor_correlation=0.4)


def test_trajectory_is_deterministic_and_finite():
    first = _trajectory(0.01, 0.03)
    assert first == _trajectory(0.01, 0.03)
    assert len(first) == 12
    assert all(math.isfinite(s.residual_a) and math.isfinite(s.residual_b)
               for s in first)


def test_ellipse_fits_calibration():
    first = _trajectory(0.01, 0.03)
    second = generate_trajectory(seed=92, steps=12, burn_in=5,
                                 sensor_sigma_a=0.01,
                                 sensor_sigma_b=0.03,
                                 sensor_correlation=0.4)
    ellipse = fit_ellipse([first, second], [first] * 20)
    assert ellipse.rank == 20
    assert ellipse.covers(first)
    assert ellipse.area(first) > 0


def test_invalid_noise_rejected():
    with pytest.raises(ValueError):
        generate_trajectory(seed=1, steps=10, burn_in=0,
                            sensor_sigma_a=0.01, sensor_sigma_b=-0.01,
                            sensor_correlation=0.0)


def test_study_smoke():
    result = run_study(seed=1, splits=1, train=10,
                       calibration=20, test=10, steps=10)
    assert len(result["rows"]) == 8
    assert not result["true_angle_flux_speed_used_by_policy"]
