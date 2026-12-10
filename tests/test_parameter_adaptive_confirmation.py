from copy import deepcopy

import pytest

from tools.confirm_parameter_adaptive_speed import selection_from_training
from tools.analyze_parameter_adaptive_confirmation import analyze


def training():
    methods = [m+"_t060" for m in ("fixed_q0001", "fixed_q001", "fixed_q01", "fixed_q1",
               "joint_estimator", "joint_coupled", "joint_confidence")]
    rows = [dict(seed=s, scenario="parameter_drift", method=m, failure=None, completed_steps=25000,
        duration_s=2.5, tracking_mae_rad_s=1.+j*.1, estimation_mae_rad_s=.8, peak_current_a=1.2,
        copper_energy_j=30., steady_torque_std_nm=.02, steady_current_std_a=.03,
        current_limit_violated=False, recovery_s=None, bound_hits=0, runtime_s=4.,
        actual_initial_parameters={"rs": 8.}, load_start_s=1., load_level_nm=.4)
        for s in range(8) for j, m in enumerate(methods)]
    return dict(rows=rows, seeds=list(range(8)), cases=["parameter_drift"], methods=methods,
                settings=dict(dt_s=1e-4, torque_caps_nm=[.6]))


def confirmation():
    selected = selection_from_training(training())
    result = training()
    result["methods"] = ["fixed_reference", "joint_only", "direct_feedback", "confidence_feedback"]
    result["rows"] = []
    for s in result["seeds"]:
        for j, label in enumerate(result["methods"]):
            row = deepcopy(training()["rows"][0])
            row.update(seed=s, method=label, base_method=selected["parameter_drift"][label],
                torque_limit_nm=.6, tracking_mae_rad_s=.6 if label == "confidence_feedback" else 1.)
            result["rows"].append(row)
    result["selection"] = dict(selection=selected, holdout_seeds=result["seeds"], confidence=.975,
        bootstrap_draws=10000, bootstrap_seed=103314, primary_cases=["parameter_drift"],
        primary_candidate="confidence_feedback")
    return result


def test_selection_uses_training_and_requires_tuning_grid():
    selected = selection_from_training(training())
    assert selected["parameter_drift"]["fixed_reference"] == "fixed_q0001"
    broken = training()
    broken["settings"]["torque_caps_nm"] = [1.1]
    with pytest.raises(ValueError, match="common-cap"):
        selection_from_training(broken)


def test_primary_and_configuration_contract():
    result = confirmation()
    primary = analyze(result)["primary"][0]
    assert primary["statistical_mae_pass"]
    assert primary["observed_practical_pass"]
    assert primary["peak_noninferiority_pass"]
    result["rows"][0]["torque_limit_nm"] = 1.1
    with pytest.raises(ValueError, match="configuration"):
        analyze(result)
