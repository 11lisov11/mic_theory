"""Isolated estimated-belief preview with CURRENT-only delayed feedback.

Hypothetical physical uncertainty and observer estimates are separate objects.
This is not a deployed selector, calibrated posterior or current certificate.
"""

from dataclasses import asdict, replace
import math

import numpy as np

from control.current_basis import OCTOBER_ALPHA_BETA_MARKER_A
from control.current_only_induction_ekf import rk4_transition
from control.current_only_speed_foc import SpeedFocConfig
from control.current_constrained_commissioning import CurrentConstrainedCommissioningFOC
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF, motor_from_logs
from control.timestamped_current_observer import TimestampedCurrentObserver
from control.two_timescale_commissioning import FluxExcitation


def estimated_snapshot(controller, *, speed_reference, vdc, time_s, delay_steps):
    """Capture only current-derived estimates and known controller memory."""
    obs = controller.live_observer
    return dict(estimated=obs.x.tolist(), covariance=obs.p.tolist(), measurement_covariance=obs.r.tolist(),
        process_density=obs.q_spectral.tolist(), nominal=asdict(obs.nominal),
        config=asdict(replace(controller.config, flux_reference=controller.base_flux_reference)),
        current_integral=controller.current_integral.tolist(), speed_integral=float(controller.speed_integral),
        speed_reference=float(speed_reference), vdc=float(vdc), time_s=float(time_s),
        prediction_limit=float(controller.prediction_limit), delay_steps=delay_steps)


def _drop(current):
    norm = float(np.linalg.norm(current))
    return np.zeros(2) if norm < 1e-12 else (1.+.05*norm)*current/norm


def preview(snapshot, *, frequency_hz, perturbation=None, noise=None, received=None, steps=1000):
    """Drive a hypothetical model using ONLY the current-only observer's estimate.

    Initial posterior is already corrected. Zero-delay sample0 is not reused.
    For delayed sensing, pre-horizon pending currents are unavailable and omitted.
    All future samples are generated at their original indices and replayed once.
    """
    from control.current_only_induction_ekf import ObserverMotor
    if frequency_hz not in (10, 40, 80) or type(steps) is not int or not 1 <= steps <= 1000:
        raise ValueError("registered frequency and bounded100us horizon required")
    x = np.asarray(snapshot["estimated"], dtype=float).copy()
    p, r, q = (np.asarray(snapshot[k], dtype=float).copy() for k in ("covariance", "measurement_covariance", "process_density"))
    delta = np.zeros(14) if perturbation is None else np.asarray(perturbation, dtype=float).copy()
    n = np.zeros((steps, 2)) if noise is None else np.asarray(noise, dtype=float)
    mask = np.ones(steps, dtype=bool) if received is None else np.asarray(received)
    delay = snapshot["delay_steps"]
    if (x.shape != (10,) or p.shape != (10, 10) or r.shape != (2, 2) or q.shape != (10,)
            or delta.shape != (14,) or n.shape != (steps, 2) or mask.shape != (steps,) or mask.dtype != np.bool_
            or type(delay) is not int or not 0 <= delay <= 3
            or any(not np.all(np.isfinite(v)) for v in (x, p, r, q, delta, n))
            or np.any(q < 0) or not np.allclose(p, p.T) or np.linalg.eigvalsh(p).min() < -1e-10):
        raise ValueError("finite current-only snapshot,14perturbations,noise and Boolean received mask required")
    time_s, dt = snapshot["time_s"], .0001
    if not math.isfinite(time_s) or not np.isclose(time_s/dt, round(time_s/dt), rtol=0., atol=1e-7):
        raise ValueError("snapshot on100us grid required")
    nominal = ObserverMotor(**snapshot["nominal"])
    obs = LeakageAdaptiveInductionEKF(nominal, r)
    obs.x, obs.p, obs.q_spectral = x.copy(), p.copy(), q.copy()
    replay = TimestampedCurrentObserver(obs, history_steps=16, robust_nis_limit=25.)
    cfg = SpeedFocConfig(**snapshot["config"])
    controller = CurrentConstrainedCommissioningFOC(obs.controller_motor(), cfg, observer=obs,
        forecast_observer=None, profile="none", projection_enabled=True, prediction_limit=snapshot["prediction_limit"],
        flux_excitation=FluxExcitation(frequency_hz=frequency_hz, start_s=time_s, end_s=time_s+.1))
    controller.current_integral = np.asarray(snapshot["current_integral"], dtype=float).copy()
    controller.speed_integral = float(snapshot["speed_integral"])
    if (controller.current_integral.shape != (2,) or not np.all(np.isfinite(controller.current_integral))
            or not math.isfinite(controller.speed_integral) or not math.isfinite(snapshot["speed_reference"])
            or not math.isfinite(snapshot["vdc"]) or snapshot["vdc"] <= 0):
        raise ValueError("finite known PI memory/reference and positive bus required")
    physical = x[:6].copy()+delta[:6]
    hypothesis_motor = motor_from_logs(nominal, x[6:]+delta[6:10])
    measurements, states, estimates, commands, branches, corrected_indices = [], [], [], [], [], []
    failure = None
    initial_current = float(np.linalg.norm(physical[:2]))
    try:
        for k in range(steps):
            measurements.append(physical[:2].copy()+delta[12:14]+n[k])
            sample = k-delay
            before = (controller.filter_limited, controller.speed_aw_steps, obs.bound_hits, replay.downweighted)
            if sample >= 0 and (sample > 0 or delay > 0) and mask[sample]:
                replay.correct(tuple(measurements[sample]), sample)
                corrected_indices.append(sample)
            # The hypothetical speed/flux/motor is NEVER an argument to policy.
            controller.motor = obs.controller_motor()
            command = np.asarray(controller.command(obs.x[:6], speed_reference=snapshot["speed_reference"],
                vdc=snapshot["vdc"], time_s=time_s+k*dt, dt=dt))
            predicted_voltage = command-_drop(obs.x[:2])
            hypothetical_voltage = command-_drop(physical[:2])+delta[10:12]
            physical = rk4_transition(physical, hypothetical_voltage, dt, hypothesis_motor)[0]
            replay.predict(tuple(predicted_voltage), dt)
            if not np.all(np.isfinite(physical)) or np.linalg.norm(physical[:2]) > 20.:
                raise FloatingPointError("hypothetical preview numerical guard, not a control current threshold")
            states.append(physical.copy())
            estimates.append(obs.x.copy())
            commands.append(command.copy())
            after = (controller.filter_limited, controller.speed_aw_steps, obs.bound_hits, replay.downweighted)
            branches.append([int(a > b) for a, b in zip(after, before)])
    except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as error:
        failure = str(error)
    states, estimates = np.asarray(states), np.asarray(estimates)
    peak = max(initial_current, float(np.max(np.linalg.norm(states[:, :2], axis=1)))) if len(states) else initial_current
    return dict(hypothetical_states=states, observer_estimates=estimates, commands=np.asarray(commands),
        branches=np.asarray(branches), failure=failure, completed_steps=len(states), corrected_indices=corrected_indices,
        hypothetical_peak_current_a=peak, hypothetical_envelope_violated=peak > OCTOBER_ALPHA_BETA_MARKER_A,
        received_samples=len(corrected_indices), replay_steps=replay.replay_steps,
        filter_calls=controller.filter_calls,
        filter_infeasible_events=controller.filter_infeasible, solver_unsuccessful_steps=controller.solver_unsuccessful,
        speed_antiwindup_steps=controller.speed_aw_steps, bound_hits=obs.bound_hits,
        flux_reference_norm_budget_wb2s=controller.flux_reference_norm_budget,
        controller_current_integral=controller.current_integral.copy(), controller_speed_integral=controller.speed_integral)


def normalized_tasks(result):
    state = result["hypothetical_states"]
    if result["failure"] is not None or not len(state):
        raise ValueError("complete healthy hypothetical task required")
    flux = np.linalg.norm(state[:, 2:4], axis=1)
    if np.any(flux < 1e-8):
        raise ValueError("zero-flux task is not differentiable")
    return np.column_stack((state[:, 4], flux/.02))


def local_task_check(snapshot, *, scales, steps=200):
    """Two central-difference scales AND exact branch checks; reject ambiguous maps."""
    std = np.asarray(scales, dtype=float)
    if std.shape != (14,) or np.any(std <= 0) or not np.all(np.isfinite(std)):
        raise ValueError("fourteen positive finite local coordinate scales required")
    baseline = preview(snapshot, frequency_hz=80, steps=steps)
    result = dict(failure=baseline["failure"], completed_steps=baseline["completed_steps"],
        coordinates=[], hypothetical_peak_current_a=baseline["hypothetical_peak_current_a"])
    if baseline["failure"] is not None:
        return result
    try:
        normalized_tasks(baseline)
        for j in range(14):
            maps, changed, failure, max_peak = [], False, None, baseline["hypothetical_peak_current_a"]
            for epsilon in (1e-4, 5e-5):
                pair = []
                for sign in (-1, 1):
                    delta = np.zeros(14)
                    delta[j] = sign*epsilon*std[j]
                    trial = preview(snapshot, frequency_hz=80, perturbation=delta, steps=steps)
                    max_peak = max(max_peak, trial["hypothetical_peak_current_a"])
                    if trial["failure"] is not None or trial["completed_steps"] != steps:
                        failure = trial["failure"] or "incomplete perturbed preview"
                        break
                    changed = changed or not np.array_equal(trial["branches"], baseline["branches"])
                    pair.append(normalized_tasks(trial))
                if failure is not None:
                    break
                maps.append((pair[1]-pair[0])/(2*epsilon))
            if failure is None:
                discrepancy = float(np.max(np.abs(maps[1]-maps[0])))
                tolerance = .005*(1.+float(np.max(np.abs(maps[1]))))
                row = dict(coordinate=j, failure=None, branch_changed=changed,
                    max_scaled_map_difference=discrepancy, convergence_tolerance=tolerance,
                    converged=discrepancy <= tolerance, local_map_usable=not changed and discrepancy <= tolerance,
                    max_hypothetical_peak_current_a=max_peak, map_norm=float(np.linalg.norm(maps[1])))
            else:
                row = dict(coordinate=j, failure=failure, branch_changed=changed,
                    max_scaled_map_difference=None, convergence_tolerance=None, converged=False,
                    local_map_usable=False, max_hypothetical_peak_current_a=max_peak, map_norm=None)
            result["coordinates"].append(row)
    except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError) as error:
        result["failure"] = str(error)
    return result
