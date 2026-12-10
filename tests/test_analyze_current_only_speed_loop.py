import pytest

from tools.analyze_current_only_speed_loop import METRICS, compare


def trials():
    return [dict(seed=seed, scenario=scenario, method=method, failure=None,
                 **{metric: value for metric in METRICS})
            for seed in range(3) for scenario in ("a", "b")
            for method, value in (("candidate", 1.), ("baseline", 2.))]


def test_paired_ratio_and_cluster_count():
    result = compare(trials(), "candidate", "baseline", bootstrap=50)
    assert result["seed_clusters"] == 3
    for metric in result["metrics"].values():
        assert metric["ratio"] == .5
        assert metric["ratio_ci95"] == [.5, .5]


def test_failures_and_duplicates_rejected():
    rows = trials()
    with pytest.raises(ValueError):
        compare(rows + rows[:1], "candidate", "baseline")
    rows[0]["failure"] = "diverged"
    with pytest.raises(ValueError):
        compare(rows, "candidate", "baseline")


def test_missing_pair_rejected():
    with pytest.raises(KeyError):
        compare(trials()[1:], "candidate", "baseline")
