"""Checks paired noise-asymmetry analysis."""

import pytest

from tools.analyze_asymmetric_current_noise import analyze, ARMS, METHODS


def _result():
    rows = []
    for split in range(3):
        for arm in ARMS:
            for method in METHODS:
                area = (3.0 if arm == "anisotropic" else 2.0)
                if method == "global_ellipse":
                    area = 1.0
                rows.append({"split": split, "arm": arm,
                             "method": method, "area": area,
                             "covered": 9})
    return {"status": "host_only_asymmetric_current_noise", "seed": 1,
            "splits": 3, "test": 10, "rows": rows, "source_sha256": {}}


def test_interaction_is_paired():
    output = analyze(_result(), resamples=100)
    assert output["by_arm"]["isotropic"]["c6_to_ellipse_area_ratio"] == 2
    assert output["by_arm"]["anisotropic"]["c6_to_ellipse_area_ratio"] == 3
    interaction = output["anisotropic_minus_isotropic_c6_to_ellipse_ratio"]
    assert interaction["mean"] == 1
    assert interaction["paired_bootstrap_95_ci"] == [1, 1]


def test_incomplete_pair_rejected():
    result = _result()
    result["rows"].pop()
    with pytest.raises(ValueError, match="incomplete"):
        analyze(result, resamples=10)
