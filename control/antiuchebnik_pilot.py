"""Host-only pilot mechanisms: ADC geometry and saturation-aware flux slew."""

from dataclasses import replace
import math
import numpy as np

from control.current_only_induction_ekf import CurrentOnlyInductionEKF
from models.energy_saturated_induction import dynamics_and_jacobians, output_and_jacobian

PHASE = np.array([[1., 0.], [-.5, math.sqrt(3)/2], [-.5, -math.sqrt(3)/2]])
TIMES = np.array([10., 12.5, 15., 17.5, 20., 22.5, 25.]) * 1e-6
SCALES = (1., .97, .94, .90)
GUARD = 9.2e-6  # 8 us settling/blanking + half 2 us aperture + .2 us jitter.
PERIOD = 100e-6


def adc_options(voltage, vdc, *, timing):
    phases = PHASE @ np.asarray(voltage)
    common = -.5 * (phases.max() + phases.min())
    duties = .5 + (phases + common) / vdc
    if np.any(duties < 0) or np.any(duties > 1):
        raise ValueError('voltage outside ideal PWM envelope')
    opening_edges = (1-duties) * PERIOD / 2
    options = []
    for j, t in enumerate(TIMES if timing else TIMES[:1]):
        valid = [p for p in range(3) if t >= GUARD and opening_edges[p]-t >= GUARD]
        for a in range(len(valid)):
            for b in range(a+1, len(valid)):
                pair = (valid[a], valid[b])
                margin = np.minimum(t, opening_edges[list(pair)]-t) - GUARD
                sigma = np.sqrt(.01**2 + (.04*np.exp(-margin/5e-6))**2)
                inverse = np.linalg.inv(PHASE[list(pair)])
                covariance = inverse @ np.diag(sigma**2) @ inverse.T
                options.append(dict(time=float(t), time_index=j, pair=pair, sigma=sigma,
                                    inverse=inverse, covariance=covariance))
    return options


def select_adc_voltage(base, reference, offset, gain, prior_current_covariance, vdc, arm):
    voltage_choice = arm in ('voltage_only', 'joint')
    timing_choice = arm in ('timing_only', 'joint')
    best = None
    for scale in SCALES if voltage_choice else (1.,):
        u = np.asarray(base)*scale
        predicted = offset + gain @ u
        if np.linalg.norm(predicted) > 1.25+1e-7:
            continue
        options = adc_options(u, vdc, timing=timing_choice)
        option = min(options, key=lambda z: float(np.trace(z['covariance']))) if options else None
        control_cost = float(np.sum((predicted-reference)**2))
        if option is None:
            posterior_cost = float(np.trace(prior_current_covariance))
        else:
            # Conditional one-measurement uncertainty, no plant truth.
            p = prior_current_covariance
            posterior_cost = float(np.trace(p-p @ np.linalg.solve(p+option['covariance'], p)))
        cost = control_cost + (posterior_cost if arm == 'joint' else 0.)
        if best is None or cost < best[0]:
            best = (cost, u, option)
    if best is None:
        raise ValueError('no predicted-current-feasible candidate')
    return best[1], best[2]


def reference_current(controller, estimate, speed_reference, time_s, old_integral):
    cfg, m = controller.config, controller.motor
    ia, ib, pa, pb, omega, load = estimate
    flux = math.hypot(pa, pb)
    theta = math.atan2(pb, pa) if flux > 1e-5 else 0.
    torque = 2*m.inertia*cfg.speed_bandwidth*(speed_reference-omega)+old_integral
    if cfg.load_feedforward:
        torque += float(np.clip(load, -cfg.torque_limit, cfg.torque_limit))
    torque = float(np.clip(torque, -cfg.torque_limit, cfg.torque_limit)) if time_s >= cfg.preflux_s else 0.
    d = cfg.flux_reference/m.lm*max(0., min(1., time_s/.05))
    q = torque/(1.5*m.pole_pairs*(m.lm/m.lr)*max(flux,.08))
    norm = math.hypot(d, q)
    if not math.isfinite(norm) or not math.isfinite(cfg.current_limit) or cfg.current_limit <= 0:
        raise ValueError("invalid dq budget or reference")
    if norm > cfg.current_limit:
        scale = cfg.current_limit / norm
        d, q = d*scale, q*scale
    c, s = math.cos(theta), math.sin(theta)
    return np.array([c*d-s*q, s*d+c*q])


def final_voltage_antiwindup(controller, estimate, chosen, original, dt, old_speed_integral):
    theta = math.atan2(estimate[3], estimate[2]) if np.linalg.norm(estimate[2:4]) > 1e-5 else 0.
    c, s = math.cos(theta), math.sin(theta)
    delta = np.array([[c,s],[-s,c]]) @ (np.asarray(chosen)-np.asarray(original))
    controller.current_integral += dt*controller.config.current_bandwidth*delta
    if np.linalg.norm(delta) > 1e-10:
        controller.speed_integral = old_speed_integral


def steady_id_for_flux(flux, energy_motor):
    """Steady ir=0 constitutive inversion, never an actual-state input."""
    ws, wr = energy_motor.weights
    leak, lc = energy_motor.leakage_sum, energy_motor.common_inductance
    k, ref = energy_motor.saturation, energy_motor.flux_reference
    m = float(flux)
    for _ in range(8):
        q = (m/ref)**2
        g = m*(1+k*q)/lc
        f = m-ws*wr*leak*g-flux
        derivative = 1-ws*wr*leak*(1+3*k*q)/lc
        m -= f/derivative
    return m*(1+k*(m/ref)**2)/lc


class FluxSchedule:
    def __init__(self, mode):
        self.mode, self.value = mode, .35

    def update(self, estimate, covariance, motor, speed_reference, speed_integral, dt):
        if self.mode == 'constant_flux':
            return .35
        torque = float(np.clip(2*motor.inertia*80*(speed_reference-estimate[4])+speed_integral+estimate[5], -.6,.6))
        target = float(np.clip(math.sqrt(2*abs(torque)*motor.lr/3/motor.pole_pairs), .08,.40))
        rate = {'fixed_slow': .5, 'fixed_fast': 2.}.get(self.mode)
        if self.mode == 'adaptive_slew':
            flux = max(float(np.linalg.norm(estimate[2:4])), .03)
            confidence = float(np.clip(1-np.trace(covariance[2:4,2:4])/(flux*flux), 0.,1.))
            rate = min(2., .05 + (.2+.8*confidence)*abs(target-flux)/(3*motor.lr/motor.rr))
        if rate is None:
            raise ValueError('unknown flux arm')
        self.value += float(np.clip(target-self.value, -rate*dt, rate*dt))
        return self.value


class EnergyCurrentEKF(CurrentOnlyInductionEKF):
    """Six flux/speed/load states; only current measurements, assumed saturation."""
    def __init__(self, motor, covariance):
        super().__init__(motor.linear, covariance)
        self.energy_motor = motor
        self.p = np.diag([.05**2]*4+[30.**2,.05**2])
        self.q_spectral = np.array([1e-5]*4+[4.,.01])

    def predict(self, voltage, dt):
        x, identity = self.x, np.eye(6)
        f = lambda z: dynamics_and_jacobians(z, voltage, self.energy_motor)[:2]
        k1,a1 = f(x)
        k2,a2 = f(x+.5*dt*k1); g2=a2@(identity+.5*dt*a1)
        k3,a3 = f(x+.5*dt*k2); g3=a3@(identity+.5*dt*g2)
        k4,a4 = f(x+dt*k3); g4=a4@(identity+dt*g3)
        self.x = x+dt*(k1+2*k2+2*k3+k4)/6
        transition = identity+dt*(a1+2*g2+2*g3+g4)/6
        self.p = transition@self.p@transition.T+np.diag(self.q_spectral*dt)
        self.p = .5*(self.p+self.p.T)
        if not np.all(np.isfinite(self.x)):
            raise FloatingPointError('energy observer divergence')

    def correct(self, current):
        predicted, h, _ = output_and_jacobian(self.x, self.energy_motor)
        innovation = np.asarray(current)-predicted
        s=h@self.p@h.T+self.r
        gain=np.linalg.solve(s,h@self.p).T
        self.x += gain@innovation
        residual=np.eye(6)-gain@h
        self.p=residual@self.p@residual.T+gain@self.r@gain.T
        self.p=.5*(self.p+self.p.T)

    def foc_estimate(self):
        current,_,_=output_and_jacobian(self.x,self.energy_motor)
        return np.r_[current,self.x[2:]]
