"""Equal-voltage-budget probe design from estimates; no mechanical angle input."""

import math

import numpy as np

from control.current_residual_evidence import temporal_whiten
from models.energy_saturated_induction import magnetic_quantities, predicted_history, J2
from models.two_level_inverter import TwoLevelInverterParams, alpha_beta_voltage, switch_events


LATENT_SCALES = np.array([.1, 2., .01, .01, .02, .005, 1., 2., .1])


def candidates(vdc=24.):
    """Twelve cyclic Gray-ring plans; identical dwell, RMS voltage and 8 events."""
    inverter = TwoLevelInverterParams(vdc)
    ring = [4, 6, 2, 3, 1, 5]
    result = []
    for reverse in (False, True):
        order = ring[::-1] if reverse else ring
        for shift in range(6):
            ids = [0]+order[shift:]+order[:shift]+[0]
            voltages = np.array([alpha_beta_voltage(v, inverter) for v in ids])
            dwells = np.array([25e-6]+[50e-6]*6+[25e-6])
            events = sum(switch_events(a, b) for a, b in zip(ids[:-1], ids[1:]))
            result.append(dict(name=f"{'reverse' if reverse else 'forward'}_{shift}",
                               vectors=ids, voltages=voltages, dwells=dwells, events=events))
    return result


def flux_from_current_rotor(current, rotor_flux, motor):
    """Convex two-variable solve for psi_s at given measured-current estimate."""
    current, rotor_flux = np.asarray(current, dtype=float), np.asarray(rotor_flux, dtype=float)
    if current.shape != (2,) or rotor_flux.shape != (2,) or not np.all(np.isfinite(np.r_[current, rotor_flux])):
        raise ValueError("finite two-axis current and rotor-flux estimates required")
    ps = rotor_flux.copy()
    for _ in range(20):
        _, currents, h, _ = magnetic_quantities(np.r_[ps, rotor_flux], motor)
        error = currents[:2]-current
        if np.linalg.norm(error) < 1e-10:
            return ps
        ps -= np.linalg.solve(h[:2, :2], error)
    raise FloatingPointError("current-to-flux solve did not converge")


def equilibrium_anchor(magnitude, direction, motor):
    """Synthetic zero-speed/DC equilibrium for mechanism tests, not an EKF estimate."""
    pr = magnitude*np.array([math.cos(direction), math.sin(direction)])
    ps = pr.copy()
    for _ in range(20):
        _, currents, h, _ = magnetic_quantities(np.r_[ps, pr], motor)
        if np.linalg.norm(currents[2:]) < 1e-10:
            return np.r_[ps, pr, 0., 0.]
        ps -= np.linalg.solve(h[2:, :2], currents[2:])
    raise FloatingPointError("DC-equilibrium solve did not converge")


def latent_map(estimated, motor):
    """Coordinate change conditions flux uncertainty on the initial current.

    Latents: rotor-flux phase, mechanical speed, measured-current alpha/beta,
    rotor-flux magnitude, load, Rs, Rr, saturation; unit-normal priors scaled
    by LATENT_SCALES. Flux phase is NOT mechanical shaft position.
    """
    x = np.asarray(estimated, dtype=float)
    if x.shape != (6,) or not np.all(np.isfinite(x)):
        raise ValueError("six finite estimated states required")
    _, _, h, dk = magnetic_quantities(x[:4], motor)
    transform = np.zeros((9, 9))
    pr = x[2:4]
    magnitude = np.linalg.norm(pr)
    transform[2:4, 0] = J2@pr
    transform[4, 1] = 1.
    transform[2:4, 4] = pr/magnitude if magnitude > 1e-12 else np.zeros(2)
    transform[5, 5] = 1.
    transform[6:, 6:] = np.eye(3)
    initial_current = np.zeros((2, 9))
    initial_current[:, 2:4] = np.eye(2)
    direct_parameter = np.zeros((2, 9))
    direct_parameter[:, 8] = dk[:2]
    transform[:2] = np.linalg.solve(h[:2, :2], initial_current-h[:2, 2:]@transform[2:4]-direct_parameter)
    return transform*LATENT_SCALES


def linear_update_design(predicted, sensitivity, covariance, *, rho=0.):
    """Finite-prior posterior and measured-residual-to-latent-mean map."""
    n = len(predicted)
    whitening = temporal_whiten(np.eye(2*n).reshape(n, 2, 2*n), covariance, rho).reshape(2*n, 2*n)
    g = whitening@sensitivity.reshape(2*n, 9)
    factor = np.linalg.cholesky(np.eye(9)+g.T@g)
    posterior = np.linalg.solve(factor.T, np.linalg.solve(factor, np.eye(9)))
    return dict(predicted=predicted, gain=posterior@g.T@whitening,
                posterior=posterior, target_risk=float(np.trace(posterior[:2, :2])))


def design(estimated, motor, covariance, plan):
    predicted, raw, states = predicted_history(estimated, plan["voltages"], plan["dwells"], motor)
    sensitivity = raw@latent_map(estimated, motor)
    update = linear_update_design(predicted, sensitivity, covariance)
    conservative = linear_update_design(predicted, sensitivity, covariance, rho=.6)
    update.update(name=plan["name"], robust_risk=max(update["target_risk"], conservative["target_risk"]),
                  sensitivity=sensitivity, states=states)
    return update


def select_design(designs):
    if not designs:
        raise ValueError("nonempty candidate designs required")
    best = min(d["robust_risk"] for d in designs)
    return next(d for d in designs if d["robust_risk"] <= best+1e-10)


def estimate_latents(design, measured):
    value = np.asarray(measured, dtype=float)
    if value.shape != design["predicted"].shape or not np.all(np.isfinite(value)):
        raise ValueError("finite measured-current history matching prediction required")
    return design["gain"]@(value-design["predicted"]).ravel()
