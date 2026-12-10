"""Local current sensitivity to estimated state and stator resistance.

This is a host diagnostic for planning excitation, not a deployed controller.
"""

import math

import numpy as np

from control.current_only_induction_ekf import derivative_and_jacobian


def rk4_sensitivity(state, derivative, voltage, dt, motor):
    """Propagate d(state)/d(initial six-state, Rs) through the RK4 stages."""
    def stage(x, d):
        f, jacobian = derivative_and_jacobian(x, voltage, motor)
        tangent = jacobian @ d
        tangent[:2, 6] -= x[:2]/motor.leakage
        return f, tangent

    k1, d1 = stage(state, derivative)
    k2, d2 = stage(state+.5*dt*k1, derivative+.5*dt*d1)
    k3, d3 = stage(state+.5*dt*k2, derivative+.5*dt*d2)
    k4, d4 = stage(state+dt*k3, derivative+dt*d3)
    return (state+dt*(k1+2*k2+2*k3+k4)/6,
            derivative+dt*(d1+2*d2+2*d3+d4)/6)


def predicted_current_sensitivity(estimated_state, planned_voltages, dt, motor):
    """Post-step current predictions and Jacobians; no measured/true future states."""
    state = np.asarray(estimated_state, dtype=float).copy()
    commands = np.asarray(planned_voltages, dtype=float)
    if state.shape != (6,) or not np.all(np.isfinite(state)):
        raise ValueError("finite six-state estimate required")
    if (commands.ndim != 2 or commands.shape[1] != 2 or len(commands) < 1
            or not np.all(np.isfinite(commands))):
        raise ValueError("finite nonempty voltage plan required")
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError("positive finite interval required")
    derivative = np.column_stack((np.eye(6), np.zeros(6)))
    currents, sensitivities = [], []
    for voltage in commands:
        state, derivative = rk4_sensitivity(state, derivative, voltage, dt, motor)
        if not np.all(np.isfinite(state)) or not np.all(np.isfinite(derivative)):
            raise FloatingPointError("local sensitivity diverged")
        currents.append(state[:2].copy())
        sensitivities.append(derivative[:2].copy())
    return np.array(currents), np.array(sensitivities)


def conditional_information(sensitivity, covariance, parameter_scales):
    """Whiten and remove five initial-state nuisance directions.

    Target columns are initial load torque and Rs. Scales give physical
    perturbation sizes in A, A, Wb, Wb, rad/s, Nm, ohm. No truth enters.
    Singular values report local linearized information, not global guarantees.
    """
    s = np.asarray(sensitivity, dtype=float)
    r = np.asarray(covariance, dtype=float)
    scales = np.asarray(parameter_scales, dtype=float)
    if s.ndim != 3 or s.shape[1:] != (2, 7) or len(s) < 1 or not np.all(np.isfinite(s)):
        raise ValueError("current sensitivity must have shape (N, 2, 7)")
    if scales.shape != (7,) or np.any(scales <= 0) or not np.all(np.isfinite(scales)):
        raise ValueError("seven positive finite physical scales required")
    if r.shape != (2, 2) or not np.all(np.isfinite(r)) or not np.allclose(r, r.T):
        raise ValueError("symmetric finite covariance required")
    try:
        whitening = np.linalg.solve(np.linalg.cholesky(r), np.eye(2))
    except np.linalg.LinAlgError as error:
        raise ValueError("positive definite covariance required") from error
    whitened = np.einsum("ij,njk->nik", whitening, s*scales).reshape(-1, 7)
    nuisance = whitened[:, :5]
    u, singular, _ = np.linalg.svd(nuisance, full_matrices=False)
    cutoff = max(nuisance.shape)*np.finfo(float).eps*singular[0] if singular.size else 0.
    rank = int(np.count_nonzero(singular > cutoff))
    targets = whitened[:, 5:7]
    projected = targets-u[:, :rank]@(u[:, :rank].T@targets)
    values = np.linalg.svd(projected, compute_uv=False)
    # Absolute numerical floor in whitened/scaled coordinates, not a tuning rule.
    values[values < 1e-10] = 0.
    gram = projected.T@projected
    denominator = math.sqrt(max(0., gram[0, 0]*gram[1, 1]))
    cosine = float(np.clip(gram[0, 1]/denominator, -1., 1.)) if denominator > 1e-20 else None
    return dict(nuisance_rank=rank, conditional_fisher=gram.tolist(),
                conditional_singular_values=values.tolist(), residual_cosine=cosine,
                smallest_singular_value=float(values[-1]),
                local_rank_two=bool(values[-1] > 1e-6))
