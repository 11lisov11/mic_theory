"""Finite-aperture, correlated-noise ADC timing on an unchanged SVM waveform."""

import numpy as np

from control.energy_probe_design import latent_map
from models.energy_saturated_induction import predicted_history, dynamics, output_and_jacobian


APERTURE = 2e-6
BLANKING = 8e-6
JITTER_BOUND = .2e-6
COUNT = 6
FIXED = ("uniform_m30", "uniform_m15", "uniform_0", "uniform_p15", "uniform_p30", "spread", "late", "bracket")


def transitions(plan):
    edges = np.r_[0., np.cumsum(plan["dwells"])]
    indices = [j for j in range(1, len(plan["voltages"]))
               if not np.allclose(plan["voltages"][j], plan["voltages"][j-1], atol=1e-12, rtol=0.)]
    return edges[np.array(indices, dtype=int)], np.array([
        (plan["voltages"][j]-plan["voltages"][j-1])/16. for j in indices]).reshape(-1, 2)


def feasible_times(plan):
    end = float(sum(plan["dwells"]))
    edges, _ = transitions(plan)
    times = [0.]
    guard = BLANKING+APERTURE/2.+JITTER_BOUND
    for t in np.arange(5e-6, end-APERTURE/2.-JITTER_BOUND, 5e-6):
        if np.all(np.abs(t-edges) >= guard-1e-12):
            times.append(float(t))
    if len(times) <= COUNT:
        raise ValueError("too few feasible ADC positions")
    return np.array(times)


def aperture_nodes(times):
    times = np.asarray(times, dtype=float)
    widths = np.where(times == 0., 0., APERTURE)
    return np.column_stack((times-widths/(2*np.sqrt(3.)), times+widths/(2*np.sqrt(3.))))


def temporal_covariance(times, correlation_time=12e-6, white_fraction=.25):
    """Exact exponential-kernel covariance averaged over nonoverlapping apertures.

    Initial sample has zero aperture; later samples have APERTURE width. The
    white ADC variance is additional and independent between sample centroids.
    """
    t = np.asarray(times, dtype=float)
    if (t.ndim != 1 or len(t) < 1 or not np.all(np.isfinite(t)) or np.any(t < 0)
            or np.any(np.diff(t) < APERTURE-1e-12) or not np.isfinite(correlation_time)
            or correlation_time <= 0 or not np.isfinite(white_fraction) or white_fraction < 0):
        raise ValueError("ordered separated finite timestamps and valid covariance settings required")
    w = np.where(t == 0., 0., APERTURE)
    x = w/(2*correlation_time)
    factors = np.ones(len(t))
    mask = w > 0
    factors[mask] = np.sinh(x[mask])/x[mask]
    covariance = np.exp(-np.abs(t[:, None]-t[None, :])/correlation_time)*np.outer(factors, factors)
    diag = np.ones(len(t))
    diag[mask] = 2*correlation_time/w[mask]**2*(w[mask]-correlation_time*(-np.expm1(-w[mask]/correlation_time)))
    np.fill_diagonal(covariance, diag+white_fraction)
    return covariance


def settling_features(times, plan, settling_time=2e-6):
    """Nominal voltage-step signature; unknown amplitudes are nuisance priors."""
    edges, jumps = transitions(plan)
    features = np.zeros((len(times), 2))
    if len(edges):
        age = np.asarray(times)[:, None]-edges[None, :]
        positive = age >= 0
        response = np.zeros_like(age)
        response[positive] = np.exp(-age[positive]/settling_time)
        average_factor = np.sinh(APERTURE/(2*settling_time))/(APERTURE/(2*settling_time))
        features = response@jumps*average_factor
        features[np.asarray(times) == 0] = 0.
    return features


def prediction(estimated, motor, plan, times):
    nodes = aperture_nodes(times)
    original_edges = np.r_[0., np.cumsum(plan["dwells"])]
    union = np.unique(np.r_[0., nodes.ravel(), times, original_edges])
    union = union[(union >= 0.) & (union <= original_edges[-1]+1e-12)]
    # Coincident arithmetic representations of an edge must not create tiny steps.
    keep = np.r_[True, np.diff(union) > 1e-12]
    union = union[keep]
    mid = (union[:-1]+union[1:])/2.
    segment = np.minimum(np.searchsorted(original_edges[1:], mid, side="right"), len(plan["voltages"])-1)
    current, raw, states = predicted_history(estimated, plan["voltages"][segment], np.diff(union), motor, substeps=1)

    def indices(t):
        return np.array([int(np.argmin(np.abs(union-v))) for v in np.asarray(t).ravel()]).reshape(np.asarray(t).shape)

    ix = indices(nodes)
    averaged = current[ix].mean(axis=1)
    sensitivity = (raw[ix].mean(axis=1))@latent_map(estimated, motor)
    center_ix = indices(times)
    derivative = []
    for t, state in zip(times, states[center_ix]):
        j = min(int(np.searchsorted(original_edges[1:], t, side="right")), len(plan["voltages"])-1)
        _, dx, _ = output_and_jacobian(state, motor)
        derivative.append(dx@dynamics(state, plan["voltages"][j], motor))
    point_sensitivity = raw[center_ix]@latent_map(estimated, motor)
    return dict(times=times.copy(), predicted=averaged, sensitivity=sensitivity,
                point_predicted=current[center_ix], point_sensitivity=point_sensitivity,
                derivative=np.array(derivative), settling=settling_features(times, plan))


def update_design(model, spatial_covariance, selected, *, correlation_time=12e-6, naive=False):
    selected = np.array(sorted(selected), dtype=int)
    times = model["times"][selected]
    if naive:
        predicted = model["point_predicted"][selected]
        s = model["point_sensitivity"][selected]
        covariance = np.kron(np.eye(len(times))*1.25, spatial_covariance)
    else:
        predicted = model["predicted"][selected]
        s = np.zeros((len(times), 2, 11))
        s[:, :, :9] = model["sensitivity"][selected]
        s[:, 0, 9] = .03*model["settling"][selected, 0]
        s[:, 1, 10] = .03*model["settling"][selected, 1]
        covariance = np.kron(temporal_covariance(times, correlation_time), spatial_covariance)
        for j, slope in enumerate(model["derivative"][selected]):
            covariance[2*j:2*j+2, 2*j:2*j+2] += np.outer(slope, slope)*JITTER_BOUND**2/3.
    h = s.reshape(2*len(times), -1)
    whitened = np.linalg.solve(np.linalg.cholesky(covariance), h)
    gram = np.eye(h.shape[1])+whitened.T@whitened
    factor = np.linalg.cholesky(gram)
    posterior = np.linalg.solve(factor.T, np.linalg.solve(factor, np.eye(len(gram))))
    gain = posterior@h.T@np.linalg.solve(covariance, np.eye(len(covariance)))
    return dict(selected=selected, times=times, predicted=predicted, gain=gain, posterior=posterior,
                target_risk=float(np.trace(posterior[:2, :2])))


def fixed_positions(times, name):
    if name not in FIXED:
        raise ValueError("unknown fixed timing rule")
    end = 350e-6
    if name == "spread":
        target = np.linspace(.1, .985, COUNT)*end
    elif name == "late":
        target = np.linspace(.65, .985, COUNT)*end
    elif name == "bracket":
        target = np.array([5., 15., 25., 325., 335., 345.])*1e-6
    else:
        offset = dict(uniform_m30=-.3, uniform_m15=-.15, uniform_0=0., uniform_p15=.15, uniform_p30=.3)[name]
        target = (np.arange(COUNT)+.5+offset)*end/COUNT
    chosen = [0]
    for t in target:
        valid = [j for j in range(1, len(times)) if all(abs(times[j]-times[i]) >= 4e-6-1e-12 for i in chosen)]
        if not valid:
            raise ValueError("ADC budget infeasible")
        chosen.append(min(valid, key=lambda j: (abs(times[j]-t), j)))
    return sorted(chosen)


def greedy_positions(model, covariance, *, calibration_weight=0.):
    if not np.isfinite(calibration_weight) or calibration_weight < 0:
        raise ValueError("finite nonnegative calibration weight required")
    chosen = [0]
    for _ in range(COUNT):
        best = None
        for j in range(1, len(model["times"])):
            if any(abs(model["times"][j]-model["times"][i]) < 4e-6-1e-12 for i in chosen):
                continue
            scores = []
            for t in (6e-6, 24e-6):
                candidate = update_design(model, covariance, chosen+[j], correlation_time=t)
                # Hybrid objective: state accuracy plus physical/sensor calibration.
                scores.append(candidate["target_risk"]+calibration_weight*np.mean(np.diag(candidate["posterior"])[6:]))
            risk = max(scores)
            if best is None or risk < best[0]-1e-10:
                best = risk, j
        if best is None:
            raise ValueError("greedy ADC budget infeasible")
        chosen.append(best[1])
    return sorted(chosen)


def estimate(design, measured_pool):
    value = np.asarray(measured_pool, dtype=float)[design["selected"]]
    if value.shape != design["predicted"].shape or not np.all(np.isfinite(value)):
        raise ValueError("finite measured history matching selected samples required")
    return design["gain"]@(value-design["predicted"]).ravel()
