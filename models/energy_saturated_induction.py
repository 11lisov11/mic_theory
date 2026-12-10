"""Convex energy-based saturation extension; not hardware-identified physics."""

from dataclasses import dataclass
import math

import numpy as np

from control.current_only_induction_ekf import ObserverMotor


J2 = np.array([[0., -1.], [1., 0.]])


@dataclass(frozen=True)
class EnergyMotor:
    linear: ObserverMotor
    saturation: float = 0.
    flux_reference: float = .3

    def __post_init__(self):
        if (self.linear.ls <= self.linear.lm or self.linear.lr <= self.linear.lm
                or not math.isfinite(self.saturation) or self.saturation < 0
                or not math.isfinite(self.flux_reference) or self.flux_reference <= 0):
            raise ValueError("positive leakage/reference and nonnegative finite saturation required")

    @property
    def leakage_sum(self):
        return self.linear.ls+self.linear.lr-2*self.linear.lm

    @property
    def weights(self):
        return ((self.linear.lr-self.linear.lm)/self.leakage_sum,
                (self.linear.ls-self.linear.lm)/self.leakage_sum)

    @property
    def common_inductance(self):
        return self.linear.lm+(self.linear.ls-self.linear.lm)*(self.linear.lr-self.linear.lm)/self.leakage_sum


def energy_and_currents(flux, motor):
    flux = np.asarray(flux, dtype=float)
    if flux.shape != (4,) or not np.all(np.isfinite(flux)):
        raise ValueError("four finite flux components required")
    ws, wr = motor.weights
    delta, m = flux[:2]-flux[2:], ws*flux[:2]+wr*flux[2:]
    q = float(m@m)/motor.flux_reference**2
    g = m*(1.+motor.saturation*q)/motor.common_inductance
    currents = np.concatenate((delta/motor.leakage_sum+ws*g, -delta/motor.leakage_sum+wr*g))
    energy = .5*float(delta@delta)/motor.leakage_sum+float(m@m)*(1.+.5*motor.saturation*q)/(2*motor.common_inductance)
    return energy, currents


def magnetic_quantities(flux, motor):
    """Return energy H, currents grad(H), Hessian and d(currents)/d(saturation).

    H = |psi_s-psi_r|^2/(2 L_leak_sum) + |m|^2/(2 L_common)
        + kappa |m|^4/(4 L_common psi_ref^2), m=w_s psi_s+w_r psi_r.
    Physical three-phase magnetic energy is 1.5 H (amplitude-invariant Clarke).
    """
    flux = np.asarray(flux, dtype=float)
    if flux.shape != (4,) or not np.all(np.isfinite(flux)):
        raise ValueError("four finite flux components required")
    ps, pr = flux[:2], flux[2:]
    ws, wr = motor.weights
    delta, m = ps-pr, ws*ps+wr*pr
    q = float(m@m)/motor.flux_reference**2
    energy, currents = energy_and_currents(flux, motor)
    h_common = ((1.+motor.saturation*q)*np.eye(2)
                +2*motor.saturation*np.outer(m, m)/motor.flux_reference**2)/motor.common_inductance
    a = np.eye(2)/motor.leakage_sum
    hessian = np.block([[a+ws*ws*h_common, -a+ws*wr*h_common],
                        [-a+ws*wr*h_common, a+wr*wr*h_common]])
    dk = np.concatenate((ws*m*q, wr*m*q))/motor.common_inductance
    return energy, currents, hessian, dk


def dynamics(state, voltage, motor):
    """Derivative without tangent matrices, for independent numerical integration."""
    x, u = np.asarray(state, dtype=float), np.asarray(voltage, dtype=float)
    if x.shape != (6,) or u.shape != (2,) or not np.all(np.isfinite(x)) or not np.all(np.isfinite(u)):
        raise ValueError("finite six-state and two-voltage vectors required")
    _, current = energy_and_currents(x[:4], motor)
    m = motor.linear
    torque = 1.5*m.pole_pairs*(x[0]*current[1]-x[1]*current[0])
    return np.array([u[0]-m.rs*current[0], u[1]-m.rs*current[1],
                     -m.rr*current[2]-m.pole_pairs*x[4]*x[3],
                     -m.rr*current[3]+m.pole_pairs*x[4]*x[2],
                     (torque-x[5]-m.friction*x[4])/m.inertia, 0.])


def dynamics_and_jacobians(state, voltage, motor):
    """State psi_s(2), psi_r(2), mechanical speed, constant load.

    Additional parameter derivative columns: Rs, Rr, kappa. Mechanical angle
    is cyclic and deliberately absent; it cannot enter current predictions.
    """
    x, u = np.asarray(state, dtype=float), np.asarray(voltage, dtype=float)
    if x.shape != (6,) or u.shape != (2,) or not np.all(np.isfinite(x)) or not np.all(np.isfinite(u)):
        raise ValueError("finite six-state and two-voltage vectors required")
    _, current, h, dk = magnetic_quantities(x[:4], motor)
    is_, ir = current[:2], current[2:]
    m = motor.linear
    torque = 1.5*m.pole_pairs*(x[0]*is_[1]-x[1]*is_[0])
    torque_gradient = 1.5*m.pole_pairs*(x[0]*h[1]-x[1]*h[0])
    torque_gradient[:2] += 1.5*m.pole_pairs*np.array([is_[1], -is_[0]])
    f = np.concatenate((u-m.rs*is_, -m.rr*ir+m.pole_pairs*x[4]*(J2@x[2:4]),
                        [(torque-x[5]-m.friction*x[4])/m.inertia, 0.]))
    jac = np.zeros((6, 6))
    jac[:2, :4] = -m.rs*h[:2]
    jac[2:4, :4] = -m.rr*h[2:]
    jac[2:4, 2:4] += m.pole_pairs*x[4]*J2
    jac[2:4, 4] = m.pole_pairs*(J2@x[2:4])
    jac[4, :4] = torque_gradient/m.inertia
    jac[4, 4:6] = [-m.friction/m.inertia, -1./m.inertia]
    parameters = np.zeros((6, 3))
    parameters[:2, 0] = -is_
    parameters[2:4, 1] = -ir
    parameters[:2, 2] = -m.rs*dk[:2]
    parameters[2:4, 2] = -m.rr*dk[2:]
    parameters[4, 2] = 1.5*m.pole_pairs*(x[0]*dk[1]-x[1]*dk[0])/m.inertia
    return f, jac, parameters


def output_and_jacobian(state, motor):
    _, currents, h, dk = magnetic_quantities(np.asarray(state)[:4], motor)
    dx = np.zeros((2, 6))
    dx[:, :4] = h[:2]
    dp = np.zeros((2, 3))
    dp[:, 2] = dk[:2]
    return currents[:2], dx, dp


def predicted_history(estimated, voltages, dwells, motor, *, substeps=4):
    """Current samples at initial time and dwell ends, with analytic tangents."""
    x = np.asarray(estimated, dtype=float).copy()
    voltages, dwells = np.asarray(voltages, dtype=float), np.asarray(dwells, dtype=float)
    if (voltages.ndim != 2 or voltages.shape[1] != 2 or len(voltages) < 1
            or dwells.shape != (len(voltages),) or not np.all(np.isfinite(dwells))
            or np.any(dwells <= 0) or not isinstance(substeps, int) or substeps < 1):
        raise ValueError("valid voltage/dwell plan and positive integer substeps required")
    tangent = np.column_stack((np.eye(6), np.zeros((6, 3))))
    currents, sensitivities, states = [], [], []

    def sample():
        value, dx, dp = output_and_jacobian(x, motor)
        derivative = dx@tangent
        derivative[:, 6:] += dp
        currents.append(value.copy())
        sensitivities.append(derivative)
        states.append(x.copy())

    def stage(state, derivative, u):
        f, jac, params = dynamics_and_jacobians(state, u, motor)
        d = jac@derivative
        d[:, 6:] += params
        return f, d

    sample()
    for u, dwell in zip(voltages, dwells):
        dt = dwell/substeps
        for _ in range(substeps):
            k1, d1 = stage(x, tangent, u)
            k2, d2 = stage(x+.5*dt*k1, tangent+.5*dt*d1, u)
            k3, d3 = stage(x+.5*dt*k2, tangent+.5*dt*d2, u)
            k4, d4 = stage(x+dt*k3, tangent+dt*d3, u)
            x += dt*(k1+2*k2+2*k3+k4)/6.
            tangent += dt*(d1+2*d2+2*d3+d4)/6.
        sample()
    if not np.all(np.isfinite(sensitivities)):
        raise FloatingPointError("nonfinite current sensitivity")
    return np.array(currents), np.array(sensitivities), np.array(states)
