import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from control.current_only_speed_foc import SpeedFocConfig
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF
from control.two_timescale_commissioning import TwoTimescaleCommissioningFOC
from control.predictive_current_voltage_projection import VoltageProjection
from control import current_constrained_commissioning as subject
from tools.study_leakage_probe_ablation import ForecastPointEstimate


def controller(enabled=True):
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    observer = LeakageAdaptiveInductionEKF(motor, np.eye(2)*.001)
    observer.x[:6] = [.7, .3, 0., .35, 100., .3]
    return subject.CurrentConstrainedCommissioningFOC(motor, SpeedFocConfig(current_limit=1.25),
        observer=observer, forecast_observer=ForecastPointEstimate(observer), profile="none",
        projection_enabled=enabled), observer


def args():
    return dict(speed_reference=100., vdc=325., time_s=.4, dt=.0001)


def test_current_backcalculation_uses_estimated_flux_rotation_and_preserves_observer(monkeypatch):
    c, obs = controller()
    before = obs.x.copy(), obs.p.copy(), obs.q_spectral.copy()
    monkeypatch.setattr(TwoTimescaleCommissioningFOC, "command", lambda self, x, **kw: (10., 20.))
    monkeypatch.setattr(subject, "project_voltage", lambda *a, **kw:
        VoltageProjection((8., 17.), (.6, .2), True, True, True, 2))
    assert c.command(obs.x[:6], **args()) == (8., 17.)
    np.testing.assert_allclose(c.current_integral, [-.12, .08], atol=1e-14)
    for a, b in zip((obs.x, obs.p, obs.q_spectral), before):
        np.testing.assert_array_equal(a, b)
    assert c.filter_limited == 1 and c.solver_iterations == 2


@pytest.mark.parametrize("enabled", [False, True])
def test_iq_outward_speed_integration_is_disabled_in_both_arms(monkeypatch, enabled):
    c, obs = controller(enabled)
    c.speed_integral = .4
    def raw(self, x, **kw):
        self.speed_integral += .1
        return (0., 0.)
    monkeypatch.setattr(TwoTimescaleCommissioningFOC, "command", raw)
    monkeypatch.setattr(subject, "project_voltage", lambda *a, **kw:
        VoltageProjection((0., 0.), (0., 0.), True, False, True, 0))
    c.command(obs.x[:6], **dict(args(), speed_reference=10000.))
    assert c.speed_integral == .4 and c.speed_aw_steps == 1


def test_infeasibility_stops_before_any_fallback_voltage_can_be_returned(monkeypatch):
    c, obs = controller()
    monkeypatch.setattr(TwoTimescaleCommissioningFOC, "command", lambda self, x, **kw: (10., 20.))
    monkeypatch.setattr(subject, "project_voltage", lambda *a, **kw:
        VoltageProjection((8., 17.), (20., 20.), False, True, False, 60))
    with pytest.raises(subject.PredictionInfeasible, match="supervisor stop"):
        c.command(obs.x[:6], **args())
    assert c.filter_infeasible == 1 and c.predicted_next_current is None
    assert c.speed_integral == 0.


def test_disabled_filter_does_not_change_unsaturated_frozen_command():
    c, obs = controller(False)
    original = TwoTimescaleCommissioningFOC(c.motor, c.config, observer=obs,
        forecast_observer=ForecastPointEstimate(obs), profile="none")
    expected = original.command(obs.x[:6], **args())
    assert c.command(obs.x[:6], **args()) == expected
    np.testing.assert_array_equal(c.current_integral, original.current_integral)
    assert c.speed_integral == original.speed_integral


def test_torque_bound_without_current_projection_and_preflux_reset():
    from dataclasses import replace
    c, obs = controller(False)
    c.config = replace(c.config, torque_limit=.05)
    c.speed_integral = .04
    c.command(obs.x[:6], **dict(args(), speed_reference=105.))
    assert c.last_scale == 1. and c.speed_aw_steps == 1 and c.speed_integral == .04
    c, obs = controller(False)
    c.speed_integral = .04
    c.command(obs.x[:6], **dict(args(), speed_reference=105., time_s=.01))
    assert c.speed_integral == 0. and c.speed_aw_steps == 0
