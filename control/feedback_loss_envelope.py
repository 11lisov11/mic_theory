"""Host-only angle uncertainty envelope during a feedback outage.

The envelope assumes a certified bound on mechanical acceleration error. It is
not a motor observer, a hardware interlock, or a claim of sensorless operation.
"""

from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class LastFeedback:
    angle_rad: float
    speed_rad_s: float
    angle_error_rad: float
    speed_error_rad_s: float


@dataclass(frozen=True)
class OutageAssessment:
    angle_estimate_rad: float
    angle_half_width_rad: float
    time_to_limit_s: float
    recommendation: str


def _nonnegative_finite(name: str, value: float) -> float:
    value = float(value)
    if not math.isfinite(value) or value < 0.0:
        raise ValueError(f"{name} must be finite and nonnegative")
    return value


def time_to_angle_limit(
    *,
    angle_error_rad: float,
    speed_error_rad_s: float,
    acceleration_error_rad_s2: float,
    angle_limit_rad: float,
) -> float:
    """First time the worst-case angle error reaches the requested limit."""
    e0 = _nonnegative_finite("angle_error_rad", angle_error_rad)
    ev = _nonnegative_finite("speed_error_rad_s", speed_error_rad_s)
    ea = _nonnegative_finite("acceleration_error_rad_s2", acceleration_error_rad_s2)
    limit = _nonnegative_finite("angle_limit_rad", angle_limit_rad)
    if not 0.0 < limit < math.pi:
        raise ValueError("angle_limit_rad must be in (0, pi)")
    remaining = limit - e0
    if remaining <= 0.0:
        return 0.0
    if ea == 0.0:
        return remaining / ev if ev > 0.0 else math.inf
    # Stable quadratic root for e0 + ev*t + ea*t^2/2 = limit.
    return 2.0 * remaining / (ev + math.sqrt(ev * ev + 2.0 * ea * remaining))


def assess_feedback_outage(
    last: LastFeedback,
    *,
    elapsed_s: float,
    acceleration_error_rad_s2: float | None,
    angle_limit_rad: float,
) -> OutageAssessment:
    """Return a bounded-estimate/stop recommendation, never an actuator command.

    The last measured state and bound must originate outside this function. An
    unknown acceleration bound immediately forbids a bounded-error claim.
    """
    elapsed = _nonnegative_finite("elapsed_s", elapsed_s)
    angle = float(last.angle_rad)
    speed = float(last.speed_rad_s)
    if not math.isfinite(angle) or not math.isfinite(speed):
        raise ValueError("last angle and speed must be finite")
    e0 = _nonnegative_finite("angle_error_rad", last.angle_error_rad)
    ev = _nonnegative_finite("speed_error_rad_s", last.speed_error_rad_s)
    limit = _nonnegative_finite("angle_limit_rad", angle_limit_rad)
    if not 0.0 < limit < math.pi:
        raise ValueError("angle_limit_rad must be in (0, pi)")
    if acceleration_error_rad_s2 is None:
        return OutageAssessment(
            angle_estimate_rad=(angle + speed * elapsed) % (2.0 * math.pi),
            angle_half_width_rad=math.pi,
            time_to_limit_s=0.0,
            recommendation="stop",
        )
    ea = _nonnegative_finite("acceleration_error_rad_s2", acceleration_error_rad_s2)
    deadline = time_to_angle_limit(
        angle_error_rad=e0,
        speed_error_rad_s=ev,
        acceleration_error_rad_s2=ea,
        angle_limit_rad=limit,
    )
    half_width = min(math.pi, e0 + ev * elapsed + 0.5 * ea * elapsed * elapsed)
    return OutageAssessment(
        angle_estimate_rad=(angle + speed * elapsed) % (2.0 * math.pi),
        angle_half_width_rad=half_width,
        time_to_limit_s=deadline,
        recommendation="bounded_estimate" if elapsed < deadline else "stop",
    )


__all__ = [
    "LastFeedback",
    "OutageAssessment",
    "assess_feedback_outage",
    "time_to_angle_limit",
]
