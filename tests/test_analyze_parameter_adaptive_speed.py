from copy import deepcopy

import pytest

from tools.analyze_parameter_adaptive_speed import analyze


def sample():
    rows = [dict(seed=s, scenario="drift", method=m, failure=None, completed_steps=25000,
        duration_s=2.5, tracking_mae_rad_s=1., estimation_mae_rad_s=.8, peak_current_a=1.2,
        copper_energy_j=30., steady_torque_std_nm=.02, steady_current_std_a=.03,
        current_limit_violated=False, recovery_s=None, bound_hits=0, runtime_s=4.,
        actual_initial_parameters={"rs": 8.}, load_start_s=1., load_level_nm=.4)
        for s in (1, 2) for m in ("fixed_q001", "joint_estimator")]
    return dict(rows=rows, seeds=[1, 2], cases=["drift"], methods=["fixed_q001", "joint_estimator"],
                settings=dict(dt_s=1e-4))


def test_completeness_and_failure_not_hidden():
    result = sample()
    assert analyze(result)["verdict"] == "EXPLORATORY_ONLY"
    duplicate = deepcopy(result)
    duplicate["rows"][0] = duplicate["rows"][1]
    with pytest.raises(ValueError, match="missing or duplicate"):
        analyze(duplicate)
    result["rows"][0]["failure"] = "bad"
    with pytest.raises(ValueError, match="failed"):
        analyze(result)


def test_plant_mismatch_or_invalid_metric_rejected():
    result = sample()
    result["rows"][0]["load_level_nm"] = .5
    with pytest.raises(ValueError, match="unequal exogenous"):
        analyze(result)
    result = sample()
    result["rows"][0]["tracking_mae_rad_s"] = float("nan")
    with pytest.raises(ValueError, match="invalid score"):
        analyze(result)
