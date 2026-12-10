from dataclasses import replace
from unittest.mock import patch

import numpy as np

from control.current_only_induction_ekf import ObserverMotor
from tools import study_control_relevant_probe as study


def test_no_probe_wrapper_matches_frozen_strong_adaptive_reference_exactly():
    m = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    job = dict(nominal=m, seed=98200, case="nominal", duration=.02, save_trace=True)
    original = study.benchmark.CurrentOnlySpeedFOC
    def capped(motor, config):
        return original(motor, replace(config, torque_limit=.6))
    with patch.object(study.benchmark, "CurrentOnlySpeedFOC", capped):
        reference, reference_trace = study.benchmark.run_trial(**job, method="joint_coupled")
    actual, trace = study.execute(dict(**job, arm="no_probe"))
    assert trace == reference_trace
    for key in reference:
        if key not in ("runtime_s", "method"):
            assert actual[key] == reference[key]
    assert actual["probe_voltage_energy_v2s"] == 0.
    assert actual["probe_forecast_steps"] == 0
    assert study.benchmark.CurrentOnlySpeedFOC is original


def test_scoped_factories_preserve_estimator_and_restore_on_failure(monkeypatch):
    observer_factory = study.benchmark.ParameterAdaptiveInductionEKF
    controller_factory = study.benchmark.CurrentOnlySpeedFOC
    def fail(**job):
        observer = study.benchmark.ParameterAdaptiveInductionEKF(job["nominal"], np.eye(2)*.001)
        assert observer.__class__ is observer_factory
        raise RuntimeError("intentional")
    monkeypatch.setattr(study.benchmark, "run_trial", fail)
    m = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    import pytest
    with pytest.raises(RuntimeError):
        study.execute(dict(nominal=m, arm="adaptive"))
    assert study.benchmark.ParameterAdaptiveInductionEKF is observer_factory
    assert study.benchmark.CurrentOnlySpeedFOC is controller_factory
