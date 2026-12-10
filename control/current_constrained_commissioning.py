"""Estimated-current voltage filtering and anti-windup for isolated simulation."""

import math
import time

import numpy as np

from control.two_timescale_commissioning import TwoTimescaleCommissioningFOC
from control.predictive_current_voltage_projection import current_voltage_map, project_voltage


class PredictionInfeasible(ValueError):
    """Stop the simulated trajectory; never apply an infeasible fallback."""


class CurrentConstrainedCommissioningFOC(TwoTimescaleCommissioningFOC):
    def __init__(self, motor, config, *, projection_enabled, prediction_limit=1.25, **kwargs):
        if not math.isfinite(prediction_limit) or prediction_limit <= 0:
            raise ValueError("positive prediction limit required")
        super().__init__(motor, config, **kwargs)
        self.projection_enabled = bool(projection_enabled)
        self.prediction_limit = prediction_limit
        self.predicted_next_current = None
        self.filter_calls = self.filter_limited = self.filter_infeasible = 0
        self.solver_unsuccessful = self.solver_iterations = self.speed_aw_steps = 0
        self.filter_runtime_s = self.filter_max_runtime_s = 0.
        self.voltage_correction_norm_v2s = 0.

    def command(self, estimate, *, speed_reference, vdc, time_s, dt):
        old_speed_integral = self.speed_integral
        raw = np.asarray(super().command(estimate, speed_reference=speed_reference,
            vdc=vdc, time_s=time_s, dt=dt))
        cfg, motor = self.config, self.motor
        flux = math.hypot(*estimate[2:4])
        theta = math.atan2(estimate[3], estimate[2]) if flux > 1e-5 else 0.
        c, s = math.cos(theta), math.sin(theta)
        rotate = np.array([[c, s], [-s, c]])
        speed_error = speed_reference-estimate[4]
        torque_raw = 2*motor.inertia*cfg.speed_bandwidth*speed_error+old_speed_integral
        if cfg.load_feedforward:
            torque_raw += float(np.clip(estimate[5], -cfg.torque_limit, cfg.torque_limit))
        id_ref = cfg.flux_reference/motor.lm*min(1., time_s/.05)
        iq_limit = math.sqrt(max(0., cfg.current_limit**2-id_ref**2))
        available_torque = 1.5*motor.pole_pairs*(motor.lm/motor.lr)*max(flux, .08)*iq_limit
        # The parent handles torque/voltage saturation, but not the iq ellipse.
        # Apply the identical outward-integration rule to ALL comparison arms.
        freeze_speed = abs(torque_raw) > available_torque and speed_error*torque_raw > 0
        started = time.perf_counter()
        self.filter_calls += 1
        if self.projection_enabled:
            result = project_voltage(raw, estimate, motor, dt=dt, vdc=vdc,
                                     predicted_current_limit=self.prediction_limit)
            self.filter_limited += int(result.limited)
            self.solver_unsuccessful += int(not result.solver_success)
            self.solver_iterations += result.iterations
            self.predicted_next_current = np.asarray(result.predicted_current)
            if not result.feasible:
                self.filter_infeasible += 1
                self.predicted_next_current = None
                self.current_integral[:] = 0.
                self.speed_integral = 0.
                raise PredictionInfeasible("predicted current/voltage intersection infeasible: simulated supervisor stop")
            safe = np.asarray(result.command)
        else:
            offset, gain = current_voltage_map(estimate, motor, dt)
            self.predicted_next_current = offset+gain@raw
            safe = raw
        elapsed = time.perf_counter()-started
        self.filter_runtime_s += elapsed
        self.filter_max_runtime_s = max(self.filter_max_runtime_s, elapsed)
        difference = rotate@(safe-raw)
        self.current_integral += dt*cfg.current_bandwidth*difference
        self.voltage_correction_norm_v2s += float((safe-raw)@(safe-raw))*dt
        freeze_speed = freeze_speed or speed_error*difference[1] < -1e-12
        if time_s >= cfg.preflux_s and freeze_speed:
            self.speed_integral = old_speed_integral
            self.speed_aw_steps += 1
        return tuple(float(v) for v in safe)

    def constraint_diagnostics(self):
        return dict(projection_enabled=self.projection_enabled, prediction_limit_a=self.prediction_limit,
            filter_calls=self.filter_calls, filter_limited_steps=self.filter_limited,
            filter_infeasible_events=self.filter_infeasible, solver_unsuccessful_steps=self.solver_unsuccessful,
            solver_iterations=self.solver_iterations, speed_antiwindup_steps=self.speed_aw_steps,
            voltage_correction_norm_v2s=self.voltage_correction_norm_v2s,
            filter_runtime_s=self.filter_runtime_s, filter_max_host_runtime_s=self.filter_max_runtime_s)
