from dataclasses import replace

import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from control.current_only_speed_foc import SpeedFocConfig
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF
from control.control_relevant_probe_selector import ProbeConfig
from tools.study_leakage_probe_ablation import ForecastPointEstimate
from control.two_timescale_commissioning import FluxExcitation, TwoTimescaleCommissioningFOC, EstimatedInformationRecorder


def nominal():
    return ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)


def test_complete_slow_cycles_have_zero_mean_equal_norm_budget_and_bounded_reference():
    times = np.arange(25000)*.0001
    for f in (2, 5, 10):
        excitation = FluxExcitation(frequency_hz=f)
        values = np.array([.35*excitation.deviation(t) for t in times])
        assert np.abs(values).max() <= .35*.05+1e-14
        assert values.sum()*.0001 == pytest.approx(0., abs=1e-14)
        assert np.sum(values*values)*.0001 == pytest.approx(.000153125, rel=1e-12)
        assert excitation.deviation(.2999) == 0. and excitation.deviation(1.3) == 0.
    assert FluxExcitation(frequency_hz=0).deviation(.7) == 0.
    with pytest.raises(ValueError):
        FluxExcitation(frequency_hz=2.5)


def test_flux_modulation_never_changes_live_estimator_or_torque_enable():
    obs = LeakageAdaptiveInductionEKF(nominal(), np.eye(2)*.001)
    obs.x[:6] = [.7, 0., .35, 0., 3., .3]
    controller = TwoTimescaleCommissioningFOC(nominal(), SpeedFocConfig(), observer=obs,
        forecast_observer=ForecastPointEstimate(obs), profile="none", flux_excitation=FluxExcitation(frequency_hz=5))
    saved = obs.x.copy(), obs.p.copy(), obs.q_spectral.copy()
    for k in range(3500, 3510):
        controller.command(obs.x[:6], speed_reference=3., vdc=325., time_s=k*.0001, dt=.0001)
    assert controller.config.preflux_s == .25
    assert controller.config.flux_reference > .35
    assert controller.flux_reference_norm_budget > 0.
    np.testing.assert_array_equal(obs.x, saved[0])
    np.testing.assert_array_equal(obs.p, saved[1])
    np.testing.assert_array_equal(obs.q_spectral, saved[2])


def test_recorded_histories_are_live_only_and_missing_samples_add_no_information(monkeypatch):
    obs = LeakageAdaptiveInductionEKF(nominal(), np.eye(2)*.001)
    replay = EstimatedInformationRecorder(obs, robust_nis_limit=25.)
    replay.STARTS, replay.WINDOW_STEPS = (0,), 16
    actual_predict, calls = obs.predict, []
    def predict(v, dt):
        calls.append(1)
        return actual_predict(v, dt)
    monkeypatch.setattr(obs, "predict", predict)
    for k in range(16):
        sample = k-2
        if sample >= 0 and sample != 5:
            replay.correct((0., 0.), sample)
        replay.predict((0., 0.), .0001)
    assert len(calls) > 16 and replay.index == 16
    assert len(replay.histories) == 1
    history = replay.histories[0]
    assert len(history["commands"]) == 16
    assert sum(history["accepted_post_step_mask"]) == 12
    assert not history["accepted_post_step_mask"][4]
    np.testing.assert_array_equal(history["estimated_anchor"], np.zeros(10))


def test_unregistered_sampling_rate_is_rejected_without_modifying_controller_reference():
    obs = LeakageAdaptiveInductionEKF(nominal(), np.eye(2)*.001)
    kwargs = dict(observer=obs, forecast_observer=ForecastPointEstimate(obs), profile="none")
    with pytest.raises(ValueError):
        TwoTimescaleCommissioningFOC(nominal(), SpeedFocConfig(), probe_config=ProbeConfig(dt_s=.0002), **kwargs)
    controller = TwoTimescaleCommissioningFOC(nominal(), SpeedFocConfig(), **kwargs)
    with pytest.raises(ValueError):
        controller.command(obs.x[:6], speed_reference=0., vdc=325., time_s=.1, dt=.001)
    assert controller.config.flux_reference == .35 and controller.last_step == -1
