"""Model-conditional voltage projection, not an actual-current safety guarantee."""

from dataclasses import dataclass
import math

import numpy as np
from scipy.linalg import expm
from scipy.optimize import minimize

from control.current_only_induction_ekf import derivative_and_jacobian


@dataclass(frozen=True)
class VoltageProjection:
    command: tuple[float, float]
    predicted_current: tuple[float, float]
    feasible: bool
    limited: bool
    solver_success: bool
    iterations: int


def current_voltage_map(estimated, motor, dt):
    """Exact frozen-speed electrical ZOH map with estimated converter drop."""
    x = np.asarray(estimated, dtype=float)
    if x.shape != (6,) or not np.all(np.isfinite(x)) or not math.isfinite(dt) or dt <= 0:
        raise ValueError("finite estimated state6 and positive interval required")
    _, jac = derivative_and_jacobian(x, np.zeros(2), motor)
    augmented = np.zeros((6, 6))
    augmented[:4, :4] = jac[:4, :4]
    augmented[:2, 4:] = np.eye(2)/motor.leakage
    transition = expm(augmented*dt)
    m = transition[:2, 4:]
    c = transition[:2, :4]@x[:4]
    norm = np.linalg.norm(x[:2])
    drop = np.zeros(2) if norm < 1e-12 else (1.+.05*norm)*x[:2]/norm
    return c-m@drop, m


def project_voltage(request, estimated, motor, *, dt, vdc, predicted_current_limit=1.25):
    requested = np.asarray(request, dtype=float)
    if requested.shape != (2,) or not np.all(np.isfinite(requested)):
        raise ValueError("finite requested voltage2 required")
    if any(not math.isfinite(v) or v <= 0 for v in (vdc, predicted_current_limit)):
        raise ValueError("positive bus voltage and current prediction budget required")
    c, m = current_voltage_map(estimated, motor, dt)
    voltage_limit = .95*vdc/math.sqrt(3.)
    def feasible(command):
        return bool(np.linalg.norm(c+m@command) <= predicted_current_limit+1e-7 and
                    np.linalg.norm(command) <= voltage_limit+1e-7)
    if feasible(requested):
        return VoltageProjection(tuple(requested), tuple(c+m@requested), True, False, True, 0)
    constraints = [dict(type="ineq", fun=lambda u: predicted_current_limit**2-float((c+m@u)@(c+m@u)),
                        jac=lambda u: -2*m.T@(c+m@u)),
                   dict(type="ineq", fun=lambda u: voltage_limit**2-float(u@u), jac=lambda u: -2*u)]
    current = c+m@requested
    projected = current*min(1., predicted_current_limit/max(np.linalg.norm(current), 1e-12))
    start = np.linalg.solve(m, projected-c)
    start *= min(1., voltage_limit/max(np.linalg.norm(start), 1e-12))
    solution = minimize(lambda u: .5*float((u-requested)@(u-requested)), start,
        jac=lambda u: u-requested, constraints=constraints, method="SLSQP",
        options=dict(maxiter=60, ftol=1e-10))
    command = np.asarray(solution.x, dtype=float)
    good = np.all(np.isfinite(command)) and feasible(command)
    if not good:
        # An infeasible result is explicit. The bounded fallback is NOT labeled
        # safe, and a future supervisor must handle this condition separately.
        command = start
    return VoltageProjection(tuple(command), tuple(c+m@command), bool(good), True,
                             bool(solution.success), int(solution.nit))
