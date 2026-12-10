from dataclasses import replace

import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from control.current_only_speed_foc import SpeedFocConfig
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF
from tools.study_leakage_probe_ablation import ForecastPointEstimate
from control import leakage_commissioning_burst as burst


def make(profile):
    m = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    obs = LeakageAdaptiveInductionEKF(m, np.eye(2)*.001)
    obs.x[:6] = [.7, 0., .35, 0., 3., .1]
    foc = burst.LeakageCommissioningFOC(m, SpeedFocConfig(torque_limit=.6),
        observer=obs, forecast_observer=ForecastPointEstimate(obs), profile=profile)
    return foc, obs


def feasible(*args, **kwargs):
    return [dict(word="d_axis", feasible=True)]


def command(foc, obs, step):
    return foc.command(obs.x[:6], speed_reference=3., vdc=325., time_s=step*.0001, dt=.0001)


@pytest.mark.parametrize("profile,start", [("preflux_100ms", 500), ("ramp_100ms", 2500), ("late_100ms", 8000)])
def test_exact_burst_edges_budget_and_zero_mean_without_any_parameter_freeze(monkeypatch, profile, start):
    monkeypatch.setattr(burst, "evaluate_probes", feasible)
    foc, obs = make(profile)
    before = obs.x.copy(), obs.p.copy(), obs.q_spectral.copy()
    for k in range(start-1, start+1001):
        command(foc, obs, k)
    assert foc.active_index == 1000
    assert foc.probe_energy == pytest.approx(1.6)
    assert foc.applied_counts["d_axis"] == 1000
    np.testing.assert_allclose(foc.probe_sum, 0., atol=1e-12)
    assert len(foc.decisions) == 5 and foc.clipped_steps == 0
    np.testing.assert_array_equal(obs.x, before[0])
    np.testing.assert_array_equal(obs.p, before[1])
    np.testing.assert_array_equal(obs.q_spectral, before[2])


def test_preflux_probe_does_not_advance_torque_enable(monkeypatch):
    monkeypatch.setattr(burst, "evaluate_probes", feasible)
    foc, obs = make("preflux_100ms")
    foc.speed_integral = 17.
    command(foc, obs, 500)
    assert foc.speed_integral == 0.
    assert foc.config.preflux_s == .25
    assert foc.active_index == 1


def test_posterior_trigger_is_causal_once_only_and_covariance_is_not_modified(monkeypatch):
    monkeypatch.setattr(burst, "evaluate_probes", feasible)
    foc, obs = make("posterior_100ms")
    obs.p[9, 9] = .005
    command(foc, obs, 600)
    assert foc.burst_start == 600 and foc.trigger_reason == "posterior_heuristic"
    obs.p[9, 9] = 0.
    for k in range(601, 1601):
        command(foc, obs, k)
    assert foc.active_index == 1000 and foc.burst_start == 600
    assert obs.p[9, 9] == 0.
    assert foc.probe_energy == pytest.approx(1.6)


def test_no_posterior_trigger_uses_declared_deadline_not_a_truth_signal(monkeypatch):
    monkeypatch.setattr(burst, "evaluate_probes", feasible)
    foc, obs = make("posterior_100ms")
    obs.p[9, 9] = 0.
    command(foc, obs, 7999)
    assert foc.burst_start is None
    command(foc, obs, 8000)
    assert foc.burst_start == 8000 and foc.trigger_reason == "deadline"


def test_forecast_rejection_is_not_silently_charged_as_executed_energy(monkeypatch):
    monkeypatch.setattr(burst, "evaluate_probes", lambda *a, **kw: [dict(word="d_axis", feasible=False)])
    foc, obs = make("preflux_100ms")
    for k in range(500, 1500):
        command(foc, obs, k)
    assert foc.active_index == 1000
    assert foc.applied_counts["none"] == 1000
    assert foc.probe_energy == 0.


def test_invalid_time_grid_and_schedule_are_rejected():
    foc, obs = make("none")
    command(foc, obs, 0)
    with pytest.raises(ValueError):
        command(foc, obs, 2)
    with pytest.raises(ValueError):
        replace(foc.schedule, duration_steps=3)
    with pytest.raises(ValueError):
        replace(foc.schedule, leakage_sd_threshold=float("nan"))
