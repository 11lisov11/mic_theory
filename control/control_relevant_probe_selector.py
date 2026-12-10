"""Estimated-state, equal-energy probe selection for an averaged-voltage drive."""

from dataclasses import dataclass
import math

import numpy as np

from control.control_relevant_parameter_information import (
    conditional_parameter_information, controller_parameter_map, command_uncertainty,
)
from control.current_only_speed_foc import CurrentOnlySpeedFOC
from control.parameter_adaptive_induction_ekf import augmented_derivative, motor_from_logs


WORDS = {
    "d_axis": np.array([[1., 0.], [-1., 0.], [1., 0.], [-1., 0.]]),
    "q_axis": np.array([[0., 1.], [0., -1.], [0., 1.], [0., -1.]]),
    "paired": np.array([[1., 0.], [-1., 0.], [0., 1.], [0., -1.]]),
    "cyclic": np.array([[1., 0.], [0., 1.], [-1., 0.], [0., -1.]]),
}


@dataclass(frozen=True)
class ProbeConfig:
    dt_s: float = .0001
    horizon_steps: int = 200
    amplitude_v: float = 4.
    predicted_current_limit_a: float = 2.6
    mean_torque_difference_nm: float = .005
    rms_torque_difference_nm: float = .03

    def __post_init__(self):
        if (not isinstance(self.horizon_steps, int) or isinstance(self.horizon_steps, bool)
                or self.horizon_steps < 12 or self.horizon_steps % 4):
            raise ValueError("at least twelve intervals, multiple of four required")
        for value in (self.dt_s, self.amplitude_v, self.predicted_current_limit_a,
                      self.mean_torque_difference_nm, self.rms_torque_difference_nm):
            if not math.isfinite(value) or value <= 0:
                raise ValueError("positive finite probe settings required")


def rotate_word(name, theta, amplitude):
    if name not in WORDS or not math.isfinite(theta) or not math.isfinite(amplitude) or amplitude < 0:
        raise ValueError("known word, finite angle and nonnegative amplitude required")
    c, s = math.cos(theta), math.sin(theta)
    return amplitude*WORDS[name]@np.array([[c, s], [-s, c]])


def snapshot_foc(controller):
    """A plain FOC clone: no probe selector, observer object or future measurements."""
    result = CurrentOnlySpeedFOC(controller.motor, controller.config)
    result.current_integral = controller.current_integral.copy()
    result.speed_integral = controller.speed_integral
    return result


def _step(x, voltage, dt, nominal, tangent=None):
    def stage(state, derivative):
        f, a = augmented_derivative(state, voltage, nominal)
        if derivative is None:
            return f, None
        propagated = a@derivative
        propagated[:2, 9:11] += np.eye(2)/motor_from_logs(nominal, state[6:]).leakage
        return f, propagated
    k1, d1 = stage(x, tangent)
    k2, d2 = stage(x+.5*dt*k1, None if tangent is None else tangent+.5*dt*d1)
    k3, d3 = stage(x+.5*dt*k2, None if tangent is None else tangent+.5*dt*d2)
    k4, d4 = stage(x+dt*k3, None if tangent is None else tangent+dt*d3)
    state = x+dt*(k1+2*k2+2*k3+k4)/6
    derivative = None if tangent is None else tangent+dt*(d1+2*d2+2*d3+d4)/6
    if not np.all(np.isfinite(state)) or (derivative is not None and not np.all(np.isfinite(derivative))):
        raise FloatingPointError("estimated probe forecast diverged")
    return state, derivative


def predict_probe_path(estimated, commands, dt, nominal, *, information=True):
    """Full-state companion to the frozen current-only tangent history helper."""
    x, commands = np.asarray(estimated, dtype=float).copy(), np.asarray(commands, dtype=float)
    if x.shape != (9,) or not np.all(np.isfinite(x)):
        raise ValueError("finite nine-state estimate required")
    if commands.ndim != 2 or commands.shape[1] != 2 or not len(commands) or not np.all(np.isfinite(commands)):
        raise ValueError("finite voltage sequence required")
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError("positive interval required")
    tangent = np.column_stack((np.eye(9), np.zeros((9, 2)))) if information else None
    states, sensitivities = [], []
    for voltage in commands:
        x, tangent = _step(x, voltage, dt, nominal, tangent)
        states.append(x.copy())
        if information:
            sensitivities.append(np.column_stack((tangent[:2], np.eye(2))))
    return np.array(states), np.array(sensitivities) if information else None


def torque_history(states, nominal):
    motor = motor_from_logs(nominal, states[0, 6:])
    return 1.5*motor.pole_pairs*(motor.lm/motor.lr)*(states[:, 2]*states[:, 1]-states[:, 3]*states[:, 0])


def forecast_base(controller, estimated, nominal, config, *, speed_reference, vdc, time_s):
    trial = snapshot_foc(controller)
    x = np.asarray(estimated, dtype=float).copy()
    commands, states = [], [x.copy()]
    for k in range(config.horizon_steps):
        command = np.array(trial.command(x[:6], speed_reference=speed_reference, vdc=vdc,
                                        time_s=time_s+k*config.dt_s, dt=config.dt_s))
        norm = np.linalg.norm(x[:2])
        voltage = command if norm < 1e-12 else command-(1.+.05*norm)*x[:2]/norm
        x, _ = _step(x, voltage, config.dt_s, nominal)
        commands.append(voltage)
        states.append(x.copy())
    return np.array(commands), np.array(states)


def evaluate_probes(controller, estimated, nominal, covariance, config, *, speed_reference,
                    vdc, time_s, names=None, information=True):
    """Conditional local ranking; future reference is held, not read from the plant."""
    names = list(WORDS) if names is None else list(names)
    if not names or any(name not in WORDS for name in names) or len(set(names)) != len(names):
        raise ValueError("nonempty unique probe names required")
    base, baseline = forecast_base(controller, estimated, nominal, config,
                                   speed_reference=speed_reference, vdc=vdc, time_s=time_s)
    g = controller_parameter_map(snapshot_foc(controller), estimated, nominal,
        speed_reference=speed_reference, vdc=vdc, time_s=time_s, dt=config.dt_s) if information else None
    baseline_torque = torque_history(baseline[1:], nominal)
    rows = []
    for name in names:
        added = np.concatenate([rotate_word(name, math.atan2(baseline[k, 3], baseline[k, 2]), config.amplitude_v)
                                for k in range(0, config.horizon_steps, 4)])
        voltage = base+added
        states, sensitivity = predict_probe_path(estimated, voltage, config.dt_s, nominal, information=information)
        difference = torque_history(states, nominal)-baseline_torque
        peak = float(np.linalg.norm(states[:, :2], axis=1).max())
        mean_difference = float(np.mean(difference))
        rms_difference = float(np.sqrt(np.mean(difference*difference)))
        voltage_peak = float(np.linalg.norm(voltage, axis=1).max())
        feasible = (peak <= config.predicted_current_limit_a and
            abs(mean_difference) <= config.mean_torque_difference_nm and
            rms_difference <= config.rms_torque_difference_nm and voltage_peak <= .95*vdc/math.sqrt(3))
        variance = None
        if information:
            info = conditional_parameter_information(sensitivity, covariance)
            variance = command_uncertainty(info, g)["conditional_command_variance_v2"]
        rows.append(dict(word=name, feasible=bool(feasible), command_variance_v2=variance,
            predicted_peak_a=peak, predicted_voltage_peak_v=voltage_peak,
            predicted_mean_torque_difference_nm=mean_difference,
            predicted_rms_torque_difference_nm=rms_difference,
            probe_voltage_energy_v2s=float(np.sum(added*added)*config.dt_s),
            probe_voltage_sum_v=added.sum(axis=0).tolist()))
    return rows


class ControlRelevantProbeFOC(CurrentOnlySpeedFOC):
    def __init__(self, motor, config, *, observer, mode, probe_config=None):
        super().__init__(motor, config)
        if mode not in ("none", "adaptive", *WORDS):
            raise ValueError("unknown probe mode")
        self.observer, self.mode = observer, mode
        self.probe_config = probe_config or ProbeConfig()
        self.active_index = 0
        self.selected = None
        self.block = np.zeros((4, 2))
        self.decisions = []
        self.applied_counts = {name: 0 for name in ("none", *WORDS)}
        self.probe_energy = 0.
        self.probe_sum = np.zeros(2)
        self.clipped_steps = 0
        self.forecast_steps = 0

    def command(self, estimate, *, speed_reference, vdc, time_s, dt):
        cfg = self.probe_config
        if not math.isclose(dt, cfg.dt_s, rel_tol=1e-12, abs_tol=1e-15):
            raise ValueError("probe controller requires the declared fixed interval")
        enabled = self.mode != "none" and time_s >= self.config.preflux_s
        if enabled and self.active_index % cfg.horizon_steps == 0:
            names = None if self.mode == "adaptive" else [self.mode]
            rows = evaluate_probes(self, self.observer.x.copy(), self.observer.nominal,
                self.observer.r.copy(), cfg, speed_reference=speed_reference, vdc=vdc,
                time_s=time_s, names=names, information=self.mode == "adaptive")
            self.forecast_steps += cfg.horizon_steps*(1+len(rows))
            feasible = [r for r in rows if r["feasible"]]
            self.selected = (min(feasible, key=lambda r: r["command_variance_v2"])["word"]
                             if feasible and self.mode == "adaptive" else
                             feasible[0]["word"] if feasible else None)
            self.decisions.append(dict(time_s=time_s, selected=self.selected, candidates=rows))
        base = np.array(super().command(estimate, speed_reference=speed_reference,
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

    def probe_diagnostics(self):
        return dict(probe_voltage_energy_v2s=self.probe_energy,
            probe_voltage_sum_v=self.probe_sum.tolist(), probe_clipped_steps=self.clipped_steps,
            probe_applied_steps=self.applied_counts, probe_decisions=self.decisions,
            probe_forecast_steps=self.forecast_steps)
