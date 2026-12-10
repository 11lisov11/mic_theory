"""Joint motor/sensor likelihoods and uncertainty-aware acquisition design."""

from dataclasses import replace
import math

import numpy as np

from control.energy_probe_design import flux_from_current_rotor
from control.svm_sample_timing import (
    prediction, settling_features, temporal_covariance, JITTER_BOUND, COUNT,
)
from models.energy_saturated_induction import energy_and_currents


def mixture_model(estimated, motor, plan, times, covariance):
    base = prediction(estimated, motor, plan, times)
    lm, epsilon = motor.linear.lm, motor.linear.lm*1e-4
    current = energy_and_currents(np.asarray(estimated)[:4], motor)[1][:2]
    varied_means = []
    for sign in (1., -1.):
        change = sign*epsilon
        varied = replace(motor, linear=replace(motor.linear, lm=lm+change,
                         ls=motor.linear.ls+change, lr=motor.linear.lr+change))
        anchor = np.asarray(estimated).copy()
        anchor[:2] = flux_from_current_rotor(current, anchor[2:4], varied)
        varied_means.append(prediction(anchor, varied, plan, times)["predicted"])
    lm_direction = (varied_means[0]-varied_means[1])*(.1*lm)/(2*epsilon)
    components = []
    n = len(times)
    for parameter_scale in (1., 2.):
        for decay in (2e-6, 4e-6):
            for correlation in (12e-6, 24e-6):
                s = np.zeros((n, 2, 12))
                s[:, :, :9] = base["sensitivity"]
                s[:, :, 6:9] *= parameter_scale
                settling = settling_features(times, plan, decay)
                s[:, 0, 9], s[:, 1, 10] = .03*settling[:, 0], .03*settling[:, 1]
                if parameter_scale == 2.:
                    s[:, :, 11] = lm_direction
                noise = np.kron(temporal_covariance(times, correlation), covariance)
                for j, slope in enumerate(base["derivative"]):
                    noise[2*j:2*j+2, 2*j:2*j+2] += np.outer(slope, slope)*JITTER_BOUND**2/3.
                components.append(dict(s=s.reshape(2*n, 12), noise=noise,
                                       parameter_scale=parameter_scale, decay_s=decay, correlation_s=correlation))
    return dict(times=times.copy(), predicted=base["predicted"], components=components, single_model=base)


def component_design(component, selected):
    axes = np.array([[2*j, 2*j+1] for j in selected]).ravel()
    s, noise = component["s"][axes], component["noise"][np.ix_(axes, axes)]
    marginal = noise+s@s.T
    factor = np.linalg.cholesky(marginal)
    inverse_s = np.linalg.solve(factor.T, np.linalg.solve(factor, s))
    posterior = np.eye(12)-s.T@inverse_s
    return dict(gain=inverse_s.T, posterior=(posterior+posterior.T)/2., factor=factor,
                logdet=float(2*np.log(np.diag(factor)).sum()), target_risk=float(np.trace(posterior[:2, :2])))


def design(model, selected):
    selected = sorted(selected)
    if not selected or len(selected) != len(set(selected)):
        raise ValueError("distinct nonempty sample indices required")
    return dict(selected=np.array(selected), predicted=model["predicted"][selected],
                components=[component_design(c, selected) for c in model["components"]])


def greedy(model, calibration_weight=.15):
    chosen = [0]
    for _ in range(COUNT):
        best = None
        for j in range(1, len(model["times"])):
            if any(abs(model["times"][j]-model["times"][i]) < 4e-6-1e-12 for i in chosen):
                continue
            proposal = design(model, chosen+[j])
            risk = max(c["target_risk"]+calibration_weight*np.mean(np.diag(c["posterior"])[6:])
                       for c in proposal["components"])
            if best is None or risk < best[0]-1e-10:
                best = risk, j
        if best is None:
            raise ValueError("acquisition budget infeasible")
        chosen.append(best[1])
    return sorted(chosen)


def estimate(observer, measured_pool):
    measured = np.asarray(measured_pool, dtype=float)[observer["selected"]]
    if measured.shape != observer["predicted"].shape or not np.all(np.isfinite(measured)):
        raise ValueError("finite acquired-current history required")
    residual = (measured-observer["predicted"]).ravel()
    scores, means = [], []
    for component in observer["components"]:
        whitened = np.linalg.solve(component["factor"], residual)
        scores.append(-.5*(len(residual)*math.log(2*math.pi)+component["logdet"]+float(whitened@whitened)))
        means.append(component["gain"]@residual)
    scores = np.array(scores)
    weights = np.exp(scores-scores.max())
    weights /= weights.sum()
    means = np.array(means)
    mean = weights@means
    covariance = sum(w*(c["posterior"]+np.outer(mu-mean, mu-mean))
                     for w, c, mu in zip(weights, observer["components"], means))
    return dict(mean=mean, posterior=covariance, component_weights=weights, component_means=means)


def phase_interval(observer, result):
    """Actual Gaussian-mixture quantiles, not a moment-normal approximation."""
    from scipy.optimize import brentq
    from scipy.special import ndtr
    means = result["component_means"][:, 0]
    std = np.sqrt([c["posterior"][0, 0] for c in observer["components"]])
    left, right = float(np.min(means-8*std)), float(np.max(means+8*std))
    return [float(brentq(lambda x: result["component_weights"]@ndtr((x-means)/std)-p,
                         left, right)) for p in (.025, .975)]
