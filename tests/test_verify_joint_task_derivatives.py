import numpy as np

from control.current_only_induction_ekf import ObserverMotor
from tools.verify_joint_task_derivatives import check_anchor


def test_full_twenty_ms_common_task_passes_independent_fourteen_direction_check():
    nominal = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    x = [.7, .5, .35, .03, 3., .02, .1, -.1, -.16, .18]
    prefix = np.tile([5., 3.], (400, 1))
    record = check_anchor((dict(seed=108200, scenario="synthetic", start_s=.35), x, prefix, nominal))
    assert record["failure"] is None and record["state_match"]
    assert len(record["directions"]) == 14 and all(d["passed"] for d in record["directions"])
    assert all(d["max_normalized_derivative_error"] == 0. for d in record["directions"][12:])


def test_invalid_estimated_anchor_is_recorded_not_silently_filtered():
    nominal = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    record = check_anchor(({}, [0.]*9, np.zeros((400, 2)), nominal))
    assert record["failure"] is not None and not record["state_match"] and not record["directions"]
