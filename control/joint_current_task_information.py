"""Estimated-anchor joint task information for KNOWN-INPUT research replays.

No controller-feedback or future-observer correction is differentiated here.
This prerequisite is not a closed-loop risk model or a calibrated posterior.
"""

import math

import numpy as np

from control.leakage_adaptive_induction_ekf import augmented_derivative, motor_from_logs

DIMENSION = 14


def joint_task_history(estimated, commands, dt, nominal, *, voltage_bias=(0., 0.), current_offset=(0., 0.)):
    x = np.asarray(estimated, dtype=float).copy()
    u = np.asarray(commands, dtype=float)
    bias, offset = (np.asarray(v, dtype=float) for v in (voltage_bias, current_offset))
    if (x.shape != (10,) or not np.all(np.isfinite(x)) or u.ndim != 2 or u.shape[1:] != (2,)
            or not len(u) or not np.all(np.isfinite(u)) or not math.isfinite(dt) or dt <= 0
            or any(v.shape != (2,) or not np.all(np.isfinite(v)) for v in (bias, offset))):
        raise ValueError("finite estimated10, nonempty voltages, two-axis offsets and positive dt required")
    tangent = np.column_stack((np.eye(10), np.zeros((10, 4))))
    states, tangents, currents, measured = [], [], [], []
    def stage(state, derivative, voltage):
        f, jac = augmented_derivative(state, voltage, nominal)
        derivative_out = jac@derivative
        derivative_out[:2, 10:12] += np.eye(2)/motor_from_logs(nominal, state[6:]).leakage
        return f, derivative_out
    # Keep the speed/flux/load rows that the frozen parameter-only helper omits.
    for command in u:
        voltage = command+bias
        k1, d1 = stage(x, tangent, voltage)
        k2, d2 = stage(x+.5*dt*k1, tangent+.5*dt*d1, voltage)
        k3, d3 = stage(x+.5*dt*k2, tangent+.5*dt*d2, voltage)
        k4, d4 = stage(x+dt*k3, tangent+dt*d3, voltage)
        x += dt*(k1+2*k2+2*k3+k4)/6
        tangent += dt*(d1+2*d2+2*d3+d4)/6
        if not np.all(np.isfinite(x)) or not np.all(np.isfinite(tangent)):
            raise FloatingPointError("estimated joint known-input replay diverged")
        measurement = tangent[:2].copy()
        measurement[:, 12:14] += np.eye(2)
        states.append(x.copy())
        tangents.append(tangent.copy())
        currents.append(x[:2].copy()+offset)
        measured.append(measurement)
    return dict(states=np.asarray(states), state_sensitivity=np.asarray(tangents),
        currents=np.asarray(currents), measurement_sensitivity=np.asarray(measured))


def joint_posterior(sensitivity, covariance, prior, *, accepted=None):
    """Gaussian linearized batch proxy including finite state AND nuisance priors."""
    s, r, p = (np.asarray(v, dtype=float) for v in (sensitivity, covariance, prior))
    if s.ndim != 3 or s.shape[1:] != (2, DIMENSION) or not np.all(np.isfinite(s)):
        raise ValueError("finite(N,2,14) current sensitivities required")
    if (r.shape != (2, 2) or p.shape != (DIMENSION, DIMENSION)
            or not np.all(np.isfinite(r)) or not np.all(np.isfinite(p))
            or not np.allclose(r, r.T) or not np.allclose(p, p.T)):
        raise ValueError("finite symmetric covariance/prior required")
    try:
        measurement_factor = np.linalg.cholesky(r)
        prior_factor = np.linalg.cholesky(p)
    except np.linalg.LinAlgError as error:
        raise ValueError("positive definite measurement covariance and finite prior required") from error
    mask = np.ones(len(s), dtype=bool) if accepted is None else np.asarray(accepted)
    if mask.shape != (len(s),) or mask.dtype != np.bool_:
        raise ValueError("one strict boolean received-sample flag per step required")
    if not np.any(mask):
        return dict(posterior=p.copy(), accepted_samples=0, normalized_information_eigenvalues=np.zeros(DIMENSION))
    whitened = np.einsum("ij,njk->nik", np.linalg.solve(measurement_factor, np.eye(2)), s[mask])
    design = (whitened@prior_factor).reshape(-1, DIMENSION)
    if not np.all(np.isfinite(design)):
        raise FloatingPointError("nonfinite normalized joint information")
    # Full right basis also preserves unobserved directions for short windows.
    _, singular, vt = np.linalg.svd(design, full_matrices=len(design) < DIMENSION)
    information_eigenvalues = np.r_[singular**2, np.zeros(DIMENSION-len(singular))]
    if not np.all(np.isfinite(information_eigenvalues)):
        raise FloatingPointError("joint information exceeds finite representation")
    normalized = (vt.T/(1.+information_eigenvalues))@vt
    posterior = prior_factor@normalized@prior_factor.T
    posterior = .5*(posterior+posterior.T)
    return dict(posterior=posterior, accepted_samples=int(mask.sum()),
        normalized_information_eigenvalues=np.sort(information_eigenvalues))


def speed_flux_task(history, *, speed_scale=1., flux_scale=.02):
    """Normalized speed/flux-magnitude derivatives for an EXOGENOUS input task."""
    if any(not math.isfinite(v) or v <= 0 for v in (speed_scale, flux_scale)):
        raise ValueError("positive finite task normalization required")
    states, sensitivity = (np.asarray(history[k], dtype=float) for k in ("states", "state_sensitivity"))
    if (states.ndim != 2 or states.shape[1:] != (10,) or not len(states)
            or sensitivity.shape != (len(states), 10, DIMENSION)
            or not np.all(np.isfinite(states)) or not np.all(np.isfinite(sensitivity))):
        raise ValueError("finite matching ten-state and fourteen-tangent histories required")
    flux = np.linalg.norm(states[:, 2:4], axis=1)
    if np.any(flux < 1e-8):
        raise ValueError("flux magnitude is not differentiable at zero: do not invent confidence")
    mapping = np.stack((sensitivity[:, 4, :]/speed_scale,
        np.einsum("ni,nij->nj", states[:, 2:4]/flux[:, None], sensitivity[:, 2:4, :])/flux_scale), axis=1)
    return mapping


def task_variance(mapping, posterior):
    h, p = (np.asarray(v, dtype=float) for v in (mapping, posterior))
    if (h.ndim != 3 or h.shape[1:] != (2, DIMENSION) or not len(h) or not np.all(np.isfinite(h))
            or p.shape != (DIMENSION, DIMENSION) or not np.all(np.isfinite(p))
            or not np.allclose(p, p.T)):
        raise ValueError("finite nonempty two-task maps and symmetric joint posterior required")
    eigenvalues = np.linalg.eigvalsh(p)
    if eigenvalues.min() < -1e-10*max(1., float(np.linalg.norm(p, 2))):
        raise ValueError("joint posterior must be positive semidefinite")
    values = np.einsum("nij,jk,nik->ni", h, p, h)
    if np.any(values < -1e-8*max(1., float(np.abs(values).max()))):
        raise ValueError("negative task variance")
    values = np.maximum(values, 0.)
    return dict(speed_normalized_variance=float(np.mean(values[:, 0])),
        flux_normalized_variance=float(np.mean(values[:, 1])), total=float(np.mean(values.sum(axis=1))))
