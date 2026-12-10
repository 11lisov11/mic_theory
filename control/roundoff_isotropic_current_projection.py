"""Versioned roundoff guard; historical two-disk projection stays immutable."""

import math
import numpy as np

from control.isotropic_current_disk_projection import project_two_disks
from control.predictive_current_voltage_projection import current_voltage_map, VoltageProjection


def isotropic_magnitude_squared(gain):
    g = np.asarray(gain, dtype=float)
    if g.shape != (2, 2) or not np.all(np.isfinite(g)):
        raise ValueError('finite gain2x2 required')
    gram = g.T@g
    magnitude = float(np.trace(gram)/2)
    if not np.all(np.isfinite(gram)) or not math.isfinite(magnitude) or magnitude <= 0:
        raise ValueError('positive finite squared gain required')
    # Normalize before checking zero off-diagonals: fixed absolute atol fails
    # across gain scales. This admits roundoff, not an anisotropic ellipse.
    residual = np.linalg.norm(gram/magnitude-np.eye(2), ord=2)
    if residual > 64*np.finfo(float).eps:
        raise ValueError('isotropic gain required beyond floating-point roundoff')
    return magnitude


def project_voltage(request, estimated, motor, *, dt, vdc, predicted_current_limit=1.25):
    if any(not math.isfinite(v) or v <= 0 for v in (vdc, predicted_current_limit)):
        raise ValueError('positive bus voltage and prediction budget required')
    requested = np.asarray(request, dtype=float)
    if requested.shape != (2,) or not np.all(np.isfinite(requested)):
        raise ValueError('finite voltage vector required')
    offset, gain = current_voltage_map(estimated, motor, dt)
    magnitude = isotropic_magnitude_squared(gain)
    center = -np.linalg.solve(gain, offset)
    limit = .95*vdc/math.sqrt(3.)
    command, possible = project_two_disks(requested, center, limit,
                                         predicted_current_limit/math.sqrt(magnitude))
    predicted = offset+gain@command
    feasible = bool(possible and np.linalg.norm(predicted) <= predicted_current_limit+1e-7
                    and np.linalg.norm(command) <= limit+1e-7)
    return VoltageProjection(tuple(command), tuple(predicted), feasible,
                            bool(np.linalg.norm(command-requested) > 1e-10), feasible, 0)
