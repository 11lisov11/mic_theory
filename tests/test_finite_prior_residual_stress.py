import copy

import numpy as np
import pytest

from tools.study_finite_prior_residual_bank import common_data
from tools.study_finite_prior_residual_stress import REGIMES, METHODS, LABELS, stress_data, analyze, case_names


def test_generator_stresses_do_not_modify_shared_input():
    common = common_data(85200)
    original = copy.deepcopy(common)
    for regime in REGIMES:
        changed, rho, scale = stress_data(common, regime, .3, 1.)
        for key, value in original.items():
            np.testing.assert_array_equal(common[key], value)
        if regime == "anchor_sd_x2":
            np.testing.assert_array_equal(changed["nuisance"], 2.*original["nuisance"])
        elif regime == "class_sd_x2":
            for key in ("delta_load", "delta_rs", "impulse"):
                np.testing.assert_array_equal(changed[key], 2.*original[key])
        elif regime == "bias_sd_x2":
            assert changed["relative_rr_bias"] == 2.*original["relative_rr_bias"]
        else:
            assert (rho, scale) == (.8, 1.5)
    with pytest.raises(ValueError):
        stress_data(common, "bad", .3, 1.)


def synthetic():
    rows = [dict(seed=s, scenario=c, regime=next(g for g in REGIMES if c.startswith(g+"_")),
                 cause=label, method=m, action="reject", risk=.4, posterior=None)
            for s in (1, 2) for c in case_names() for label in LABELS for m in METHODS]
    return dict(rows=rows, failures=[], seeds=2, seed_offset=1)


def test_balanced_stress_counts_clustered_primary():
    result = analyze(synthetic())
    assert result["windows"] == 2*96*6
    assert len(result["primary"]) == 5
    assert all(p["confidence"] == .99 and p["seed_clusters"] == 2
               and p["difference_interval"] == [0., 0.] for p in result["primary"])


def test_invalid_or_failed_stress_cannot_claim_gain():
    for kind in ("missing", "duplicate", "risk", "regime", "posterior"):
        data = synthetic()
        if kind == "missing":
            data["rows"].pop()
        elif kind == "duplicate":
            data["rows"].append(data["rows"][0])
        elif kind == "risk":
            data["rows"][0]["risk"] = 0.
        elif kind == "regime":
            data["rows"][0]["regime"] = "bad"
        else:
            data["rows"][0]["posterior"] = [float("nan")]*6
        with pytest.raises(ValueError):
            analyze(data)
    data = synthetic()
    data["failures"] = [{"error": "test"}]
    assert "primary" not in analyze(data)
