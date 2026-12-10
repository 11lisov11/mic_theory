"""Exact two-disk voltage projection for the isotropic estimated electrical model."""

import math

import numpy as np

from control.predictive_current_voltage_projection import current_voltage_map, VoltageProjection


def project_two_disks(request, center, first_radius, second_radius):
    """Nearest point in B(0,r0) intersect B(center,r1); explicit infeasibility."""
    u, center = np.asarray(request, dtype=float), np.asarray(center, dtype=float)
    if (u.shape != (2,) or center.shape != (2,) or not np.all(np.isfinite(u))
            or not np.all(np.isfinite(center)) or any(not math.isfinite(v) or v <= 0
                for v in (first_radius, second_radius))):
        raise ValueError("finite vectors and positive finite disk radii required")
    r0, r1 = first_radius, second_radius
    def inside(p):
        return bool(np.linalg.norm(p) <= r0+1e-10 and np.linalg.norm(p-center) <= r1+1e-10)
    if inside(u):
        return u.copy(), True
    distance = np.linalg.norm(center)
    fallback = u*min(1., r0/max(np.linalg.norm(u), 1e-300))
    if distance > r0+r1:
        return fallback, False
    def radial(p, c, radius):
        delta = p-c
        return c+delta*min(1., radius/max(np.linalg.norm(delta), 1e-300))
    if distance+min(r0, r1) <= max(r0, r1):
        result = radial(u, np.zeros(2), r0) if r0 <= r1 else radial(u, center, r1)
        return result, inside(result)
    candidates = []
    for point in (radial(u, np.zeros(2), r0), radial(u, center, r1)):
        if inside(point):
            candidates.append(point)
    direction = center/distance
    along = (r0*r0-r1*r1+distance*distance)/(2*distance)
    height = math.sqrt(max(0., r0*r0-along*along))
    perpendicular = np.array([-direction[1], direction[0]])
    for point in (along*direction+height*perpendicular, along*direction-height*perpendicular):
        if inside(point):
            candidates.append(point)
    if not candidates:
        return fallback, False
    result = min(candidates, key=lambda p: float((p-u)@(p-u)))
    return result, True


def project_voltage(request, estimated, motor, *, dt, vdc, predicted_current_limit=1.25):
    if any(not math.isfinite(v) or v <= 0 for v in (vdc, predicted_current_limit)):
        raise ValueError("positive bus voltage and prediction budget required")
    requested = np.asarray(request, dtype=float)
    if requested.shape != (2,) or not np.all(np.isfinite(requested)):
        raise ValueError("finite voltage vector required")
    offset, gain = current_voltage_map(estimated, motor, dt)
    square_gain = gain.T@gain
    magnitude_squared = float(np.trace(square_gain)/2)
    # Orthogonal gain columns have zero dot product up to roundoff on the Gram matrix scale.
    roundoff = 32 * np.finfo(float).eps * magnitude_squared
    if magnitude_squared <= 0 or not np.allclose(square_gain, np.eye(2)*magnitude_squared, rtol=1e-10, atol=roundoff):
        raise ValueError("isotropic gain required: do not approximate an anisotropic ellipse as a disk")
    center = -np.linalg.solve(gain, offset)
    limit = .95*vdc/math.sqrt(3.)
    command, possible = project_two_disks(requested, center, limit, predicted_current_limit/math.sqrt(magnitude_squared))
    predicted = offset+gain@command
    feasible = bool(possible and np.linalg.norm(predicted) <= predicted_current_limit+1e-7
                    and np.linalg.norm(command) <= limit+1e-7)
    return VoltageProjection(tuple(command), tuple(predicted), feasible,
        bool(np.linalg.norm(command-requested) > 1e-10), feasible, 0)
