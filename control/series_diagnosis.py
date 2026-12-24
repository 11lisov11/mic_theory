"""Bounded-error diagnosis of two series terms. No rotor or actuator access."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Sample:
    time: float
    current: float  # period average ia - ib, A
    cell: tuple     # sign(ia), sign(ib), constant through this period


@dataclass(frozen=True)
class Pair:
    i: int
    j: int
    dx: float
    dt: float
    tolerance: float

    @property
    def radius(self):
        return self.tolerance/abs(self.dx) if self.dx else float("inf")


def pairs(samples, error_v, drift_v_s):
    if not all(isfinite(x) and x >= 0 for x in (error_v, drift_v_s)):
        raise ValueError("nonnegative finite error bounds required")
    out = []
    for j, b in enumerate(samples):
        if (not isfinite(b.time) or not isfinite(b.current) or
                (j and b.time <= samples[j-1].time) or len(b.cell) != 2 or
                any(s not in (-1, 1) for s in b.cell)):
            raise ValueError("invalid sign cell, time or current")
        for i, a in enumerate(samples[:j]):
            if a.cell == b.cell:
                dt = b.time-a.time
                out.append(Pair(i, j, b.current-a.current, dt, 2*error_v+drift_v_s*dt))
    return out


def choose(candidates, method):
    if method == "all":
        return candidates
    key = {"time": lambda p: -p.dt, "span": lambda p: -abs(p.dx),
           "radius": lambda p: p.radius}[method]
    return [min(candidates, key=key)] if candidates else []


def interval(selected, voltage):
    """Exact projection for per-cell Lipschitz offsets when using all pairs."""
    lo, hi = -float("inf"), float("inf")
    for p in selected:
        dv = voltage[p.j]-voltage[p.i]
        if not isfinite(dv):
            raise ValueError("invalid voltage")
        if not p.dx:
            if abs(dv) > p.tolerance + 1e-12:
                return None
            continue
        center = dv/p.dx
        lo, hi = max(lo, center-p.radius), min(hi, center+p.radius)
        if lo > hi + 1e-12:
            return None
    return lo, hi


def decide(bounds, change, uncertainty=0.):
    """Only pure stator and pure inverter changes are candidates."""
    if not isfinite(change) or not isfinite(uncertainty) or change <= 0 or uncertainty < 0:
        raise ValueError("need a positive change and nonnegative uncertainty")
    if bounds is None:
        return "inconsistent"
    lo, hi = bounds
    motor = lo <= 1e-12 and hi >= -1e-12
    inverter = lo <= change + uncertainty + 1e-12 and hi >= change - uncertainty - 1e-12
    if motor and inverter:
        return "uncertain"
    if motor or inverter:
        return "motor" if motor else "inverter"
    return "inconsistent"
