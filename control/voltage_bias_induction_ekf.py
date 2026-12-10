"""Current-only joint12 EKF with stationary alpha/beta voltage-bias states.

The constant additive-bias model and its prior are assumptions, not identified
inverter physics. This isolated estimator is not deployed firmware.
"""

import math
import numpy as np

from control.leakage_adaptive_induction_ekf import (
    LeakageAdaptiveInductionEKF, augmented_derivative, motor_from_logs,
)


def bias_derivative(state, voltage, nominal):
    x, u = np.asarray(state, dtype=float), np.asarray(voltage, dtype=float)
    if x.shape != (12,) or u.shape != (2,) or not np.all(np.isfinite(x)) or not np.all(np.isfinite(u)):
        raise ValueError('finite joint12 state and voltage2 required')
    f, a = augmented_derivative(x[:10], u+x[10:12], nominal)
    jac = np.zeros((12, 12))
    jac[:10, :10] = a
    jac[:2, 10:12] = np.eye(2)/motor_from_logs(nominal, x[6:10]).leakage
    return np.r_[f, np.zeros(2)], jac


def bias_transition(state, voltage, dt, nominal):
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError('positive finite interval required')
    x = np.asarray(state, dtype=float)
    identity = np.eye(12)
    k1, a1 = bias_derivative(x, voltage, nominal)
    k2, a2 = bias_derivative(x+.5*dt*k1, voltage, nominal)
    g2 = a2@(identity+.5*dt*a1)
    k3, a3 = bias_derivative(x+.5*dt*k2, voltage, nominal)
    g3 = a3@(identity+.5*dt*g2)
    k4, a4 = bias_derivative(x+dt*k3, voltage, nominal)
    g4 = a4@(identity+dt*g3)
    return x+dt*(k1+2*k2+2*k3+k4)/6, identity+dt*(a1+2*g2+2*g3+g4)/6


class VoltageBiasInductionEKF(LeakageAdaptiveInductionEKF):
    def __init__(self, nominal, measurement_covariance, *, bias_variance=1., **kwargs):
        if not math.isfinite(bias_variance) or bias_variance < 0:
            raise ValueError('nonnegative finite assumed bias prior required')
        super().__init__(nominal, measurement_covariance, **kwargs)
        self.bias_variance = bias_variance
        self.restore_joint10(self.x, self.p, self.q_spectral)

    def restore_joint10(self, state, covariance, process_density):
        x, p, q = (np.asarray(v, dtype=float) for v in (state, covariance, process_density))
        if (x.shape != (10,) or p.shape != (10, 10) or q.shape != (10,)
                or not all(np.all(np.isfinite(v)) for v in (x, p, q))
                or not np.allclose(p, p.T) or np.linalg.eigvalsh(p).min() < -1e-10 or np.any(q < 0)):
            raise ValueError('finite joint10 captured posterior and nonnegative Q required')
        self.x = np.r_[x, np.zeros(2)]
        self.p = np.zeros((12, 12))
        self.p[:10, :10], self.p[10:, 10:] = p, np.eye(2)*self.bias_variance
        # Constant nuisance, not a fitted process-noise hyperparameter.
        self.q_spectral = np.r_[q, np.zeros(2)]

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
        residual = np.eye(12)
        residual[:, :2] -= gain
        self.p = residual@self.p@residual.T+gain@self.r@gain.T
        self.p = .5*(self.p+self.p.T)
        self.normalized_innovation = float(self.innovation@np.linalg.solve(s, self.innovation))
        bounded = np.clip(self.x[6:10], -.7, .7)
        self.bound_hits += int(np.any(bounded != self.x[6:10]))
        self.x[6:10] = bounded
        self._check()

    def predict(self, voltage, dt):
        self.x, transition = bias_transition(self.x, voltage, dt, self.nominal)
        self.p = transition@self.p@transition.T+np.diag(self.q_spectral*dt)
        self.p = .5*(self.p+self.p.T)
        self._check()
