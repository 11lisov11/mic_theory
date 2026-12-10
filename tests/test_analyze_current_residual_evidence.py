import copy

import pytest

from tools.analyze_current_residual_evidence import analyze, LABELS, METHODS, scenarios


def fixture():
    rows = [dict(seed=seed, scenario=case, cause=cause, method=method,
                 action="reject", risk=.4, posterior=[.2]*5 if method.startswith(("ar1", "iid")) else None)
            for seed in range(3) for case in scenarios() for cause in LABELS for method in METHODS]
    return dict(rows=rows, failures=[], seed_offset=0, seeds=3)


def test_balanced_grid_constant_risk_intervals_and_no_fake_accepted_accuracy():
    result = analyze(fixture())
    assert result["windows"] == 240 and result["decisions"] == 1440
    assert result["primary"][0]["difference_interval"] == [0., 0.]
    assert not result["primary"][0]["improvement_screen_passed"]
    assert all(r["accepted_error_fraction"] is None for r in result["aggregate"])


def test_failed_windows_suppress_superiority():
    data = fixture()
    data["failures"] = [dict(error="diverged")]
    assert analyze(data)["primary"] == []


def test_duplicates_missing_risk_tampering_and_bad_probabilities_rejected():
    original = fixture()
    for mutation in ("missing", "duplicate", "risk", "posterior"):
        data = copy.deepcopy(original)
        if mutation == "missing":
            data["rows"].pop()
        elif mutation == "duplicate":
            data["rows"].append(data["rows"][0])
        elif mutation == "risk":
            data["rows"][0]["risk"] = 0.
        else:
            data["rows"][0]["posterior"] = [1.]*5
        with pytest.raises(ValueError):
            analyze(data)
