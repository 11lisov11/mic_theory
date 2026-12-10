import math

import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from control.current_only_speed_foc import SpeedFocConfig
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF
from control import conditional_spectral_commissioning as subject
from tools.study_leakage_probe_ablation import ForecastPointEstimate


def controller(mode="adaptive_command"):
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    obs = LeakageAdaptiveInductionEKF(motor, np.eye(2)*.001)
    obs.x[:6] = [.7, .3, .35, .02, 100., .3]
    c = subject.ConditionalSpectralCommissioningFOC(motor,
        SpeedFocConfig(current_limit=1.25, speed_bandwidth=80., load_feedforward=True), observer=obs,
        forecast_observer=ForecastPointEstimate(obs), profile="none", projection_enabled=True, spectral_mode=mode)
    return c, obs


def test_mixed_complete_blocks_preserve_mean_squared_reference_and_amplitude():
    x = subject.BlockFluxExcitation()
    values = []
    for k in range(10):
        x.frequency_hz = (10, 40, 80)[k % 3]
        x.block_start_s = .3+k*.1
        block = np.array([.35*x.deviation((3000+k*1000+j)*.0001) for j in range(1000)])
        assert abs(block.sum()*.0001) < 1e-13
        assert (block@block)*.0001 == pytest.approx(.0000153125, rel=1e-12)
        assert abs(block[0]) < 1e-13
        values.extend(block)
    assert np.max(np.abs(values)) <= .0175+1e-12


def test_full_estimated_forecast_and_four_target_map_leave_live_state_untouched():
    c, obs = controller()
    c.current_integral[:] = [.03, .05]
    c.speed_integral = .02
    before = obs.x.copy(), obs.p.copy(), obs.q_spectral.copy(), c.current_integral.copy(), c.speed_integral, c.config
    row = subject.forecast_candidate(c, obs.x.copy(), obs.r.copy(), obs.nominal, 80,
        speed_reference=100., vdc=325., time_s=.3)
    assert row["failure"] is None and row["nuisance_rank"] <= 10
    assert row["command_risk_v2"] >= 0 and 0 <= row["information_score"] <= 4.
    assert np.array(row["conditional_fisher"]).shape == (4, 4)
    assert np.array(row["command_map"]).shape == (2, 4)
    assert np.linalg.norm(np.array(row["command_map"])[:, 3]) > 0
    for a, b in zip((obs.x, obs.p, obs.q_spectral, c.current_integral), before[:4]):
        np.testing.assert_array_equal(a, b)
    assert c.speed_integral == before[4] and c.config == before[5] and c.last_step == -1


def test_order_independent_score_ties_prefer_strong80_and_failures_are_not_selected():
    rows = [dict(frequency_hz=f, failure=None, information_score=1., command_risk_v2=2.) for f in (10, 40, 80)]
    for mode in ("adaptive_information", "adaptive_command"):
        assert subject.choose_candidate(rows, mode) == subject.choose_candidate(rows[::-1], mode) == 80
        rows[2]["failure"] = "preview failed"
        assert subject.choose_candidate(rows, mode) == 40
        rows[2]["failure"] = None
    with pytest.raises(subject.PredictionInfeasible):
        subject.choose_candidate([dict(frequency_hz=80, failure="infeasible")], "adaptive_command")


def test_decisions_are_causal_block_boundaries_and_candidate_inputs_are_copies(monkeypatch):
    c, obs = controller()
    original = obs.x.copy()
    calls = []
    def forecast(ctrl, estimated, covariance, nominal, frequency, **kw):
        calls.append((frequency, kw["time_s"]))
        estimated[:] = 999.
        return dict(frequency_hz=frequency, failure=None, command_risk_v2=frequency, information_score=-frequency)
    monkeypatch.setattr(subject, "forecast_candidate", forecast)
    for k in range(3000, 3005):
        c.command(obs.x[:6], speed_reference=100., vdc=325., time_s=k*.0001, dt=.0001)
    assert calls == [(10, .3), (40, .3), (80, .3)]
    assert c.spectral_decisions[0]["selected_frequency_hz"] == 10
    np.testing.assert_array_equal(obs.x, original)
    with pytest.raises(ValueError):
        c.command(obs.x[:6], speed_reference=100., vdc=325., time_s=.5, dt=.0001)
    assert len(c.spectral_decisions) == 1


def test_invalid_mode_or_sampling_rejected_before_spectral_planning(monkeypatch):
    c, obs = controller()
    with pytest.raises(ValueError):
        c.command(obs.x[:6], speed_reference=100., vdc=325., time_s=.3, dt=.0002)
    assert c.last_step == -1 and not c.spectral_decisions
    with pytest.raises(ValueError):
        subject.forecast_candidate(c, obs.x, obs.r, obs.nominal, 20, speed_reference=100., vdc=325., time_s=.3)
