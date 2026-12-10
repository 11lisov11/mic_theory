from __future__ import annotations

import pytest

from tools.analyze_control_feedback_oracle import analyze, analyze_paired


def _rows() -> list[dict]:
    return [
        {"seed": seed, "scenario": "load_step", "controller": "FOC",
         "measurement_policy": policy,
         "mean_abs_speed_error": 10.0 + seed + (2.0 if policy == "no_state_correction" else 0.0)}
        for seed in (1, 2, 3, 4)
        for policy in ("simulator_state", "no_state_correction")
    ]


def test_simultaneous_interval_preserves_paired_effect() -> None:
    result = analyze(_rows(), bootstrap_repeats=200)
    assert result["seed_count"] == 4
    assert result["cell_count"] == 1
    assert result["cells"][0]["mean_no_state_minus_oracle_rad_s"] == pytest.approx(2.0)
    assert result["cells"][0]["simultaneous95_low"] == pytest.approx(2.0)


def test_missing_pair_rejected() -> None:
    with pytest.raises(ValueError, match="incomplete"):
        analyze(_rows()[:-1], bootstrap_repeats=200)


def test_generic_pair_labels_preserve_direction() -> None:
    rows = [dict(row, measurement_policy={
        "simulator_state": "load_known", "no_state_correction": "load_hidden",
    }[row["measurement_policy"]]) for row in _rows()]
    result = analyze_paired(rows, policies=("load_known", "load_hidden"),
                            bootstrap_repeats=200)
    assert result["policies"] == ["load_known", "load_hidden"]
    assert result["cells"][0]["mean_policy_b_minus_a_rad_s"] == pytest.approx(2.0)
