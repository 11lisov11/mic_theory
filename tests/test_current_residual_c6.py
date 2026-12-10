"""Checks for the host-only measured-current residual experiment."""

import math

from tools.study_current_residual_c6 import (
    METHODS, Sample, fit_tube, generate_trajectory,
)


def test_generated_trajectory_has_finite_measured_residuals():
    trajectory = generate_trajectory(seed=17, steps=12, burn_in=4)
    assert len(trajectory) == 12
    assert all(0 <= sample.sector < 6 for sample in trajectory)
    assert all(math.isfinite(sample.residual_a) and
               math.isfinite(sample.residual_b) for sample in trajectory)


def test_all_methods_fit_and_cover_calibration_maximum():
    training = [tuple(Sample(sector, sector * math.pi / 3, sector,
                             0.1 + sector * 0.01, 0.2)
                      for sector in range(6))]
    calibration = [training[0] for _ in range(20)]
    for method in METHODS:
        tube = fit_tube(training, calibration, method=method)
        assert tube.rank == 20
        assert tube.quantile > 0
        assert tube.covers(calibration[0])
        assert math.isfinite(tube.area(calibration[0]))


def test_empty_fit_rejected():
    try:
        fit_tube([], [], method="raw_global")
    except ValueError:
        pass
    else:
        raise AssertionError("empty calibration must be rejected")
