"""Local current information with leakage included as a target, not assumed known."""

import math

import numpy as np

from control.leakage_adaptive_induction_ekf import augmented_derivative, motor_from_logs


def predicted_parameter_history(estimated, commands, dt, nominal, *, voltage_bias=(0., 0.), current_offset=(0., 0.)):
    x, commands = np.asarray(estimated, dtype=float).copy(), np.asarray(commands, dtype=float)
    bias, offset = np.asarray(voltage_bias, dtype=float), np.asarray(current_offset, dtype=float)
    if x.shape != (10,) or not np.all(np.isfinite(x)):
        raise ValueError("finite ten-state estimated anchor required")
    if commands.ndim != 2 or commands.shape[1] != 2 or not len(commands) or not np.all(np.isfinite(commands)):
        raise ValueError("finite nonempty voltage history required")
    if any(v.shape != (2,) or not np.all(np.isfinite(v)) for v in (bias, offset)) or not math.isfinite(dt) or dt <= 0:
        raise ValueError("finite two-axis bias/offset and positive interval required")
    tangent = np.column_stack((np.eye(10), np.zeros((10, 2))))
    currents, sensitivities = [], []
    def stage(state, derivative, voltage):
        f, jac = augmented_derivative(state, voltage, nominal)
        value = jac@derivative
        value[:2, 10:12] += np.eye(2)/motor_from_logs(nominal, state[6:]).leakage
        return f, value
    for command in commands:
        voltage = command+bias
        k1, d1 = stage(x, tangent, voltage)
        k2, d2 = stage(x+.5*dt*k1, tangent+.5*dt*d1, voltage)
        k3, d3 = stage(x+.5*dt*k2, tangent+.5*dt*d2, voltage)
        k4, d4 = stage(x+dt*k3, tangent+dt*d3, voltage)
        x += dt*(k1+2*k2+2*k3+k4)/6
        tangent += dt*(d1+2*d2+2*d3+d4)/6
        if not np.all(np.isfinite(x)) or not np.all(np.isfinite(tangent)):
            raise FloatingPointError("estimated four-parameter history diverged")
        currents.append(x[:2].copy()+offset)
        sensitivities.append(np.column_stack((tangent[:2], np.eye(2))))
    return np.array(currents), np.array(sensitivities)


def conditional_parameter_information(sensitivity, covariance, *, parameter_scales=(.2, .2, .2, .2), rank_rtol=1e-10):
    s, r, scales = (np.asarray(value, dtype=float) for value in (sensitivity, covariance, parameter_scales))
    if s.ndim != 3 or s.shape[1:] != (2, 14) or not len(s) or not np.all(np.isfinite(s)):
        raise ValueError("finite(N,2,14) sensitivity required")
    if r.shape != (2, 2) or not np.all(np.isfinite(r)) or not np.allclose(r, r.T):
        raise ValueError("finite symmetric covariance required")
    if scales.shape != (4,) or np.any(scales <= 0) or not np.all(np.isfinite(scales)) or not math.isfinite(rank_rtol) or not 0 < rank_rtol < 1:
        raise ValueError("four positive scales and valid rank tolerance required")
    try:
        whitening = np.linalg.solve(np.linalg.cholesky(r), np.eye(2))
    except np.linalg.LinAlgError as error:
        raise ValueError("positive definite covariance required") from error
    white = np.einsum("ij,njk->nik", whitening, s).reshape(-1, 14)
    nuisance = white[:, [*range(6), 10, 11, 12, 13]]
    norms = np.linalg.norm(nuisance, axis=0)
    nuisance = nuisance/np.where(norms > 0., norms, 1.)
    u, singular, _ = np.linalg.svd(nuisance, full_matrices=False)
    rank = int(np.count_nonzero(singular > rank_rtol*singular[0])) if len(singular) else 0
    target = white[:, 6:10]*scales
    projected = target-u[:, :rank]@(u[:, :rank].T@target)
    if np.linalg.norm(projected) < 1e-10*max(1., np.linalg.norm(target)):
        projected[:] = 0.
    fisher = projected.T@projected
    eigenvalues = np.maximum(np.linalg.eigvalsh(fisher), 0.)
    posterior = np.linalg.solve(np.eye(4)+fisher, np.eye(4))
    return dict(conditional_fisher=fisher, eigenvalues=eigenvalues, target_posterior=posterior,
        posterior_trace=float(np.trace(posterior)), nuisance_rank=rank, rank_rtol=rank_rtol,
        nuisance_removed_fraction=1-float(np.trace(fisher))/max(float(np.sum(target*target)), 1e-30))
