"""Exploratory signed-voltage EKF; no hardware or firmware integration."""

from unittest.mock import patch
import numpy as np

from control.leakage_adaptive_induction_ekf import augmented_derivative, motor_from_logs
from control.voltage_bias_induction_ekf import VoltageBiasInductionEKF
from control.voltage_bias_fixed80_foc import BiasAwareFixed80FOC
from control.conditional_spectral_commissioning import ConditionalSpectralCommissioningFOC
from control import predictive_current_voltage_projection as projection


def signed_voltage(state):
    return state[10:12] * np.tanh(state[:2] / .05)


def signed_derivative(state, voltage, nominal):
    x, u = np.asarray(state, dtype=float), np.asarray(voltage, dtype=float)
    if x.shape != (12,) or u.shape != (2,) or not np.all(np.isfinite(x)):
        raise ValueError('finite joint12 state and voltage required')
    shape = np.tanh(x[:2] / .05)
    f, a = augmented_derivative(x[:10], u + x[10:12] * shape, nominal)
    leakage = motor_from_logs(nominal, x[6:10]).leakage
    jac = np.zeros((12, 12))
    jac[:10, :10] = a
    jac[:2, :2] += np.diag(x[10:12] * (1 - shape**2) / (.05 * leakage))
    jac[:2, 10:12] = np.diag(shape / leakage)
    return np.r_[f, np.zeros(2)], jac


def signed_transition(state, voltage, dt, nominal):
    if not np.isfinite(dt) or dt <= 0:
        raise ValueError('positive finite interval required')
    x = np.asarray(state, dtype=float)
    identity = np.eye(12)
    k1, a1 = signed_derivative(x, voltage, nominal)
    k2, a2 = signed_derivative(x + .5 * dt * k1, voltage, nominal)
    g2 = a2 @ (identity + .5 * dt * a1)
    k3, a3 = signed_derivative(x + .5 * dt * k2, voltage, nominal)
    g3 = a3 @ (identity + .5 * dt * g2)
    k4, a4 = signed_derivative(x + dt * k3, voltage, nominal)
    g4 = a4 @ (identity + dt * g3)
    return (x + dt * (k1 + 2*k2 + 2*k3 + k4) / 6,
            identity + dt * (a1 + 2*g2 + 2*g3 + g4) / 6)


class SignedVoltageInductionEKF(VoltageBiasInductionEKF):
    """Same two nuisance priors as constant bias, now multiplying tanh(i/.05)."""

    def predict(self, voltage, dt):
        self.x, transition = signed_transition(self.x, voltage, dt, self.nominal)
        self.p = transition @ self.p @ transition.T + np.diag(self.q_spectral * dt)
        self.p = .5 * (self.p + self.p.T)
        self._check()


class SignedVoltageFixed80FOC(BiasAwareFixed80FOC):
    def __init__(self, observer):
        super().__init__(observer, mode='bias_projected')

    def command(self, estimate, **kwargs):
        bias = signed_voltage(self.bias_observer.x)

        def estimated_map(state, motor, dt):
            offset, gain = self.original_voltage_map(state, motor, dt)
            return offset + gain @ bias, gain

        # Isolated worker process, matching the parent reference's map injection.
        with patch.object(projection, 'current_voltage_map', estimated_map):
            return ConditionalSpectralCommissioningFOC.command(self, estimate, **kwargs)
