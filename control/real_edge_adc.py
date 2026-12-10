"""Ideal three-low-shunt acquisition referenced to actual gate transitions.

Two simultaneous scalar conversions per carrier; no counter-wrap transition.
Settling/noise constants are explicit assumptions, not hardware calibration.
"""
from dataclasses import dataclass
from itertools import combinations
import math
import numpy as np

PHASE = np.array([[1., 0.], [-.5, math.sqrt(3)/2], [-.5, -math.sqrt(3)/2]])
CLARKE = (2/3)*PHASE.T


@dataclass(frozen=True)
class Acquisition:
    period: float = 100e-6
    aperture: float = 2e-6
    jitter: float = .2e-6
    settling: float = 8e-6
    floor_a: float = .01
    transient_a: float = .04
    decay: float = 5e-6
    quantization: float = .002

    def __post_init__(self):
        if not all(math.isfinite(v) and v > 0 for v in self.__dict__.values()):
            raise ValueError('positive finite acquisition constants required')


def duties(voltage, vdc):
    u = np.asarray(voltage, float)
    if u.shape != (2,) or not np.all(np.isfinite(u)) or not math.isfinite(vdc) or vdc <= 0:
        raise ValueError('finite voltage2 and positive bus required')
    p = PHASE@u
    d = .5+(p-.5*(p.max()+p.min()))/vdc
    if np.any(d < -1e-12) or np.any(d > 1+1e-12):
        raise ValueError('outside linear PWM envelope')
    return np.clip(d, 0., 1.)


def edges(d, period):
    """Only real transitions: clipped 0/1 duties have no intra-cycle edges."""
    d = np.asarray(d, float)
    if d.shape != (3,) or np.any(d < 0) or np.any(d > 1):
        raise ValueError('three bounded duties required')
    return [(float(t), p) for p in range(3) if 0 < d[p] < 1
            for t in ((1-d[p])*period/2, (1+d[p])*period/2)]


def gate(d, t, period):
    d = np.asarray(d)
    e = (1-d)*period/2
    return ((d == 1) | ((d > 0) & (t >= e) & (t < period-e))).astype(float)


def adc_options(d, cycle_start, last_edges, config=Acquisition(), *, adaptive=False):
    """last_edges are absolute times of the last real edge of each phase.

    Conservative common blanking after ANY phase edge models cross-talk.
    Before a future edge only aperture/jitter containment is needed.
    """
    margin = config.aperture/2+config.jitter
    times = [margin] if not adaptive else [margin, 5e-6, 10e-6, 15e-6, 20e-6, 25e-6]
    last = np.asarray(last_edges, float)
    if last.shape != (3,) or np.any(np.isnan(last)) or np.any(last > cycle_start):
        raise ValueError('causal per-phase edge history required')
    transitions = edges(d, config.period)
    # A duty update at wrap is an actual edge only when endpoint gate changes.
    # The caller must update last_edges for such changes, including clipped duty.
    options = []
    for time_index, t in enumerate(times):
        past = [cycle_start+v for v, _ in transitions if v < t]
        previous = max([float(last.max()), *past])
        future = min([v for v, _ in transitions if v >= t], default=math.inf)
        age = cycle_start+t-previous
        if age < config.settling+margin-1e-15 or future-t < margin-1e-15:
            continue
        available = np.flatnonzero(gate(d, t, config.period) == 0)
        sigma = math.sqrt(config.floor_a**2 +
            (config.transient_a*math.exp(-(age-margin-config.settling)/config.decay))**2)
        for pair in combinations(available.tolist(), 2):
            inverse = np.linalg.inv(PHASE[list(pair)])
            r = (sigma**2+config.quantization**2/12)*(inverse@inverse.T)
            options.append(dict(time=float(t), time_index=time_index, pair=pair, inverse=inverse,
                                sigma=sigma, covariance=r, past_age=float(age)))
    return options


def update_wrap_history(previous_d, current_d, cycle_start, last_edges, config=Acquisition()):
    value = np.asarray(last_edges, float).copy()
    before = gate(previous_d, np.nextafter(config.period, 0.), config.period)
    after = gate(current_d, 0., config.period)
    value[before != after] = cycle_start
    return value


def finish_history(d, start, last_edges, config=Acquisition()):
    value = np.asarray(last_edges, float).copy()
    for t, phase in edges(d, config.period):
        value[phase] = start+t
    return value


def choose_option(options):
    """Canonical tie rule prevents floating-point noise changing ADC channel.

    1e-12 A² cost tolerance is far below the assumed sensor variance and
    quantization variance. Prefer earlier acquisition, then lower channel pair.
    """
    if not options:
        return None
    minimum = min(float(np.trace(z['covariance'])) for z in options)
    tied = [z for z in options if float(np.trace(z['covariance'])) <= minimum+1e-12]
    return min(tied, key=lambda z: (z['time'], z['pair']))
