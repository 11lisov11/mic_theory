from copy import deepcopy

import numpy as np
import pytest

from test_conditional_spectral_commissioning import controller
from control import fixed_task_spectral_commissioning as subject


def test_same_task_scoring_does_not_reward_shrinking_candidate_target_map():
    rows = []
    for f in (10, 40, 80):
        fisher = np.eye(4)*(f/10)
        mapping = np.ones((2, 4))*(.001 if f == 10 else 1.)
        rows.append(dict(frequency_hz=f, failure=None, conditional_fisher=fisher.tolist(), command_map=mapping.tolist()))
    before = deepcopy(rows)
    selected, computed = subject.choose_fixed_task(rows)
    assert selected == 80 and rows == before
    assert computed[0]["fixed_task_risk_v2"] > computed[2]["fixed_task_risk_v2"]
    assert subject.choose_fixed_task(rows[::-1])[0] == 80


def test_missing_common80_target_does_not_trigger_an_unsafe_or_different_task_fallback():
    with pytest.raises(subject.PredictionInfeasible):
        subject.choose_fixed_task([dict(frequency_hz=80, failure="preview infeasible")])


def test_all_failed_forecasts_are_retained_before_supervisor_stop(monkeypatch):
    old, obs = controller()
    c = subject.FixedTaskSpectralCommissioningFOC(old.motor, old.config, observer=obs,
        forecast_observer=old.observer, profile="none", projection_enabled=True)
    before = obs.x.copy()
    def fail(*args, **kwargs):
        raise ValueError("injected preview fault")
    monkeypatch.setattr(subject, "forecast_candidate", fail)
    with pytest.raises(subject.PredictionInfeasible):
        c.command(obs.x[:6], speed_reference=100., vdc=325., time_s=.3, dt=.0001)
    assert c.last_step == -1 and c.spectral_decisions[0]["selected_frequency_hz"] is None
    assert len(c.spectral_decisions[0]["candidates"]) == 3
    assert c.spectral_diagnostics()["forecast_failures"] == 3
    assert c.spectral_diagnostics()["planning_failures"] == 1
    np.testing.assert_array_equal(obs.x, before)
