import inspect

import numpy as np

from control.current_only_induction_ekf import ObserverMotor
from control.parameter_adaptive_induction_ekf import ParameterAdaptiveInductionEKF
from tools.study_parameter_adaptive_speed import run_trial


def test_short_run_repeats_and_observer_has_no_truth_interface():
    nominal = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    a, _ = run_trial(nominal, 96200, "nominal", "joint_estimator", duration=.02)
    b, _ = run_trial(nominal, 96200, "nominal", "joint_estimator", duration=.02)
    a.pop("runtime_s")
    b.pop("runtime_s")
    assert a == b
    assert a["failure"] is None
    assert list(inspect.signature(ParameterAdaptiveInductionEKF.correct).parameters) == ["self", "current"]
    assert list(inspect.signature(ParameterAdaptiveInductionEKF.predict).parameters) == ["self", "voltage", "dt"]


def test_dormant_parameters_stay_dormant():
    nominal = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    obs = ParameterAdaptiveInductionEKF(nominal, np.eye(2)*1e-4, active=(True, False, False))
    for _ in range(20):
        obs.correct((.001, -.002))
        obs.predict((2., 0.), 1e-4)
    np.testing.assert_array_equal(obs.x[7:], [0., 0.])
