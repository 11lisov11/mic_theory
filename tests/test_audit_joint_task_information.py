from copy import deepcopy

import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from tools import audit_joint_task_information as subject


def setup():
    anchor = dict(estimated_anchor=[.7, .5, .35, .03, 120., .3, .1, -.1, -.16, .18],
        measurement_covariance=[[.0001, .00012], [.00012, .0009]], dt_s=.0001,
        accepted_post_step_mask=[True]*400)
    inputs = {f: np.tile([5., 3.], (400, 1)).tolist() for f in subject.FREQUENCIES}
    nominal = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    return anchor, inputs, nominal


def test_common_anchor_tasks_prior_and_ties_are_not_mutated_or_given_truth():
    anchor, inputs, nominal = setup()
    before = deepcopy((anchor, inputs))
    rows, ranks = subject.audit_anchor(anchor, inputs, nominal)
    assert (anchor, inputs) == before
    assert len(rows) == 9 and len(ranks) == 3 and all(r["failure"] is None for r in rows)
    assert all(r["joint_task_choice"] == r["finite_parameter_choice"] == r["data_only_parameter_choice"] == 80 for r in ranks)
    anchor.update(speed_true=999., rotor_angle_true=float("nan"), actual_motor="do not read")
    other, other_ranks = subject.audit_anchor(anchor, inputs, nominal)
    assert rows == other and ranks == other_ranks


def test_absent_current_data_preserves_parameter_prior_and_reference_tie():
    anchor, inputs, nominal = setup()
    anchor["accepted_post_step_mask"] = [False]*400
    rows, ranks = subject.audit_anchor(anchor, inputs, nominal)
    assert all(r["parameter_data_only_trace"] == 4. and r["finite_parameter_trace"] == pytest.approx(4.) for r in rows)
    assert all(r["accepted_samples"] == 0 for r in rows)
    assert all(r["joint_task_choice"] == 80 for r in ranks)


def test_non_differentiable_common_task_retains_all_failed_cells():
    anchor, inputs, nominal = setup()
    anchor["estimated_anchor"] = [0.]*10
    inputs = {f: [[0., 0.]]*400 for f in subject.FREQUENCIES}
    rows, ranks = subject.audit_anchor(anchor, inputs, nominal)
    assert len(rows) == 9 and all(r["failure"] is not None and r["task_total"] is None for r in rows)
    assert all(r["joint_task_choice"] is None and r["failure_count"] == 3 for r in ranks)


def test_unregistered_mask_or_candidate_input_is_rejected():
    anchor, inputs, nominal = setup()
    anchor["accepted_post_step_mask"] = [1]*400
    with pytest.raises(ValueError):
        subject.audit_anchor(anchor, inputs, nominal)
    anchor["accepted_post_step_mask"] = [True]*400
    inputs.pop(80)
    with pytest.raises(ValueError):
        subject.audit_anchor(anchor, inputs, nominal)


def test_integer_grid_index_accepts_recorded_float_roundoff_not_shifted_or_duplicate_windows():
    rows = [dict(start_step=k, start_s=k*.0001, dt_s=.0001) for k in (2500, 3500, 8000, 13000, 17000)]
    assert list(subject.index_histories(rows)) == [2500, 3500, 8000, 13000, 17000]
    shifted = deepcopy(rows)
    shifted[1]["start_s"] += .0001
    with pytest.raises(ValueError):
        subject.index_histories(shifted)
    duplicate = deepcopy(rows)
    duplicate[1] = deepcopy(duplicate[0])
    with pytest.raises(ValueError):
        subject.index_histories(duplicate)
