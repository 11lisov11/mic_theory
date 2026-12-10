import copy

import pytest

from tools.analyze_current_observer_stress import analyze, CASES, METHODS, METRICS


def fixture():
    rows = [dict(seed=s, scenario=c, method=m, failure=None, duration_s=1.,
                 completed_steps=100, received_samples=100, downweighted_samples=0,
                 replay_steps=300 if "aligned" in m else 0,
                 **{metric: 1. if m == "naive_fixed" else .5 for metric in METRICS})
            for s in range(3) for c in CASES for m in METHODS]
    return dict(rows=rows, settings={"dt_s": .01})


def test_balanced_grid_and_primary_intervals():
    result = analyze(fixture())
    assert result["trials"] == 144 and result["seed_clusters"] == 3
    assert result["primary"][0]["tracking_ratio_ci975"] == [.5, .5]
    assert result["primary"][0]["tracking_screen_passed"]
    assert not result["primary"][1]["tracking_screen_passed"]


def test_no_silent_failed_or_incomplete_trial_filtering():
    for field, value in (("failure", "diverged"), ("completed_steps", 3)):
        data = fixture()
        data["rows"][0][field] = value
        result = analyze(data)
        assert result["primary"] == []
        assert result["verdict"] == "INCOMPLETE_OR_FAILED_NO_SUPERIORITY_CLAIM"


def test_unbalanced_duplicate_or_nonfinite_scores_rejected():
    original = fixture()
    for mutation in ("missing", "duplicate", "nonfinite"):
        data = copy.deepcopy(original)
        if mutation == "missing":
            data["rows"].pop()
        elif mutation == "duplicate":
            data["rows"].append(data["rows"][0])
        else:
            data["rows"][0][METRICS[0]] = float("nan")
        with pytest.raises(ValueError):
            analyze(data)


def test_empty_or_single_cluster_cannot_support_cluster_intervals():
    data = fixture()
    for rows in ([], [row for row in data["rows"] if row["seed"] == 0]):
        with pytest.raises(ValueError, match="two independent"):
            analyze(dict(rows=rows, settings=data["settings"]))
