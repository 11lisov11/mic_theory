"""Finite commissioning probes without freezing any observer state or covariance."""

from dataclasses import dataclass
import math

import numpy as np

from control.control_relevant_probe_selector import (
    ControlRelevantProbeFOC, evaluate_probes, rotate_word,
)
from control.current_only_speed_foc import CurrentOnlySpeedFOC


PROFILES = ("none", "continuous", "preflux_100ms", "ramp_100ms", "late_100ms", "posterior_100ms")


@dataclass(frozen=True)
class CommissioningSchedule:
    duration_steps: int = 1000
    earliest_step: int = 500
    deadline_step: int = 8000
    leakage_sd_threshold: float = .03
    flux_threshold_wb: float = .2
    trigger_current_limit_a: float = 1.4

    def __post_init__(self):
        for value in (self.duration_steps, self.earliest_step, self.deadline_step):
            if not isinstance(value, int) or isinstance(value, bool) or value < 0 or value % 4:
                raise ValueError("nonnegative four-interval-aligned schedule required")
        if self.duration_steps < 4 or self.deadline_step < self.earliest_step:
            raise ValueError("positive duration and ordered scheduling window required")
        for value in (self.leakage_sd_threshold, self.flux_threshold_wb, self.trigger_current_limit_a):
            if not math.isfinite(value) or value <= 0:
                raise ValueError("positive finite posterior trigger settings required")


class LeakageCommissioningFOC(ControlRelevantProbeFOC):
    def __init__(self, motor, config, *, observer, forecast_observer, profile,
                 schedule=None, probe_config=None):
        if profile not in PROFILES or observer.x.shape != (10,) or observer.p.shape != (10, 10):
            raise ValueError("known profile and ten-state estimated observer required")
        super().__init__(motor, config, observer=forecast_observer, mode="d_axis", probe_config=probe_config)
        self.live_observer = observer
        self.profile = profile
        self.schedule = schedule or CommissioningSchedule()
        self.burst_start = None
        self.trigger_reason = None
        self.last_step = -1
        self.estimate_samples = []

    def _scheduled(self, step):
        if self.profile == "none":
            return False
        if self.profile == "continuous":
            return step >= round(self.config.preflux_s/self.probe_config.dt_s)
        fixed = dict(preflux_100ms=500, ramp_100ms=2500, late_100ms=8000)
        if self.profile in fixed:
            self.burst_start = fixed[self.profile]
            self.trigger_reason = "fixed"
        elif (self.burst_start is None and step >= self.schedule.earliest_step and
              step % self.probe_config.horizon_steps == 0):
            obs, cfg = self.live_observer, self.schedule
            uncertain = obs.p[9, 9] >= cfg.leakage_sd_threshold**2
            flux_ok = np.linalg.norm(obs.x[2:4]) >= cfg.flux_threshold_wb
            current_ok = np.linalg.norm(obs.x[:2]) <= cfg.trigger_current_limit_a
            if uncertain and flux_ok and current_ok:
                self.burst_start, self.trigger_reason = step, "posterior_heuristic"
            elif step >= cfg.deadline_step:
                self.burst_start, self.trigger_reason = step, "deadline"
        return self.burst_start is not None and self.burst_start <= step < self.burst_start+self.schedule.duration_steps

    def command(self, estimate, *, speed_reference, vdc, time_s, dt):
        cfg = self.probe_config
        if not math.isclose(dt, cfg.dt_s, rel_tol=1e-12, abs_tol=1e-15) or not math.isfinite(time_s):
            raise ValueError("finite time and declared fixed interval required")
        step = round(time_s/dt)
        if ((self.last_step >= 0 and step != self.last_step+1) or step < 0 or
                abs(step*dt-time_s) > 1e-10):
            raise ValueError("consecutive grid-aligned live commands required")
        self.last_step = step
        if step % 50 == 0:
            obs = self.live_observer
            self.estimate_samples.append(dict(time_s=time_s, parameter_logs=obs.x[6:].tolist(),
                parameter_variances=np.diag(obs.p)[6:].tolist()))
        enabled = self._scheduled(step)
        if enabled and self.active_index % cfg.horizon_steps == 0:
            rows = evaluate_probes(self, self.observer.x.copy(), self.observer.nominal,
                self.observer.r.copy(), cfg, speed_reference=speed_reference, vdc=vdc,
                time_s=time_s, names=["d_axis"], information=False)
            self.forecast_steps += 2*cfg.horizon_steps
            self.selected = "d_axis" if rows[0]["feasible"] else None
            self.decisions.append(dict(time_s=time_s, selected=self.selected, candidates=rows))
        # The ordinary FOC preflux/torque schedule is NOT changed to permit a
        # preflux probe. Only this explicitly bounded extra voltage is scheduled.
        base = np.array(CurrentOnlySpeedFOC.command(self, estimate, speed_reference=speed_reference,
                                                    vdc=vdc, time_s=time_s, dt=dt))
        if not enabled:
            return tuple(base)
        if self.active_index % 4 == 0:
            theta = math.atan2(estimate[3], estimate[2])
            self.block = (rotate_word(self.selected, theta, cfg.amplitude_v)
                          if self.selected is not None else np.zeros((4, 2)))
        raw = base+self.block[self.active_index % 4]
        norm, limit = np.linalg.norm(raw), .95*vdc/math.sqrt(3.)
        command = raw*min(1., limit/max(norm, 1e-12))
        added = command-base
        self.clipped_steps += int(norm > limit)
        self.applied_counts[self.selected or "none"] += 1
        self.probe_energy += float(added@added)*dt
        self.probe_sum += added
        self.active_index += 1
        return tuple(command)

    def commissioning_diagnostics(self):
        result = self.probe_diagnostics()
        result.update(burst_start_s=None if self.burst_start is None else self.burst_start*self.probe_config.dt_s,
                      burst_trigger_reason=self.trigger_reason, estimated_parameter_samples=self.estimate_samples)
        return result
