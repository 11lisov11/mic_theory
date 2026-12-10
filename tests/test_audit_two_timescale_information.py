import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from tools.audit_two_timescale_information import audit_trial, aggregate


def test_estimated_zero_history_creates_no_four_parameter_information():
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    history = dict(start_s=.25, dt_s=.0001, estimated_anchor=[0.]*10,
        commands=[[0., 0.]]*400, measurement_covariance=(np.eye(2)*.001).tolist(),
        accepted_post_step_mask=[True]*399+[False])
    row = dict(seed=104200, scenario="nominal", method="none", estimated_information_histories=[history])
    audit = audit_trial((row, motor))[0]
    assert audit["failure"] is None and audit["accepted_samples"] == 399
    assert audit["weakest_information"] == 0. and audit["posterior_trace"] == 4.


def test_incomplete_audit_grid_cannot_be_silently_averaged():
    with pytest.raises(ValueError):
        aggregate([], dict(cases=["nominal"], methods=["none"], seeds=[104200]))
