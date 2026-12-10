from __future__ import annotations

import math

import pytest

from control.feedback_loss_envelope import (
    LastFeedback,
    assess_feedback_outage,
    time_to_angle_limit,
)
from tools.run_feedback_loss_envelope_study import run_study


def test_both_indistinguishable_acceleration_extremes_reach_envelope_edges() -> None:
    last = LastFeedback(angle_rad=0.4, speed_rad_s=8.0, angle_error_rad=0.01, speed_error_rad_s=0.2)
    elapsed = 0.01
    accel = 500.0
    assessment = assess_feedback_outage(
        last, elapsed_s=elapsed, acceleration_error_rad_s2=accel, angle_limit_rad=0.1
    )
    center = last.angle_rad + last.speed_rad_s * elapsed
    expected_width = last.angle_error_rad + last.speed_error_rad_s * elapsed + 0.5 * accel * elapsed**2
    assert assessment.angle_half_width_rad == pytest.approx(expected_width)
    for sign in (-1, 1):
        possible_angle = center + sign * expected_width
        assert abs(possible_angle - center) <= assessment.angle_half_width_rad + 1e-12
    assert assessment.recommendation == "bounded_estimate"


def test_recommendation_stops_at_exact_error_budget() -> None:
    last = LastFeedback(0.0, 0.0, 0.0, 0.0)
    limit = math.radians(5.0)
    deadline = time_to_angle_limit(
        angle_error_rad=0.0,
        speed_error_rad_s=0.0,
        acceleration_error_rad_s2=500.0,
        angle_limit_rad=limit,
    )
    assert deadline == pytest.approx(math.sqrt(2.0 * limit / 500.0))
    assert assess_feedback_outage(last, elapsed_s=deadline * 0.999, acceleration_error_rad_s2=500.0,
                                  angle_limit_rad=limit).recommendation == "bounded_estimate"
    assert assess_feedback_outage(last, elapsed_s=deadline, acceleration_error_rad_s2=500.0,
                                  angle_limit_rad=limit).recommendation == "stop"


def test_unknown_bound_and_full_circle_uncertainty_cannot_claim_position() -> None:
    last = LastFeedback(6.1, 2.0, 0.0, 0.0)
    unknown = assess_feedback_outage(last, elapsed_s=0.0, acceleration_error_rad_s2=None,
                                     angle_limit_rad=0.1)
    assert unknown.recommendation == "stop"
    assert unknown.angle_half_width_rad == math.pi
    late = assess_feedback_outage(last, elapsed_s=1.0, acceleration_error_rad_s2=10.0,
                                  angle_limit_rad=0.1)
    assert late.angle_half_width_rad == math.pi
    assert 0.0 <= late.angle_estimate_rad < 2.0 * math.pi


@pytest.mark.parametrize("invalid", [-1.0, math.inf, math.nan])
def test_invalid_uncertainties_are_rejected(invalid: float) -> None:
    with pytest.raises(ValueError):
        assess_feedback_outage(LastFeedback(0.0, 0.0, invalid, 0.0), elapsed_s=0.01,
                               acceleration_error_rad_s2=1.0, angle_limit_rad=0.1)
    with pytest.raises(ValueError):
        assess_feedback_outage(LastFeedback(0.0, 0.0, 0.0, 0.0), elapsed_s=0.01,
                               acceleration_error_rad_s2=invalid, angle_limit_rad=0.1)


def test_no_drift_gives_unlimited_horizon_only_with_zero_errors() -> None:
    assert time_to_angle_limit(angle_error_rad=0.0, speed_error_rad_s=0.0,
                               acceleration_error_rad_s2=0.0, angle_limit_rad=0.1) == math.inf
    assert time_to_angle_limit(angle_error_rad=0.02, speed_error_rad_s=0.1,
                               acceleration_error_rad_s2=0.0, angle_limit_rad=0.1) == pytest.approx(0.8)


def test_minimax_study_rejects_frozen_angle_and_stops_at_deadline() -> None:
    result = run_study()
    assert result["assumptions"]["acceleration_bound_measured_on_motor"] is False
    assert result["latest_bounded_estimate_time_ms"] == pytest.approx(15.7407490967)
    rows = result["rows"]
    assert rows[0]["estimation_recommendation"] == "bounded_estimate"
    assert rows[-1]["estimation_recommendation"] == "stop"
    assert rows[-1]["frozen_angle_worst_error_deg"] > rows[-1]["minimax_error_deg"]


def test_unknown_acceleration_still_validates_angle_limit() -> None:
    with pytest.raises(ValueError):
        assess_feedback_outage(LastFeedback(0.0, 0.0, 0.0, 0.0), elapsed_s=0.01,
                               acceleration_error_rad_s2=None, angle_limit_rad=math.pi)


@pytest.mark.parametrize("initial_angle", [0.0, math.pi / 2, math.pi, 3 * math.pi / 2, 2 * math.pi - 0.001])
@pytest.mark.parametrize("speed", [0.0, 8.0, 145.0])
def test_envelope_is_rotation_invariant_and_wraps_angle(initial_angle: float, speed: float) -> None:
    last = LastFeedback(initial_angle, speed, math.radians(1.0), 0.5)
    result = assess_feedback_outage(last, elapsed_s=0.01, acceleration_error_rad_s2=500.0,
                                    angle_limit_rad=math.radians(5.0))
    assert result.angle_half_width_rad == pytest.approx(math.radians(1.0) + 0.005 + 0.025)
    assert result.angle_estimate_rad == pytest.approx((initial_angle + speed * 0.01) % (2 * math.pi))
    assert result.recommendation == "bounded_estimate"
