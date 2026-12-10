from __future__ import annotations

import pytest

from tools.analyze_consensus_regret_pwm import analyze


def _rows() -> list[dict]:
    return [{
        "seed": seed, "scenario": "load_step", "method": method,
        "mean_current_tracking_error_a": seed + {
            "nominal_fcs": 0.0, "minimax_fcs": 1.0,
            "consensus_regret": -1.0}[method],
        "switch_events": 10 + seed + {
            "nominal_fcs": 0, "minimax_fcs": 2,
            "consensus_regret": -2}[method],
    } for seed in (1, 2, 3, 4)
        for method in ("nominal_fcs", "minimax_fcs", "consensus_regret")]


def test_paired_candidate_minus_baseline_direction() -> None:
    result = analyze(_rows(), repeats=200)
    assert result["comparison_count"] == 2
    effects = {cell["baseline"]: cell["mean_candidate_minus_baseline"]
               for cell in result["metrics"]["mean_current_tracking_error_a"]["cells"]}
    assert effects == pytest.approx({"nominal_fcs": -1.0, "minimax_fcs": -2.0})


def test_incomplete_pair_rejected() -> None:
    with pytest.raises(ValueError, match="incomplete"):
        analyze(_rows()[:-1], repeats=200)
