"""Checks paired grouping and effect direction."""

import pytest

from tools.analyze_innovation_gated_fcs import analyze


def _fixture():
    rows = []
    for seed in (1, 2):
        for method, tracking, switches in (
            ("nominal_matched_switch", 0.2, 100),
            ("gated_ar1", 0.1, 90),
        ):
            rows.append({"scenario": "load_step", "seed": seed,
                         "method": method, "tracking_mae_a": tracking,
                         "prediction_mse_a2": 0.01,
                         "switch_events": switches})
    return {"status": "synthetic_current_only_inner_loop",
            "rows": rows, "methods": ["nominal_matched_switch", "gated_ar1"],
            "scenarios": ["load_step"], "seeds": 2, "ar1_rho": -0.4,
            "matched_switch_penalty": 0.003, "source_sha256": {}}


def test_paired_effects():
    effects = analyze(_fixture(), resamples=50)["by_scenario"]["load_step"]["primary_effects"]
    assert effects["tracking_mae_a"]["paired_mean_candidate_minus_baseline"] == pytest.approx(-0.1)
    assert effects["switch_events"]["paired_mean_candidate_minus_baseline"] == -10


def test_duplicate_rows_rejected():
    result = _fixture()
    result["rows"].append(result["rows"][0])
    with pytest.raises(ValueError, match="duplicate"):
        analyze(result, resamples=10)
