"""Causal spectral planning from estimated post-filter current information."""

from dataclasses import dataclass, replace
import math
import time

import numpy as np

from control.current_constrained_commissioning import CurrentConstrainedCommissioningFOC, PredictionInfeasible
from control.current_only_speed_foc import CurrentOnlySpeedFOC
from control.current_only_induction_ekf import rk4_transition
from control.two_timescale_commissioning import FluxExcitation
from control.leakage_adaptive_induction_ekf import motor_from_logs
from control.four_parameter_current_information import predicted_parameter_history, conditional_parameter_information
from control.predictive_current_voltage_projection import project_voltage


FREQUENCIES = (10, 40, 80)
MODES = ("fixed0", "fixed10", "fixed40", "fixed80", "adaptive_information", "adaptive_command")


@dataclass
class BlockFluxExcitation:
    frequency_hz: int = 80
    relative_amplitude: float = .05
    start_s: float = .3
    end_s: float = 1.3
    block_start_s: float = .3

    def deviation(self, time_s):
        if not math.isfinite(time_s):
            raise ValueError("finite block time required")
        if time_s < self.start_s or time_s >= self.end_s or not self.frequency_hz:
            return 0.
        return self.relative_amplitude*math.sin(2*math.pi*self.frequency_hz*(time_s-self.block_start_s))


class _PointObserver:
    def __init__(self, estimated, nominal, covariance):
        self.x = np.asarray(estimated, dtype=float).copy()
        self.nominal = nominal
        self.r = np.asarray(covariance, dtype=float).copy()
        self.p = np.eye(10)

    def controller_motor(self):
        return motor_from_logs(self.nominal, self.x[6:])


def _drop(current):
    norm = np.linalg.norm(current)
    return np.zeros(2) if norm < 1e-12 else (1.+.05*norm)*current/norm


def command_parameter_map(controller, estimated, nominal, *, speed_reference, vdc, time_s, dt,
                          parameter_scales=(.2, .2, .2, .2), epsilon=1e-5):
    """Four-target local final-voltage derivative; no live integrator advance."""
    x, scales = np.asarray(estimated, dtype=float), np.asarray(parameter_scales, dtype=float)
    if (x.shape != (10,) or not np.all(np.isfinite(x)) or scales.shape != (4,)
            or not np.all(np.isfinite(scales)) or np.any(scales <= 0)
            or not math.isfinite(epsilon) or epsilon <= 0):
        raise ValueError("finite estimated10, four positive scales and finite difference step required")
    columns = []
    for j in range(4):
        values = []
        for sign in (-1, 1):
            logs = x[6:].copy()
            logs[j] += sign*epsilon*scales[j]
            motor = motor_from_logs(nominal, logs)
            clone = CurrentOnlySpeedFOC(motor, controller.config)
            clone.current_integral = controller.current_integral.copy()
            clone.speed_integral = controller.speed_integral
            raw = clone.command(x[:6], speed_reference=speed_reference, vdc=vdc, time_s=time_s, dt=dt)
            projection = project_voltage(raw, x[:6], motor, dt=dt, vdc=vdc,
                predicted_current_limit=controller.prediction_limit)
            if not projection.feasible:
                raise PredictionInfeasible("finite-difference final-voltage map infeasible")
            values.append(np.asarray(projection.command))
        columns.append((values[1]-values[0])/(2*epsilon))
    return np.column_stack(columns)


def forecast_candidate(controller, estimated, covariance, nominal, frequency, *, speed_reference,
                       vdc, time_s, dt=.0001, horizon_steps=1000):
    """One estimated-model block; actual/shaft state never enters this API."""
    if frequency not in FREQUENCIES or horizon_steps != 1000 or not math.isclose(dt, .0001, abs_tol=1e-15):
        raise ValueError("registered complete100ms block and10/40/80Hz frequency required")
    point = _PointObserver(estimated, nominal, covariance)
    if point.x.shape != (10,) or not np.all(np.isfinite(point.x)):
        raise ValueError("finite estimated10 required")
    motor = point.controller_motor()
    config = replace(controller.config, flux_reference=controller.base_flux_reference)
    clone = CurrentConstrainedCommissioningFOC(motor, config, observer=point, forecast_observer=None,
        profile="none", projection_enabled=True, prediction_limit=controller.prediction_limit,
        flux_excitation=FluxExcitation(frequency_hz=frequency, start_s=time_s, end_s=time_s+.1))
    clone.current_integral = controller.current_integral.copy()
    clone.speed_integral = controller.speed_integral
    commands, peak, torque_sum, torque_square, speed_square = [], 0., 0., 0., 0.
    started = time.perf_counter()
    for k in range(horizon_steps):
        t = time_s+k*dt
        # The preview holds the CURRENT commanded reference. It does not read
        # the actual future reference, disturbances, measurements or true speed.
        raw = np.asarray(clone.command(point.x[:6], speed_reference=speed_reference, vdc=vdc, time_s=t, dt=dt))
        realized = raw-_drop(point.x[:2])
        commands.append(realized)
        point.x[:6] = rk4_transition(point.x[:6], realized, dt, motor)[0]
        if not np.all(np.isfinite(point.x)):
            raise FloatingPointError("estimated spectral preview diverged")
        peak = max(peak, float(np.linalg.norm(point.x[:2])))
        torque = 1.5*motor.pole_pairs*(motor.lm/motor.lr)*(point.x[2]*point.x[1]-point.x[3]*point.x[0])
        torque_sum += torque
        torque_square += torque*torque
        speed_square += (point.x[4]-speed_reference)**2
    _, sensitivity = predicted_parameter_history(estimated, commands, dt, nominal)
    information = conditional_parameter_information(sensitivity, covariance)
    clone.config = replace(clone.config, flux_reference=controller.base_flux_reference)
    mapping = command_parameter_map(clone, point.x, nominal, speed_reference=speed_reference,
        vdc=vdc, time_s=time_s+.1, dt=dt)
    risk = float(np.trace(mapping@information["target_posterior"]@mapping.T))
    return dict(frequency_hz=frequency, failure=None, command_risk_v2=max(0., risk),
        information_score=information["posterior_trace"], weakest_information=float(information["eigenvalues"][0]),
        nuisance_rank=information["nuisance_rank"], predicted_peak_current_a=peak,
        predicted_torque_std_nm=math.sqrt(max(0., torque_square/horizon_steps-(torque_sum/horizon_steps)**2)),
        predicted_speed_rms_rad_s=math.sqrt(speed_square/horizon_steps), projected_preview_steps=clone.filter_limited,
        preview_runtime_s=time.perf_counter()-started,
        conditional_fisher=information["conditional_fisher"].tolist(), command_map=mapping.tolist())


def choose_candidate(candidates, mode):
    if mode not in ("adaptive_information", "adaptive_command"):
        raise ValueError("adaptive score mode required")
    key = "information_score" if mode == "adaptive_information" else "command_risk_v2"
    feasible = [r for r in candidates if r["failure"] is None and math.isfinite(r[key])]
    if not feasible:
        raise PredictionInfeasible("no feasible estimated spectral preview: simulated supervisor stop")
    # Exact ties prefer the strong80Hz reference, not arbitrary list order.
    return min(feasible, key=lambda r: (r[key], -r["frequency_hz"]))["frequency_hz"]


class ConditionalSpectralCommissioningFOC(CurrentConstrainedCommissioningFOC):
    def __init__(self, motor, config, *, spectral_mode, **kwargs):
        if spectral_mode not in MODES or kwargs.get("profile") != "none" or not kwargs.get("projection_enabled"):
            raise ValueError("registered mode, no fastburst and common projection required")
        kwargs["flux_excitation"] = BlockFluxExcitation()
        super().__init__(motor, config, **kwargs)
        self.spectral_mode = spectral_mode
        self.spectral_decisions = []

    def command(self, estimate, *, speed_reference, vdc, time_s, dt):
        if not math.isclose(dt, .0001, rel_tol=1e-12, abs_tol=1e-15) or not math.isfinite(time_s):
            raise ValueError("registered100us finite time required")
        step = round(time_s/dt)
        if ((self.last_step >= 0 and step != self.last_step+1) or step < 0 or abs(step*dt-time_s) > 1e-10):
            raise ValueError("consecutive grid-aligned live commands required")
        if 3000 <= step < 13000 and (step-3000) % 1000 == 0:
            candidates = []
            if self.spectral_mode.startswith("fixed"):
                selected = int(self.spectral_mode[5:])
            else:
                obs = self.live_observer
                for frequency in FREQUENCIES:
                    try:
                        row = forecast_candidate(self, obs.x.copy(), obs.r.copy(), obs.nominal, frequency,
                            speed_reference=speed_reference, vdc=vdc, time_s=time_s, dt=dt)
                    except (PredictionInfeasible, ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as error:
                        row = dict(frequency_hz=frequency, failure=str(error))
                    candidates.append(row)
                selected = choose_candidate(candidates, self.spectral_mode)
            self.flux_excitation.frequency_hz = selected
            self.flux_excitation.block_start_s = time_s
            self.spectral_decisions.append(dict(start_step=step, time_s=time_s, selected_frequency_hz=selected,
                candidates=candidates))
        if self.spectral_mode == "fixed0":
            self.flux_excitation.frequency_hz = 0
        return super().command(estimate, speed_reference=speed_reference, vdc=vdc, time_s=time_s, dt=dt)

    def spectral_diagnostics(self):
        return dict(spectral_mode=self.spectral_mode, spectral_decisions=self.spectral_decisions,
            forecast_failures=sum(r["failure"] is not None for d in self.spectral_decisions for r in d["candidates"]),
            preview_runtime_s=sum(r.get("preview_runtime_s", 0.) for d in self.spectral_decisions for r in d["candidates"]))
