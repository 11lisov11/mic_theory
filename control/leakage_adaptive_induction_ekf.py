"""Isolated joint EKF with a common positive stator/rotor leakage scale."""

from dataclasses import replace
import math

import numpy as np

from control.current_only_induction_ekf import derivative_and_jacobian
from control.parameter_adaptive_induction_ekf import ParameterAdaptiveInductionEKF


def motor_from_logs(nominal, logs):
    logs = np.asarray(logs, dtype=float)
    if logs.shape != (4,) or not np.all(np.isfinite(logs)):
        raise ValueError("finite logRs/Rr/Lm/leakage required")
    if nominal.ls <= nominal.lm or nominal.lr <= nominal.lm:
        raise ValueError("positive nominal leakage inductances required")
    rs, rr, lm, scale = np.r_[nominal.rs, nominal.rr, nominal.lm, 1.]*np.exp(logs)
    return replace(nominal, rs=float(rs), rr=float(rr), lm=float(lm),
        ls=float(lm+scale*(nominal.ls-nominal.lm)),
        lr=float(lm+scale*(nominal.lr-nominal.lm)))


def augmented_derivative(x, voltage, nominal):
    motor = motor_from_logs(nominal, x[6:])
    f, a = derivative_and_jacobian(x[:6], voltage, motor)
    current, flux = x[:2], x[2:4]
    kr, ar, sigma = motor.lm/motor.lr, motor.rr/motor.lr, motor.leakage
    # Columns: logRs,logRr,logLm,log common leakage factor.
    drs = np.array([motor.rs, 0., 0., 0.])
    drr = np.array([0., motor.rr, 0., 0.])
    dlm = np.array([0., 0., motor.lm, 0.])
    dls = np.array([0., 0., motor.lm, motor.ls-motor.lm])
    dlr = np.array([0., 0., motor.lm, motor.lr-motor.lm])
    dkr = dlm/motor.lr-motor.lm*dlr/motor.lr**2
    dar = drr/motor.lr-motor.rr*dlr/motor.lr**2
    dsigma = dls-2*kr*dlm+kr**2*dlr
    dflux = (motor.lm*current-flux)[:, None]*dar+ar*current[:, None]*dlm
    columns = np.zeros((6, 4))
    columns[:2] = (-current[:, None]*drs-f[2:4, None]*dkr-kr*dflux-f[:2, None]*dsigma)/sigma
    columns[2:4] = dflux
    columns[4] = 1.5*motor.pole_pairs*dkr*(flux[0]*current[1]-flux[1]*current[0])/motor.inertia
    jac = np.zeros((10, 10))
    jac[:6, :6], jac[:6, 6:] = a, columns
    return np.r_[f, np.zeros(4)], jac


def augmented_transition(x, voltage, dt, nominal):
    identity = np.eye(10)
    k1, a1 = augmented_derivative(x, voltage, nominal)
    k2, a2 = augmented_derivative(x+.5*dt*k1, voltage, nominal)
    g2 = a2@(identity+.5*dt*a1)
    k3, a3 = augmented_derivative(x+.5*dt*k2, voltage, nominal)
    g3 = a3@(identity+.5*dt*g2)
    k4, a4 = augmented_derivative(x+dt*k3, voltage, nominal)
    g4 = a4@(identity+dt*g3)
    return x+dt*(k1+2*k2+2*k3+k4)/6, identity+dt*(a1+2*g2+2*g3+g4)/6


class LeakageAdaptiveInductionEKF(ParameterAdaptiveInductionEKF):
    def __init__(self, nominal, measurement_covariance, *, active=(True, True, True, True),
                 parameter_density=1e-5, load_density=.01):
        if len(active) != 4 or not all(isinstance(v, bool) for v in active):
            raise ValueError("four boolean parameter switches required")
        motor_from_logs(nominal, np.zeros(4))
        super().__init__(nominal, measurement_covariance, active=active[:3],
                         parameter_density=parameter_density, load_density=load_density)
        self.x = np.r_[self.x, 0.]
        p = np.zeros((10, 10))
        p[:9, :9], p[9, 9] = self.p, self.prior_parameter_variance*active[3]
        self.p = p
        self.q_spectral = np.r_[self.q_spectral, parameter_density*active[3]]

    def controller_motor(self, *, confidence=False):
        logs = self.x[6:].copy()
        if confidence:
            logs *= np.clip(1-np.diag(self.p)[6:]/self.prior_parameter_variance, 0., 1.)
        return motor_from_logs(self.nominal, logs)

    def correct(self, current):
        y = np.asarray(current, dtype=float)
        if y.shape != (2,) or not np.all(np.isfinite(y)):
            raise ValueError("invalid measured current")
        self.innovation = y-self.x[:2]
        s = self.p[:2, :2]+self.r
        self.innovation_covariance = s.copy()
        gain = np.linalg.solve(s, self.p[:2, :]).T
        self.x += gain@self.innovation
        residual = np.eye(10)
        residual[:, :2] -= gain
        self.p = residual@self.p@residual.T+gain@self.r@gain.T
        self.p = .5*(self.p+self.p.T)
        self.normalized_innovation = float(self.innovation@np.linalg.solve(s, self.innovation))
        bounded = np.clip(self.x[6:], -.7, .7)
        self.bound_hits += int(np.any(bounded != self.x[6:]))
        self.x[6:] = bounded
        self._check()

    def predict(self, voltage, dt):
        value = np.asarray(voltage, dtype=float)
        if value.shape != (2,) or not np.all(np.isfinite(value)) or not math.isfinite(dt) or dt <= 0:
            raise ValueError("invalid voltage or interval")
        self.x, transition = augmented_transition(self.x, value, dt, self.nominal)
        self.p = transition@self.p@transition.T+np.diag(self.q_spectral*dt)
        self.p = .5*(self.p+self.p.T)
        self._check()
