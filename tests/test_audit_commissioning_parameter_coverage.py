from dataclasses import asdict

import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from tools.audit_commissioning_parameter_coverage import audit, true_parameter_logs


def fixture():
    m = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    samples = [dict(time_s=k*.005, parameter_logs=[0., 0., 0., 0.], parameter_variances=[.01]*4) for k in range(500)]
    row = dict(seed=102200, scenario="nominal", method="none", failure=None, completed_steps=25000,
               duration_s=2.5, actual_initial_parameters=asdict(m), estimated_parameter_samples=samples)
    return dict(rows=[row], seeds=[102200], cases=["nominal"], methods=["none"], settings=dict(dt_s=.0001)), m


def test_actual_parameter_comparison_is_evaluation_only_and_times_are_clustered():
    r, m = fixture()
    a = audit(r, m)
    assert all(x["inclusion_fraction"] == 1. for x in a["aggregates"])
    assert all(x["seed_clusters"] == 1 for x in a["aggregates"])
    assert not a["statistically_confirmed"]
    for sample in r["rows"][0]["estimated_parameter_samples"]:
        sample["parameter_logs"][3] = .3
    b = audit(r, m)
    assert all(x["inclusion_fraction"] == 0. for x in b["aggregates"] if x["parameter"] == "logLeakage")


def test_noncommon_leakage_target_is_not_invented():
    r, m = fixture()
    actual = r["rows"][0]["actual_initial_parameters"]
    actual["ls"] += .001
    with pytest.raises(ValueError):
        true_parameter_logs(actual, m, "nominal", 1.)


def test_bad_variance_or_missing_time_samples_are_rejected():
    r, m = fixture()
    r["rows"][0]["estimated_parameter_samples"][1]["parameter_variances"][0] = -.01
    with pytest.raises(ValueError):
        audit(r, m)
    r, m = fixture()
    r["rows"][0]["estimated_parameter_samples"].pop()
    with pytest.raises(ValueError):
        audit(r, m)
