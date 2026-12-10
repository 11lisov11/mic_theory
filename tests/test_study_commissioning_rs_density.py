import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from tools import study_commissioning_rs_density as grid


def test_only_rs_process_variance_changes_and_factories_are_restored(monkeypatch):
    original = grid.commissioning.LeakageAdaptiveInductionEKF
    def fake(job):
        obs = grid.commissioning.LeakageAdaptiveInductionEKF(job["nominal"], np.eye(2)*.001)
        ref = original(job["nominal"], np.eye(2)*.001)
        assert obs.q_spectral[6] == .01
        np.testing.assert_array_equal(obs.q_spectral[np.arange(10) != 6], ref.q_spectral[np.arange(10) != 6])
        np.testing.assert_array_equal(obs.p, ref.p)
        return dict(method=job["profile"]), []
    monkeypatch.setattr(grid.commissioning, "execute", fake)
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    row, _ = grid.execute(dict(nominal=motor, profile="none", density_name="q01"))
    assert row["method"] == "none_q01" and row["rs_process_density"] == .01
    assert grid.commissioning.LeakageAdaptiveInductionEKF is original


def test_unknown_or_unsupported_profile_is_rejected():
    with pytest.raises(ValueError):
        grid.execute(dict(profile="continuous", density_name="q01"))
