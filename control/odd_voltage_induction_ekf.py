"""Fixed assumed odd-voltage nuisance models using estimated current only."""

import math
import numpy as np

from control.leakage_adaptive_induction_ekf import (
    LeakageAdaptiveInductionEKF, augmented_derivative, motor_from_logs,
)

CURRENT_SCALE_A = .05


def nuisance_derivative(state, voltage, nominal, *, constant=False):
    if type(constant) is not bool:
        raise ValueError('boolean constant-family switch required')
    dimension = 14 if constant else 12
    x, u = np.asarray(state, dtype=float), np.asarray(voltage, dtype=float)
    if (x.shape != (dimension,) or u.shape != (2,)
            or not np.all(np.isfinite(x)) or not np.all(np.isfinite(u))):
        raise ValueError('finite registered state and voltage2 required')
    odd_start = 12 if constant else 10
    basis = np.tanh(x[:2]/CURRENT_SCALE_A)
    coefficient = x[odd_start:odd_start+2]
    increment = coefficient*basis
    if constant:
        increment = increment+x[10:12]
    f, a = augmented_derivative(x[:10], u+increment, nominal)
    leakage = motor_from_logs(nominal, x[6:10]).leakage
    jac = np.zeros((dimension, dimension))
    jac[:10, :10] = a
    jac[:2, :2] += np.diag(coefficient*(1-basis*basis)/(CURRENT_SCALE_A*leakage))
    jac[:2, odd_start:odd_start+2] = np.diag(basis/leakage)
    if constant:
        jac[:2, 10:12] = np.eye(2)/leakage
    return np.r_[f, np.zeros(dimension-10)], jac


def nuisance_transition(state, voltage, dt, nominal, *, constant=False):
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError('positive finite interval required')
    x = np.asarray(state, dtype=float)
    k1, a1 = nuisance_derivative(x, voltage, nominal, constant=constant)
    identity = np.eye(len(x))
    k2, a2 = nuisance_derivative(x+.5*dt*k1, voltage, nominal, constant=constant)
    g2 = a2@(identity+.5*dt*a1)
    k3, a3 = nuisance_derivative(x+.5*dt*k2, voltage, nominal, constant=constant)
    g3 = a3@(identity+.5*dt*g2)
    k4, a4 = nuisance_derivative(x+dt*k3, voltage, nominal, constant=constant)
    g4 = a4@(identity+dt*g3)
    return x+dt*(k1+2*k2+2*k3+k4)/6, identity+dt*(a1+2*g2+2*g3+g4)/6


class OddVoltageInductionEKF(LeakageAdaptiveInductionEKF):
    def __init__(self, nominal, measurement_covariance, *, constant=False,
                 odd_variance=1., constant_variance=1., **kwargs):
        if type(constant) is not bool or any(
                not math.isfinite(v) or v < 0 for v in (odd_variance, constant_variance)):
            raise ValueError('fixed family and nonnegative finite assumed priors required')
        self.constant = constant
        self.odd_variance, self.constant_variance = odd_variance, constant_variance
        super().__init__(nominal, measurement_covariance, **kwargs)
        self.restore_joint10(self.x, self.p, self.q_spectral)

    def restore_joint10(self, state, covariance, process_density):
        x, p, q = (np.asarray(v, dtype=float) for v in (state, covariance, process_density))
        if (x.shape != (10,) or p.shape != (10, 10) or q.shape != (10,)
                or not all(np.all(np.isfinite(v)) for v in (x, p, q))
                or not np.allclose(p, p.T) or np.linalg.eigvalsh(p).min() < -1e-10 or np.any(q < 0)):
            raise ValueError('finite joint10 prior and nonnegative Q required')
        variances = ([self.constant_variance]*2 if self.constant else [])+[self.odd_variance]*2
        self.x = np.r_[x.copy(), np.zeros(len(variances))]
        self.p = np.zeros((len(self.x), len(self.x)))
        self.p[:10, :10] = p
        self.p[10:, 10:] = np.diag(variances)
        self.q_spectral = np.r_[q.copy(), np.zeros(len(variances))]

    def controller_motor(self, *, confidence=False):
        logs = self.x[6:10].copy()
        if confidence:
            logs *= np.clip(1-np.diag(self.p)[6:10]/self.prior_parameter_variance, 0., 1.)
        return motor_from_logs(self.nominal, logs)

    def correct(self, current):
        y = np.asarray(current, dtype=float)
        if y.shape != (2,) or not np.all(np.isfinite(y)):
            raise ValueError('finite measured current2 required')
        self.innovation = y-self.x[:2]
        s = self.p[:2, :2]+self.r
        self.innovation_covariance = s.copy()
        gain = np.linalg.solve(s, self.p[:2, :]).T
        self.x += gain@self.innovation
        residual = np.eye(len(self.x))
        residual[:, :2] -= gain
        self.p = residual@self.p@residual.T+gain@self.r@gain.T
        self.p = .5*(self.p+self.p.T)
        self.normalized_innovation = float(self.innovation@np.linalg.solve(s, self.innovation))
        bounded = np.clip(self.x[6:10], -.7, .7)
        self.bound_hits += int(np.any(bounded != self.x[6:10]))
        self.x[6:10] = bounded
        self._check()

    def predict(self, voltage, dt):
        self.x, transition = nuisance_transition(self.x, voltage, dt, self.nominal, constant=self.constant)
        self.p = transition@self.p@transition.T+np.diag(self.q_spectral*dt)
        self.p = .5*(self.p+self.p.T)
        self._check()
