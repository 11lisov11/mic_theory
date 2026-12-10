"""Finite assumed-belief quadrature, not posterior calibration or live control."""

import numpy as np


def latent_cubature(snapshot):
    p = np.asarray(snapshot['covariance'], dtype=float)
    if p.shape != (10, 10) or not np.all(np.isfinite(p)) or not np.allclose(p, p.T):
        raise ValueError('finite symmetric captured P10 required')
    prior = np.zeros((14, 14))
    prior[:10, :10] = (p+p.T)/2
    prior[10:12, 10:12] = np.eye(2)
    prior[12:14, 12:14] = np.eye(2)*.01**2
    factor = np.linalg.cholesky(prior)
    positive = np.sqrt(14)*factor.T
    points = np.concatenate((-positive, positive))
    weights = np.full(28, 1/28)
    if not np.allclose((points*weights[:, None]).T@points, prior, atol=1e-12, rtol=1e-10):
        raise ValueError('cubature covariance reconstruction failed')
    return dict(points=points, weights=weights, prior=prior)


def estimation_risk(result):
    if result['failure'] is not None or result['completed_steps'] != 1000:
        raise ValueError('complete healthy100ms trajectory required; failed points cannot be discarded')
    physical = result['hypothetical_states']
    estimate = result['observer_estimates']
    speed = float(np.mean((physical[:, 4]-estimate[:, 4])**2))
    flux = float(np.mean(((np.linalg.norm(physical[:, 2:4], axis=1)-
        np.linalg.norm(estimate[:, 2:4], axis=1))/.02)**2))
    return dict(speed=speed, flux=flux, total=speed+flux)


def aggregate_points(points, weights):
    weights = np.asarray(weights, dtype=float)
    if len(points) != 28 or weights.shape != (28,) or np.any(weights <= 0) or not np.isclose(weights.sum(), 1.):
        raise ValueError('all28 registered positive-weight points required')
    healthy = all(p['failure'] is None and p['completed_steps'] == 1000 for p in points)
    peak = max(p['hypothetical_peak_current_a'] for p in points)
    risk = {k: float(sum(w*p['risk'][k] for w, p in zip(weights, points))) for k in ('speed', 'flux', 'total')} if healthy else None
    return dict(risk=risk, failed_points=sum(p['failure'] is not None or p['completed_steps'] != 1000 for p in points),
        max_hypothetical_current_a=peak,
        envelope_violations=sum(p['hypothetical_envelope_violated'] for p in points),
        solver_unsuccessful_steps=sum(p['solver_unsuccessful_steps'] for p in points),
        changed_branch_points=sum(p['branch_changed'] for p in points),
        diagnostic_feasible=healthy and peak <= 1.35 and not any(p['solver_unsuccessful_steps'] for p in points))
