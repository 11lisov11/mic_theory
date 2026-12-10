"""Local data-only parameter information after state/sensor/voltage nuisances."""

from copy import deepcopy
import math

import numpy as np

from control.parameter_adaptive_induction_ekf import augmented_derivative, motor_from_logs


def predicted_parameter_history(estimated, commands, dt, nominal):
    """Return post-step current and 13 tangents: state6/log3/voltage2/offset2."""
    x = np.asarray(estimated, dtype=float).copy()
    commands = np.asarray(commands, dtype=float)
    if x.shape != (9,) or not np.all(np.isfinite(x)):
        raise ValueError("finite nine-state estimate required")
    if commands.ndim != 2 or commands.shape[1] != 2 or not len(commands) or not np.all(np.isfinite(commands)):
        raise ValueError("finite nonempty voltage history required")
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError("positive interval required")
    tangent = np.column_stack((np.eye(9), np.zeros((9, 2))))
    currents, sensitivities = [], []
    def stage(state, derivative, voltage):
        f, a = augmented_derivative(state, voltage, nominal)
        propagated = a@derivative
        propagated[:2, 9:11] += np.eye(2)/motor_from_logs(nominal, state[6:]).leakage
        return f, propagated
    for voltage in commands:
        k1, d1 = stage(x, tangent, voltage)
        k2, d2 = stage(x+.5*dt*k1, tangent+.5*dt*d1, voltage)
        k3, d3 = stage(x+.5*dt*k2, tangent+.5*dt*d2, voltage)
        k4, d4 = stage(x+dt*k3, tangent+dt*d3, voltage)
        x += dt*(k1+2*k2+2*k3+k4)/6
        tangent += dt*(d1+2*d2+2*d3+d4)/6
        if not np.all(np.isfinite(x)) or not np.all(np.isfinite(tangent)):
            raise FloatingPointError("parameter history diverged")
        currents.append(x[:2].copy())
        sensitivities.append(np.column_stack((tangent[:2], np.eye(2))))
    return np.array(currents), np.array(sensitivities)


def conditional_parameter_information(sensitivity, covariance, *, parameter_scales=(.2, .2, .2),
                                      sensor_offsets=True, voltage_bias=True, rank_rtol=1e-10):
    """Flat-nuisance Schur projection; identity target prior used only afterwards."""
    s, r, scales = (np.asarray(v, dtype=float) for v in (sensitivity, covariance, parameter_scales))
    if s.ndim != 3 or s.shape[1:] != (2, 13) or not len(s) or not np.all(np.isfinite(s)):
        raise ValueError("finite (N,2,13) sensitivity required")
    if scales.shape != (3,) or np.any(scales <= 0) or not np.all(np.isfinite(scales)):
        raise ValueError("three positive log-parameter scales required")
    if r.shape != (2, 2) or not np.all(np.isfinite(r)) or not np.allclose(r, r.T):
        raise ValueError("symmetric covariance required")
    if not math.isfinite(rank_rtol) or not 0 < rank_rtol < 1:
        raise ValueError("invalid rank tolerance")
    try:
        whitening = np.linalg.solve(np.linalg.cholesky(r), np.eye(2))
    except np.linalg.LinAlgError as error:
        raise ValueError("positive definite covariance required") from error
    white = np.einsum("ij,njk->nik", whitening, s).reshape(-1, 13)
    nuisance_indices = list(range(6))
    if voltage_bias:
        nuisance_indices.extend([9, 10])
    if sensor_offsets:
        nuisance_indices.extend([11, 12])
    nuisance = white[:, nuisance_indices]
    # Normalize column units before numerical rank decisions; span is unchanged.
    norms = np.linalg.norm(nuisance, axis=0)
    nuisance = nuisance/np.where(norms > 0, norms, 1.)
    u, singular, _ = np.linalg.svd(nuisance, full_matrices=False)
    rank = int(np.count_nonzero(singular > rank_rtol*singular[0])) if singular.size else 0
    target = white[:, 6:9]*scales
    projected = target-u[:, :rank]@(u[:, :rank].T@target)
    if np.linalg.norm(projected) < 1e-10*max(1., np.linalg.norm(target)):
        projected[:] = 0.
    fisher = projected.T@projected
    eigenvalues, directions = np.linalg.eigh(fisher)
    posterior = np.linalg.solve(np.eye(3)+fisher, np.eye(3))
    return dict(conditional_fisher=fisher, eigenvalues=np.maximum(eigenvalues, 0.), directions=directions,
                target_posterior=posterior, nuisance_rank=rank, rank_rtol=rank_rtol,
                target_raw_information=target.T@target,
                nuisance_removed_fraction=1-float(np.trace(fisher))/max(float(np.sum(target**2)), 1e-30))


def controller_parameter_map(controller, estimated, nominal, *, speed_reference, vdc, time_s, dt,
                             parameter_scales=(.2, .2, .2), epsilon=1e-5):
    """Local voltage-command derivative; never advance the live controller state."""
    x, scales = np.asarray(estimated, dtype=float), np.asarray(parameter_scales, dtype=float)
    if x.shape != (9,) or not np.all(np.isfinite(x)) or scales.shape != (3,) or np.any(scales <= 0) or not np.all(np.isfinite(scales)):
        raise ValueError("finite estimate and positive scales required")
    if not math.isfinite(epsilon) or epsilon <= 0:
        raise ValueError("positive difference step required")
    columns = []
    for j in range(3):
        values = []
        for sign in (-1, 1):
            logs = x[6:].copy()
            logs[j] += sign*epsilon*scales[j]
            trial = deepcopy(controller)
            trial.motor = motor_from_logs(nominal, logs)
            values.append(np.array(trial.command(x[:6], speed_reference=speed_reference,
                vdc=vdc, time_s=time_s, dt=dt)))
        columns.append((values[1]-values[0])/(2*epsilon))
    return np.column_stack(columns)


def command_uncertainty(information, command_map):
    """Voltage variance proxy under unit parameter prior, not drive error proof."""
    g = np.asarray(command_map, dtype=float)
    if g.shape != (2, 3) or not np.all(np.isfinite(g)):
        raise ValueError("finite (2,3) command map required")
    before = float(np.sum(g*g))
    after = float(np.trace(g@information["target_posterior"]@g.T))
    return dict(prior_command_variance_v2=before, conditional_command_variance_v2=after,
                information_reduction_fraction=1-after/max(before, 1e-30))
