import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from tools import study_fixed_task_spectral_commissioning as subject


def test_baseline_identity_and_common_task_dispatch_restore_scoped_factory():
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    job = dict(nominal=motor, seed=108202, case="nominal", duration=.31)
    factory = subject.previous.ConditionalSpectralCommissioningFOC
    expected, expected_trace = subject.previous.execute(dict(job, mode="fixed80"))
    row, trace = subject.execute(dict(job, mode="fixed80"))
    for k in ("peak_current_a", "copper_energy_j", "flux_reference_norm_budget_wb2s"):
        assert row[k] == expected[k]
    np.testing.assert_allclose([r["speed_true"] for r in trace], [r["speed_true"] for r in expected_trace])
    common, _ = subject.execute(dict(job, mode="adaptive_common_command"))
    assert common["failure"] is None
    assert common["method"] == common["spectral_mode"] == "adaptive_common_command"
    assert common["planning_failures"] == 0 and common["spectral_decisions"][0]["task_frequency_hz"] == 80
    assert subject.previous.ConditionalSpectralCommissioningFOC is factory
    with pytest.raises(ValueError):
        subject.execute(dict(job, mode="fixed40"))
