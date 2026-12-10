"""Compiled numerical kernels; checked against separate NumPy/Jacobian code."""
import math
import numpy as np
from numba import njit


@njit(cache=True)
def one_derivative(x, u, m, phase_mode, linear_mode, active, aperture):
    n = x.size
    f = np.zeros(n); a = np.zeros((n, n))
    rs = m[0]*math.exp(x[6]); rr = m[1]*math.exp(x[7])
    lm = m[4]*math.exp(x[8]); scale = math.exp(x[9])
    ls = lm+scale*(m[2]-m[4]); lr = lm+scale*(m[3]-m[4])
    kr = lm/lr; ar = rr/lr; leak = ls-lm*lm/lr
    ia, ib, pa, pb, omega = x[:5]
    da = ar*(lm*ia-pa)-m[7]*omega*pb
    db = ar*(lm*ib-pb)+m[7]*omega*pa
    phases = np.array([ia, -.5*ia+math.sqrt(3)/2*ib, -.5*ia-math.sqrt(3)/2*ib])
    signs = np.tanh(phases/.05)
    shape = np.array([-(2/3)*(signs[0]-.5*signs[1]-.5*signs[2]),
                      -(signs[1]-signs[2])/math.sqrt(3)])
    ds = np.zeros((2, 2))
    pmat = np.array([[1., 0.], [-.5, math.sqrt(3)/2], [-.5, -math.sqrt(3)/2]])
    for j in range(2):
        for k in range(2):
            for p in range(3):
                ds[j, k] -= (2/3)*pmat[p, j]*pmat[p, k]*(1-signs[p]**2)/.05
    coefficient = x[12]; resistive = m[0]*math.expm1(coefficient) if linear_mode else 0.
    ba, bb = x[10], x[11]
    if phase_mode: ba += coefficient*shape[0]; bb += coefficient*shape[1]
    if linear_mode: ba -= resistive*ia; bb -= resistive*ib
    f[0] = (u[0]+ba-rs*ia-kr*da)/leak
    f[1] = (u[1]+bb-rs*ib-kr*db)/leak
    f[2], f[3] = da, db
    tg = 1.5*m[7]*kr; cross = pa*ib-pb*ia
    f[4] = (tg*cross-x[5]-m[6]*omega)/m[5]
    a[2, 0] = a[3, 1] = ar*lm
    a[2, 2] = a[3, 3] = -ar
    a[2, 3] = -m[7]*omega; a[3, 2] = m[7]*omega
    a[2, 4] = -m[7]*pb; a[3, 4] = m[7]*pa
    for j in range(6):
        a[0, j] = -kr*a[2, j]/leak; a[1, j] = -kr*a[3, j]/leak
    a[0, 0] -= rs/leak; a[1, 1] -= rs/leak
    a[4, 0] = -tg*pb/m[5]; a[4, 1] = tg*pa/m[5]
    a[4, 2] = tg*ib/m[5]; a[4, 3] = -tg*ia/m[5]
    a[4, 4] = -m[6]/m[5]; a[4, 5] = -1/m[5]
    for j in range(4):
        drs = rs if j == 0 else 0.; drr = rr if j == 1 else 0.
        dlm = lm if j == 2 else 0.
        dls = lm if j == 2 else ls-lm if j == 3 else 0.
        dlr = lm if j == 2 else lr-lm if j == 3 else 0.
        dkr = dlm/lr-lm*dlr/(lr*lr); dar = drr/lr-rr*dlr/(lr*lr)
        dl = dls-2*kr*dlm+kr*kr*dlr
        dfa = (lm*ia-pa)*dar+ar*ia*dlm
        dfb = (lm*ib-pb)*dar+ar*ib*dlm
        a[0, 6+j] = (-ia*drs-da*dkr-kr*dfa-f[0]*dl)/leak
        a[1, 6+j] = (-ib*drs-db*dkr-kr*dfb-f[1]*dl)/leak
        a[2, 6+j] = dfa; a[3, 6+j] = dfb
        a[4, 6+j] = 1.5*m[7]*cross*dkr/m[5]
    a[0, 10] = a[1, 11] = 1/leak
    if phase_mode:
        for j in range(2):
            for k in range(2): a[j, k] += coefficient*ds[j, k]/leak
        a[0, 12] = shape[0]/leak; a[1, 12] = shape[1]/leak
    if linear_mode:
        a[0, 0] -= resistive/leak; a[1, 1] -= resistive/leak
        a[0, 12] = -m[0]*math.exp(coefficient)*ia/leak
        a[1, 12] = -m[0]*math.exp(coefficient)*ib/leak
    if n == 15 and active:
        f[13] = ia/aperture; f[14] = ib/aperture
        a[13, 0] = a[14, 1] = 1/aperture
    return f, a


@njit(cache=True)
def one_transition(x, u, dt, motor_array, phase, linear, active, aperture):
    identity = np.eye(x.size)
    k1, a1 = one_derivative(x, u, motor_array, phase, linear, active, aperture)
    k2, a2 = one_derivative(x+.5*dt*k1, u, motor_array, phase, linear, active, aperture)
    g2 = a2@(identity+.5*dt*a1)
    k3, a3 = one_derivative(x+.5*dt*k2, u, motor_array, phase, linear, active, aperture)
    g3 = a3@(identity+.5*dt*g2)
    k4, a4 = one_derivative(x+dt*k3, u, motor_array, phase, linear, active, aperture)
    g4 = a4@(identity+dt*g3)
    return (x+dt*(k1+2*k2+2*k3+k4)/6,
            identity+dt*(a1+2*g2+2*g3+g4)/6, .5*(a2+a3))


@njit(cache=True)
def fast_transition(x, u, dt, motor_array, active=False, aperture=2e-6):
    count, n = x.shape
    result = np.empty_like(x); jac = np.empty((count, n, n))
    for j in range(count):
        phase = j == 3 or j == 6; linear = j == 4 or j == 7
        result[j], jac[j], _ = one_transition(x[j], u, dt, motor_array, phase, linear, active, aperture)
    return result, jac


@njit(cache=True)
def fast_predict(x, covariance, spectral, u, dt, motor_array, active=False, aperture=2e-6):
    count, n = x.shape
    result = np.empty_like(x); posterior = np.empty_like(covariance)
    identity = np.eye(n)
    for j in range(count):
        phase = j == 3 or j == 6; linear = j == 4 or j == 7
        value, f, mid = one_transition(x[j], u, dt, motor_array, phase, linear, active, aperture)
        result[j] = value
        # PSD Simpson quadrature of propagated spectral noise. Adding Q*dt
        # only at the end misses its transport and depends on event splitting.
        b = mid*dt; b2 = b@b; b3 = b2@b; b4 = b3@b
        full = identity+b+.5*b2+b3/6+b4/24
        half = identity+.5*b+b2/8+b3/48+b4/384
        q = np.zeros(n); q[:13] = spectral[j]
        root = np.sqrt(q)
        g1 = full*root; g2 = half*root
        qd = dt/6*(g1@g1.T+4*g2@g2.T+np.diag(q))
        p = covariance[j].copy()
        p = f@p@f.T+qd
        posterior[j] = .5*(p+p.T)
    return result, posterior


@njit(cache=True)
def adaptive_predict(x, covariance, spectral, u, dt, motor_array, active=False, aperture=2e-6):
    elapsed = 0.; h = dt; accepted = rejected = 0
    value = x.copy(); p = covariance.copy()
    while elapsed < dt-1e-16:
        h = min(h, dt-elapsed)
        coarse, cp = fast_predict(value, p, spectral, u, h, motor_array, active, aperture)
        middle, mp = fast_predict(value, p, spectral, u, .5*h, motor_array, active, aperture)
        fine, fp = fast_predict(middle, mp, spectral, u, .5*h, motor_array, active, aperture)
        error = 0.
        for j in range(value.shape[0]):
            for k in range(value.shape[1]):
                error = max(error, abs(fine[j, k]-coarse[j, k])/
                    (15*(1e-9+1e-7*max(abs(fine[j, k]), abs(value[j, k])))))
                for l in range(value.shape[1]):
                    error = max(error, abs(fp[j, k, l]-cp[j, k, l])/
                        (15*(1e-10+1e-7*max(abs(fp[j, k, l]), abs(p[j, k, l])))))
        if error <= 1.:
            value = fine; p = fp; elapsed += h; accepted += 1
        else:
            rejected += 1
        if not math.isfinite(error) or (error > 1. and h < 1e-10) or accepted+rejected > 10000:
            raise ValueError('adaptive observer integration failed')
        h *= min(2., max(.2, .9*max(error, 1e-12)**(-.2)))
    return value, p
