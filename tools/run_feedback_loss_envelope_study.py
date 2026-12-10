"""Reproduce the two-trajectory minimax limit for a temporary feedback outage."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from control.feedback_loss_envelope import LastFeedback, assess_feedback_outage


def run_study(
    *,
    speed_rad_s: float = 8.0,
    angle_error_deg: float = 1.0,
    speed_error_rad_s: float = 0.5,
    acceleration_error_rad_s2: float = 500.0,
    angle_limit_deg: float = 5.0,
) -> dict:
    last = LastFeedback(
        angle_rad=0.0,
        speed_rad_s=speed_rad_s,
        angle_error_rad=math.radians(angle_error_deg),
        speed_error_rad_s=speed_error_rad_s,
    )
    times = (0.0, 0.005, 0.010, 0.015, 0.020)
    rows = []
    for elapsed in times:
        result = assess_feedback_outage(
            last,
            elapsed_s=elapsed,
            acceleration_error_rad_s2=acceleration_error_rad_s2,
            angle_limit_rad=math.radians(angle_limit_deg),
        )
        center = speed_rad_s * elapsed
        extreme_truths = (center - result.angle_half_width_rad, center + result.angle_half_width_rad)
        rows.append({
            "outage_ms": 1000.0 * elapsed,
            "minimax_error_deg": math.degrees(result.angle_half_width_rad),
            "frozen_angle_worst_error_deg": math.degrees(max(abs(value) for value in extreme_truths)),
            "estimation_recommendation": result.recommendation,
        })
    deadline = assess_feedback_outage(
        last, elapsed_s=0.0, acceleration_error_rad_s2=acceleration_error_rad_s2,
        angle_limit_rad=math.radians(angle_limit_deg),
    ).time_to_limit_s
    return {
        "status": "analytic_host_only",
        "assumptions": {
            "last_speed_rad_s": speed_rad_s,
            "last_angle_error_deg": angle_error_deg,
            "last_speed_error_rad_s": speed_error_rad_s,
            "acceleration_error_bound_rad_s2": acceleration_error_rad_s2,
            "allowed_angle_error_deg": angle_limit_deg,
            "acceleration_bound_measured_on_motor": False,
        },
        "latest_bounded_estimate_time_ms": 1000.0 * deadline,
        "rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--speed-rad-s", type=float, default=8.0)
    parser.add_argument("--angle-error-deg", type=float, default=1.0)
    parser.add_argument("--speed-error-rad-s", type=float, default=0.5)
    parser.add_argument("--acceleration-error-rad-s2", type=float, default=500.0)
    parser.add_argument("--angle-limit-deg", type=float, default=5.0)
    args = parser.parse_args()
    result = run_study(
        speed_rad_s=args.speed_rad_s,
        angle_error_deg=args.angle_error_deg,
        speed_error_rad_s=args.speed_error_rad_s,
        acceleration_error_rad_s2=args.acceleration_error_rad_s2,
        angle_limit_deg=args.angle_limit_deg,
    )
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
