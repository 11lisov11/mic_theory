"""Independent compiled scalar physical plant with local-error refinement."""
import math
import numpy as np
from numba import njit


@njit(cache=True)
def physical_derivative(x, voltage, m, errors, load, active, aperture):
    ia, ib, pa, pb, omega = x[:5]
    kr = m[4]/m[3]; ar = m[1]/m[3]; leak = m[2]-m[4]*m[4]/m[3]
    s1 = math.tanh(ia/.05)
    s2 = math.tanh((-.5*ia+math.sqrt(3)/2*ib)/.05)
    s3 = math.tanh((-.5*ia-math.sqrt(3)/2*ib)/.05)
    da = ar*(m[4]*ia-pa)-m[7]*omega*pb
    db = ar*(m[4]*ib-pb)+m[7]*omega*pa
    ua = voltage[0]+errors[0]-errors[2]*(2/3)*(s1-.5*s2-.5*s3)-errors[3]*ia
    ub = voltage[1]+errors[1]-errors[2]*(s2-s3)/math.sqrt(3)-errors[3]*ib
    torque = 1.5*m[7]*kr*(pa*ib-pb*ia)
    return np.array([(ua-m[0]*ia-kr*da)/leak, (ub-m[0]*ib-kr*db)/leak,
        da, db, (torque-load-m[6]*omega)/m[5], 0.,
        ia/aperture if active else 0., ib/aperture if active else 0.])


@njit(cache=True)
def physical_rk4(x, voltage, m, errors, load, dt, active, aperture):
    k1 = physical_derivative(x, voltage, m, errors, load, active, aperture)
    x2 = x+.5*dt*k1; k2 = physical_derivative(x2, voltage, m, errors, load, active, aperture)
    x3 = x+.5*dt*k2; k3 = physical_derivative(x3, voltage, m, errors, load, active, aperture)
    x4 = x+dt*k3; k4 = physical_derivative(x4, voltage, m, errors, load, active, aperture)
    result = x+dt*(k1+2*k2+2*k3+k4)/6
    peak = 0.; values = np.zeros(4)
    stages = (x, x2, x3, x4, result)
    for j in range(5):
        z = stages[j][0]**2+stages[j][1]**2
        peak = max(peak, math.sqrt(z))
        if j < 4: values[j] = z
    copper = 1.5*m[0]*dt*(values[0]+2*values[1]+2*values[2]+values[3])/6
    return result, peak, copper


@njit(cache=True)
def physical_advance(x, voltage, m, errors, load, dt, active=False, aperture=2e-6):
    elapsed = 0.; h = dt; value = x.copy(); peak = copper = 0.; count = 0
    while elapsed < dt-1e-16:
        h = min(h, dt-elapsed)
        coarse, _, _ = physical_rk4(value, voltage, m, errors, load, h, active, aperture)
        middle, p1, c1 = physical_rk4(value, voltage, m, errors, load, .5*h, active, aperture)
        fine, p2, c2 = physical_rk4(middle, voltage, m, errors, load, .5*h, active, aperture)
        error = 0.
        for j in range(8):
            error = max(error, abs(fine[j]-coarse[j])/(15*(1e-11+1e-9*max(abs(fine[j]), abs(value[j])))))
        count += 1
        if error <= 1.:
            value = fine; peak = max(peak, p1, p2); copper += c1+c2; elapsed += h
        if not math.isfinite(error) or (error > 1. and h < 1e-10) or count > 10000:
            raise ValueError('adaptive physical integration failed')
        h *= min(2., max(.2, .9*max(error, 1e-12)**(-.2)))
    return value, peak, copper
