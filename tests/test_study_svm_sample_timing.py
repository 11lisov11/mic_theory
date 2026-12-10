import numpy as np
import pytest

from control.holding_voltage_probe import holding_plans
from control.svm_sample_timing import FIXED, feasible_times, prediction
from tools.study_energy_probe import cases, make_case
from tools.study_svm_sample_timing import independent_samples, common_data, choose_fixed


def test_finite_aperture_predictor_matches_independent_dense_integration():
    motor, anchor, _ = make_case(cases()[35])
    _, plan = holding_plans(anchor, motor)
    times = feasible_times(plan)
    p = prediction(anchor, motor, plan, times)["predicted"]
    np.testing.assert_allclose(independent_samples(anchor, motor, plan, times), p, atol=1e-8, rtol=1e-7)


def test_common_sampling_disturbances_are_reproducible_bounded_and_shared():
    a, b = common_data(123, 70), common_data(123, 70)
    for x, y in zip(a, b):
        np.testing.assert_array_equal(x, y)
    assert a[2][0] == 0. and np.max(np.abs(a[2])) <= .2e-6


def test_fixed_rule_selection_is_training_only_and_uses_strata():
    rows = [dict(method=m, stratum=s, normalized_loss=float(i), energized=True)
            for s in ("nominal_scale", "drift") for i, m in enumerate(FIXED)]
    assert choose_fixed(rows)[0] == dict(nominal_scale=FIXED[0], drift=FIXED[0])
    with pytest.raises(ValueError):
        choose_fixed([])
