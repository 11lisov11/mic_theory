import copy

import pytest

from tools.analyze_finite_prior_residual_bank import LABELS, METHODS, FIXED, scenarios, analyze


def fixture():
    rows = [dict(seed=s, scenario=c, cause=label, method=m, action="reject", risk=.4,
                 posterior=[1/6]*6 if m != "always_reject" else None)
            for s in range(3) for c in scenarios() for label in LABELS for m in METHODS]
    return dict(rows=rows, failures=[], seeds=3, seed_offset=0, selected_fixed=FIXED[0])


def test_balanced_cluster_grid_and_no_fake_acceptance():
    r = analyze(fixture())
    assert r["windows"] == 432 and r["decisions"] == 3456
    assert r["primary"][0]["difference_interval"] == [0., 0.]
    assert not r["primary"][0]["improvement_screen_passed"]
    assert r["aggregate"][0]["accepted_error_fraction"] is None


def test_failure_suppresses_claim():
    data = fixture()
    data["failures"] = [dict(error="diverged")]
    assert not analyze(data)["primary"]


def test_missing_duplicate_nonfinite_or_wrong_scores_rejected():
    for mode in ("missing", "duplicate", "posterior", "risk"):
        data = copy.deepcopy(fixture())
        if mode == "missing":
            data["rows"].pop()
        elif mode == "duplicate":
            data["rows"].append(data["rows"][0])
        elif mode == "posterior":
            data["rows"][0]["posterior"] = [float("nan")]*6
        else:
            data["rows"][0]["risk"] = 0.
        with pytest.raises(ValueError):
            analyze(data)
