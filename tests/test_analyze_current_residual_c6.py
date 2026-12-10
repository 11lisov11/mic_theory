"""Sanity checks for paired C6 analysis."""

import pytest

from tools.analyze_current_residual_c6 import analyze
from tools.study_current_residual_c6 import METHODS


def _result():
    rows = []
    for split in range(3):
        for method in METHODS:
            rows.append({"split": split, "method": method,
                         "area": 1.0 if method == "c6_current" else 2.0,
                         "covered": 9, "ood_coverage": 0.9})
    return {"status": "synthetic_current_residual_only", "splits": 3,
            "test": 10, "ood": 10, "root_seed": 1,
            "methods": list(METHODS), "rows": rows, "source_sha256": {}}


def test_paired_ratios_and_coverage():
    result = analyze(_result(), resamples=100)
    assert result["methods"]["c6_current"]["covered"] == 27
    for baseline in ("raw_global", "continuous_current"):
        ratio = result["predeclared_candidate_comparisons"][baseline]
        assert ratio["mean_paired_area_ratio"] == 0.5
        assert ratio["bootstrap_95_ci"] == [0.5, 0.5]
        assert ratio["c6_smaller_split_count"] == 3


def test_duplicate_method_rejected():
    result = _result()
    result["rows"].append(result["rows"][0])
    with pytest.raises(ValueError, match="duplicate"):
        analyze(result, resamples=10)
