from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from control.control_relevant_parameter_information import predicted_parameter_history
from control.current_only_induction_ekf import ObserverMotor
from control.current_only_speed_foc import CurrentOnlySpeedFOC, SpeedFocConfig
from control.parameter_adaptive_induction_ekf import ParameterAdaptiveInductionEKF
from control import control_relevant_probe_selector as probe


def motor():
    return ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)


def state():
    return np.array([.72, .5, .35, 0., 3., .25, .03, -.02, .01])


def test_each_word_is_zero_mean_equal_energy_in_every_rotated_basis():
    for theta in (0., .37, 3., -19.):
        for name in probe.WORDS:
            word = probe.rotate_word(name, theta, 4.)
            np.testing.assert_allclose(word.sum(axis=0), 0., atol=2e-15)
            np.testing.assert_allclose(np.sum(word*word, axis=1), 16., atol=1e-14)


def test_companion_forecast_agrees_with_frozen_currents_and_all_tangents():
    rng = np.random.default_rng(71)
    commands = rng.normal(0., 3., (28, 2))
    x = state()
    old_current, old_tangent = predicted_parameter_history(x, commands, .0001, motor())
    new_states, new_tangent = probe.predict_probe_path(x, commands, .0001, motor())
    np.testing.assert_allclose(new_states[:, :2], old_current, atol=1e-14)
    np.testing.assert_allclose(new_tangent, old_tangent, atol=1e-14)
    without, tangent = probe.predict_probe_path(x, commands, .0001, motor(), information=False)
    np.testing.assert_array_equal(without, new_states)
    assert tangent is None


def test_forecasts_and_information_scoring_do_not_advance_live_controller_or_estimate():
    foc = CurrentOnlySpeedFOC(motor(), SpeedFocConfig(torque_limit=.6, load_feedforward=True))
    foc.current_integral[:] = [.1, -.2]
    foc.speed_integral = .12
    x = state()
    before = x.copy(), foc.current_integral.copy(), foc.speed_integral
    cfg = probe.ProbeConfig(horizon_steps=12)
    first = probe.evaluate_probes(foc, x, motor(), np.eye(2)*.001, cfg,
                                 speed_reference=3., vdc=325., time_s=1.)
    second = probe.evaluate_probes(foc, x, motor(), np.eye(2)*.001, cfg,
                                  speed_reference=3., vdc=325., time_s=1.)
    assert first == second
    np.testing.assert_array_equal(x, before[0])
    np.testing.assert_array_equal(foc.current_integral, before[1])
    assert foc.speed_integral == before[2]
    for r in first:
        assert np.isfinite(r["command_variance_v2"]) and r["command_variance_v2"] >= 0
        assert r["probe_voltage_energy_v2s"] == pytest.approx(16*.0012)
        np.testing.assert_allclose(r["probe_voltage_sum_v"], 0., atol=1e-14)


def test_future_forecast_uses_only_estimated_observer_fields_and_deterministic_tie_break(monkeypatch):
    # No plant, truth, shaft-angle or reference trajectory is available.
    obs = SimpleNamespace(x=state(), nominal=motor(), r=np.eye(2)*.001)
    captured = []
    def evaluate(controller, estimated, nominal, covariance, config, **kwargs):
        captured.append(estimated.copy())
        return [dict(word=n, feasible=True, command_variance_v2=1.) for n in probe.WORDS]
    monkeypatch.setattr(probe, "evaluate_probes", evaluate)
    foc = probe.ControlRelevantProbeFOC(motor(), SpeedFocConfig(torque_limit=.6), observer=obs, mode="adaptive")
    foc.command(obs.x[:6], speed_reference=3., vdc=325., time_s=.25, dt=.0001)
    assert foc.selected == "d_axis"
    np.testing.assert_array_equal(captured[0], obs.x)


def test_infeasible_library_adds_no_probe_and_records_rejection(monkeypatch):
    obs = ParameterAdaptiveInductionEKF(motor(), np.eye(2)*.001)
    obs.x[:] = state()
    def evaluate(*args, **kwargs):
        return [dict(word=n, feasible=False, command_variance_v2=0.) for n in probe.WORDS]
    monkeypatch.setattr(probe, "evaluate_probes", evaluate)
    cfg = SpeedFocConfig(torque_limit=.6)
    foc = probe.ControlRelevantProbeFOC(motor(), cfg, observer=obs, mode="adaptive")
    plain = CurrentOnlySpeedFOC(motor(), cfg)
    output = foc.command(obs.x[:6], speed_reference=3., vdc=325., time_s=.25, dt=.0001)
    assert output == plain.command(obs.x[:6], speed_reference=3., vdc=325., time_s=.25, dt=.0001)
    assert foc.selected is None and foc.probe_energy == 0.
    assert len(foc.decisions) == 1


def test_repeated_live_word_keeps_zero_mean_and_records_actual_energy(monkeypatch):
    obs = ParameterAdaptiveInductionEKF(motor(), np.eye(2)*.001)
    obs.x[:] = state()
    monkeypatch.setattr(probe, "evaluate_probes", lambda *args, **kw:
        [dict(word="d_axis", feasible=True, command_variance_v2=None)])
    foc = probe.ControlRelevantProbeFOC(motor(), SpeedFocConfig(torque_limit=.6), observer=obs, mode="d_axis")
    for k in range(12):
        angle = k*.13
        obs.x[2:4] = [.35*np.cos(angle), .35*np.sin(angle)]
        foc.command(obs.x[:6], speed_reference=3., vdc=325., time_s=.25+k*.0001, dt=.0001)
    np.testing.assert_allclose(foc.probe_sum, 0., atol=1e-13)
    assert foc.probe_energy == pytest.approx(12*16*.0001)
    assert foc.applied_counts["d_axis"] == 12
    assert foc.clipped_steps == 0


def test_voltage_clipping_is_visible_and_invalid_configuration_is_rejected(monkeypatch):
    obs = ParameterAdaptiveInductionEKF(motor(), np.eye(2)*.001)
    obs.x[:] = state()
    monkeypatch.setattr(probe, "evaluate_probes", lambda *args, **kw:
        [dict(word="d_axis", feasible=True, command_variance_v2=None)])
    foc = probe.ControlRelevantProbeFOC(motor(), SpeedFocConfig(), observer=obs, mode="d_axis")
    command = foc.command(obs.x[:6], speed_reference=3., vdc=1., time_s=.25, dt=.0001)
    assert np.linalg.norm(command) <= .95/np.sqrt(3)+1e-12
    assert foc.clipped_steps == 1
    with pytest.raises(ValueError):
        foc.command(obs.x[:6], speed_reference=3., vdc=325., time_s=.26, dt=.001)
    with pytest.raises(ValueError):
        replace(foc.probe_config, horizon_steps=15)
    with pytest.raises(ValueError):
        replace(foc.probe_config, amplitude_v=float("nan"))
