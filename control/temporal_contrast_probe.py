"""Controlled-phase sensing prerequisite, NOT an induction-motor/PWM controller."""

import numpy as np

T = .5
BASE_OMEGA = 2*np.pi*4.
AMPLITUDE = .1
HARMONICS = np.array([1., 3., 5.])
TIMES = np.arange(1000)*T/1000


def coefficients(x, signs=(1, 1, 1)):
    if not np.isfinite(x) or x < 0 or x > 2/3 or len(signs) != 3 or any(s not in (-1, 1) for s in signs):
        raise ValueError('registered spectral weights required')
    return np.array(signs)*np.sqrt(np.maximum([x, 1.-1.5*x, .5*x], 0.))


def schedule(times, coeff):
    t, a = np.asarray(times, dtype=float), np.asarray(coeff, dtype=float)
    if (t.ndim != 1 or len(t) < 5 or not np.all(np.isfinite(t)) or np.any(np.diff(t) <= 0)
            or np.any(t < 0) or np.any(t > T) or a.shape != (3,) or not np.all(np.isfinite(a))):
        raise ValueError('causal ordered schedule times and three coefficients required')
    if not np.allclose(a, 0.) and (not np.isclose(a@a, 1., atol=1e-12)
            or not np.isclose((a*HARMONICS)@(a*HARMONICS), 9., atol=1e-12)):
        raise ValueError('equal phase-deviation and derivative-energy budgets required')
    deviation = AMPLITUDE*np.sin(2*np.pi*np.outer(t/T, HARMONICS))@a
    return BASE_OMEGA*t+deviation


def budgets(coeff):
    a = np.asarray(coeff, dtype=float)
    if a.shape != (3,) or not np.all(np.isfinite(a)):
        raise ValueError('finite three-vector required')
    return dict(phase_advance_rad=BASE_OMEGA*T,
        deviation_energy_rad2s=AMPLITUDE**2*T*.5*float(a@a),
        derivative_energy_rad2_per_s=AMPLITUDE**2*(2*np.pi/T)**2*T*.5*float((a*HARMONICS)@(a*HARMONICS)),
        peak_deviation_upper_rad=AMPLITUDE*float(np.sum(abs(a))),
        peak_rate_deviation_upper_rad_s=AMPLITUDE*(2*np.pi/T)*float(np.sum(abs(a*HARMONICS))))


def design(times, commanded_probe_phase):
    t, p = np.asarray(times, dtype=float), np.asarray(commanded_probe_phase, dtype=float)
    if t.ndim != 1 or p.shape != t.shape or len(t) < 5 or not np.all(np.isfinite(t)) or not np.all(np.isfinite(p)) or np.any(np.diff(t) <= 0):
        raise ValueError('ordered known times and commanded probe coordinate required')
    return np.column_stack((np.ones(len(t)), np.cos(2*p), np.sin(2*p),
        np.cos(BASE_OMEGA*t)*np.cos(p), np.sin(BASE_OMEGA*t)*np.cos(p)))


def whiten_time(data, noise_rho):
    if not np.isfinite(noise_rho) or abs(noise_rho) >= 1:
        raise ValueError('declared stationary AR1 covariance required')
    value = np.asarray(data, dtype=float)
    result = value.copy()
    result[1:] = (value[1:]-noise_rho*value[:-1])/np.sqrt(1.-noise_rho**2)
    return result


def geometry(times, phase, *, noise_rho=0.):
    x = whiten_time(design(times, phase), noise_rho)
    u, singular, vt = np.linalg.svd(x, full_matrices=False)
    rank = int(np.sum(singular > singular[0]*1e-10))
    condition = float(singular[0]/singular[-1]) if singular[-1] > 0 else None
    usable = rank == 5 and condition is not None and condition <= 1e6
    if not usable:
        return dict(usable=False, rank=rank, condition=condition, dc_variance_factor=None, weights=None)
    pseudo = (vt.T/singular)@u.T
    return dict(usable=True, rank=rank, condition=condition,
        dc_variance_factor=float(pseudo[0]@pseudo[0]), weights=pseudo[0])


def estimate_dc(*, times, commanded_probe_phase, measured_response, noise_rho=0.):
    y = np.asarray(measured_response, dtype=float)
    if y.shape != (len(times), 2) or not np.all(np.isfinite(y)):
        raise ValueError('finite measured two-axis response required')
    g = geometry(times, commanded_probe_phase, noise_rho=noise_rho)
    if not g['usable']:
        return dict(usable=False, rank=g['rank'], condition=g['condition'], estimate=None,
            dc_variance_factor=None, calibrated_confidence_claim=False)
    estimate = g['weights']@whiten_time(y, noise_rho)
    return dict(usable=True, rank=g['rank'], condition=g['condition'], estimate=estimate.tolist(),
        dc_variance_factor=g['dc_variance_factor'], calibrated_confidence_claim=False)


def plan():
    """Offline fixed-family minimax design; no response/label/truth inputs."""
    candidates = []
    for x in np.linspace(0., 2/3, 9):
        for s1 in (-1, 1):
            for s3 in (-1, 1):
                for s5 in (-1, 1):
                    a = coefficients(float(x), (s1, s3, s5))
                    b = budgets(a)
                    if b['peak_deviation_upper_rad'] > .18 or b['peak_rate_deviation_upper_rad_s'] > 6.:
                        continue
                    p = schedule(TIMES, a)
                    infos = [geometry(TIMES, p, noise_rho=r) for r in (0., .6)]
                    if not all(i['usable'] for i in infos):
                        continue
                    # Normalize per covariance model before minimax comparison.
                    reference = schedule(TIMES, coefficients(0.))
                    factors = [i['dc_variance_factor']/geometry(TIMES, reference, noise_rho=r)['dc_variance_factor']
                        for i, r in zip(infos, (0., .6))]
                    candidates.append(dict(coefficients=a.tolist(), score=max(factors),
                        model_variance_ratios=factors, budgets=b))
    if not candidates:
        raise ValueError('no feasible informative design')
    selected = min(candidates, key=lambda c: (c['score'], c['coefficients']))
    return dict(selected=selected, candidates=candidates, observation_inputs_used=False,
        hardware_legal_command_claim=False)
