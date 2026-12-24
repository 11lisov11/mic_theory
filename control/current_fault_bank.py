"""Batched current-only EKFs; hypothesis probabilities are conditional evidence.

All members receive the same ideal gate-voltage history and ADC conversions.
State: i2, rotor_flux2, speed, load, four motor logs, constant_bias2,
one phase-drop / resistive-drop coefficient. No plant labels enter this API.
"""
import math
import numpy as np
from control.real_edge_adc import PHASE, CLARKE
from control.current_fault_kernels import fast_transition, fast_predict, adaptive_predict

NAMES = ('nominal', 'motor', 'inverter_constant', 'inverter_phase',
         'inverter_resistive', 'mixed_constant', 'mixed_phase', 'mixed_resistive')
FAMILIES = ('nominal', 'motor', 'inverter', 'inverter', 'inverter', 'mixed', 'mixed', 'mixed')
PHASE_MODE = np.array([False, False, False, True, False, False, True, False])
LINEAR_MODE = np.array([False, False, False, False, True, False, False, True])
PRIOR = np.array([.25, .25, 1/12, 1/12, 1/12, 1/12, 1/12, 1/12])


def derivative(x, voltage, nominal, *, aperture_active=False, aperture=2e-6):
    """Analytic batch Jacobian, including physical three-phase drop shape."""
    count, n = x.shape
    if count != len(NAMES) or n not in (13, 15):
        raise ValueError('registered batch shape required')
    u = np.asarray(voltage, float)
    rs, rr, lm, scale = (np.array([nominal.rs, nominal.rr, nominal.lm, 1.])*
                         np.exp(x[:, 6:10])).T
    ls = lm+scale*(nominal.ls-nominal.lm)
    lr = lm+scale*(nominal.lr-nominal.lm)
    kr, ar, leak = lm/lr, rr/lr, ls-lm*lm/lr
    i, flux, omega = x[:, :2], x[:, 2:4], x[:, 4]
    phase_i = i@PHASE.T
    tanh = np.tanh(phase_i/.05)
    shape = -tanh@CLARKE.T
    ds = -np.einsum('ap,mp,pb->mab', CLARKE, (1-tanh*tanh)/.05, PHASE)
    coefficient = x[:, 12]
    resistive = nominal.rs*np.expm1(coefficient)
    bias = (x[:, 10:12]+PHASE_MODE[:, None]*coefficient[:, None]*shape
            -LINEAR_MODE[:, None]*resistive[:, None]*i)
    jf = np.stack((-flux[:, 1], flux[:, 0]), axis=1)
    df = ar[:, None]*(lm[:, None]*i-flux)+nominal.pole_pairs*omega[:, None]*jf
    f = np.zeros_like(x)
    f[:, :2] = (u+bias-rs[:, None]*i-kr[:, None]*df)/leak[:, None]
    f[:, 2:4] = df
    torque_gain = 1.5*nominal.pole_pairs*kr
    cross = flux[:, 0]*i[:, 1]-flux[:, 1]*i[:, 0]
    f[:, 4] = (torque_gain*cross-x[:, 5]-nominal.friction*omega)/nominal.inertia
    a = np.zeros((count, n, n))
    a[:, 2, 0] = a[:, 3, 1] = ar*lm
    a[:, 2, 2] = a[:, 3, 3] = -ar
    a[:, 2, 3] = -nominal.pole_pairs*omega
    a[:, 3, 2] = nominal.pole_pairs*omega
    a[:, 2:4, 4] = nominal.pole_pairs*jf
    a[:, :2, :6] = -kr[:, None, None]*a[:, 2:4, :6]/leak[:, None, None]
    a[:, 0, 0] -= rs/leak
    a[:, 1, 1] -= rs/leak
    a[:, 4, :6] = np.stack((-torque_gain*flux[:, 1], torque_gain*flux[:, 0],
        torque_gain*i[:, 1], -torque_gain*i[:, 0],
        np.full(count, -nominal.friction), np.full(count, -1.)), axis=1)/nominal.inertia
    drs = np.zeros((count, 4)); drs[:, 0] = rs
    drr = np.zeros_like(drs); drr[:, 1] = rr
    dlm = np.zeros_like(drs); dlm[:, 2] = lm
    dls = dlm.copy(); dls[:, 3] = ls-lm
    dlr = dlm.copy(); dlr[:, 3] = lr-lm
    dkr = dlm/lr[:, None]-lm[:, None]*dlr/lr[:, None]**2
    dar = drr/lr[:, None]-rr[:, None]*dlr/lr[:, None]**2
    dl = dls-2*kr[:, None]*dlm+kr[:, None]**2*dlr
    dflux = ((lm[:, None]*i-flux)[:, :, None]*dar[:, None, :]
             +ar[:, None, None]*i[:, :, None]*dlm[:, None, :])
    a[:, :2, 6:10] = (-i[:, :, None]*drs[:, None, :]-df[:, :, None]*dkr[:, None, :]
        -kr[:, None, None]*dflux-f[:, :2, None]*dl[:, None, :])/leak[:, None, None]
    a[:, 2:4, 6:10] = dflux
    a[:, 4, 6:10] = 1.5*nominal.pole_pairs*cross[:, None]*dkr/nominal.inertia
    a[:, :2, 10:12] = np.eye(2)[None]/leak[:, None, None]
    a[:, :2, :2] += (PHASE_MODE[:, None, None]*coefficient[:, None, None]*ds
        -LINEAR_MODE[:, None, None]*resistive[:, None, None]*np.eye(2)[None])/leak[:, None, None]
    a[:, :2, 12] = (PHASE_MODE[:, None]*shape-
        LINEAR_MODE[:, None]*nominal.rs*np.exp(coefficient)[:, None]*i)/leak[:, None]
    if n == 15 and aperture_active:
        f[:, 13:15] = i/aperture
        a[:, 13:15, :2] = np.eye(2)[None]/aperture
    return f, a


def transition(x, voltage, dt, nominal, **kwargs):
    identity = np.eye(x.shape[1])[None]
    k1, a1 = derivative(x, voltage, nominal, **kwargs)
    k2, a2 = derivative(x+.5*dt*k1, voltage, nominal, **kwargs)
    g2 = a2@(identity+.5*dt*a1)
    k3, a3 = derivative(x+.5*dt*k2, voltage, nominal, **kwargs)
    g3 = a3@(identity+.5*dt*g2)
    k4, a4 = derivative(x+dt*k3, voltage, nominal, **kwargs)
    g4 = a4@(identity+dt*g3)
    return x+dt*(k1+2*k2+2*k3+k4)/6, identity+dt*(a1+2*g2+2*g3+g4)/6


class CurrentFaultBank:
    def __init__(self, nominal, *, series_mode="effective"):
        """The last slot estimates total series resistance by default.

        'october' reproduces the historical pair of unidentifiable coordinates.
        In effective mode slot 7 remains a sensitivity model with a wider prior,
        not evidence that two physical causes have been separately identified.
        """
        if series_mode not in ("effective", "october"):
            raise ValueError("invalid series resistance mode")
        self.series_mode = series_mode
        self.nominal = nominal
        self.motor_array = np.array([nominal.rs, nominal.rr, nominal.ls, nominal.lr,
                                    nominal.lm, nominal.inertia, nominal.friction, nominal.pole_pairs])
        self.x = np.zeros((len(NAMES), 13))
        self.p = np.zeros((len(NAMES), 13, 13))
        self.p[:, :6, :6] = np.diag([.05**2]*4+[30.**2, .05**2])
        self.q = np.zeros((len(NAMES), 13))
        self.q[:, :6] = [.02, .02, 1e-5, 1e-5, 4., .01]
        for j, name in enumerate(NAMES):
            motor = name == 'motor' or name.startswith('mixed')
            if motor:
                self.p[j, 6:10, 6:10] = np.eye(4)*.2**2
                self.q[j, 6:10] = 1e-5
            if name.endswith('constant'):
                self.p[j, 10:12, 10:12] = np.eye(2)*2.**2
            if name.endswith('phase'):
                self.p[j, 12, 12] = 2.**2
            if name.endswith('resistive'):
                self.p[j, 12, 12] = .2**2
        if series_mode == "effective":
            # At the nominal point d(log R_total) = d(log Rs) + d(log drop).
            # Independent priors: add variances. Slot 12 has zero process noise.
            j = NAMES.index("mixed_resistive")
            self.p[j, 6, 6] += self.p[j, 12, 12]
            self.p[j, 12, 12] = 0.
        self.evidence = np.zeros(len(NAMES))
        self.weights = PRIOR.copy()
        self.nis = np.zeros(len(NAMES))
        self.nll_sum = np.zeros(len(NAMES))
        self.squared_sum = np.zeros(len(NAMES))
        self.samples = 0
        self.bound_hits = np.zeros(len(NAMES), int)

    def begin_aperture(self):
        if self.x.shape[1] != 13:
            raise ValueError('aperture already open')
        self.x = np.pad(self.x, ((0, 0), (0, 2)))
        self.p = np.pad(self.p, ((0, 0), (0, 2), (0, 2)))

    def predict(self, voltage, dt, *, aperture_active=False, aperture=2e-6):
        if not math.isfinite(dt) or dt <= 0 or not np.all(np.isfinite(voltage)):
            raise ValueError('finite command and positive interval required')
        self.x, self.p = adaptive_predict(self.x, self.p, self.q, np.asarray(voltage, float),
                                     dt, self.motor_array, aperture_active, aperture)
        if not np.all(np.isfinite(self.x)) or not np.all(np.isfinite(self.p)):
            raise FloatingPointError('bank prediction diverged')

    def correct_aperture(self, measured, covariance, *, score=False):
        if self.x.shape[1] != 15:
            raise ValueError('finite aperture state required')
        y, r = np.asarray(measured, float), np.asarray(covariance, float)
        if y.shape != (2,) or r.shape != (2, 2) or not np.all(np.isfinite(y)):
            raise ValueError('current2 and covariance2 required')
        np.linalg.cholesky(r)
        innovation = y-self.x[:, 13:15]
        s = self.p[:, 13:15, 13:15]+r
        sign, logdet = np.linalg.slogdet(s)
        if np.any(sign != 1):
            raise FloatingPointError('invalid predictive covariance')
        self.nis = np.einsum('mi,mi->m', innovation, np.linalg.solve(s, innovation[..., None])[..., 0])
        nll = .5*(self.nis+logdet+2*math.log(2*math.pi))
        if score:
            self.nll_sum += nll
            self.squared_sum += np.sum(innovation**2, axis=1)
            self.samples += 1
            # 50 ms evidence time constant; posterior odds are not calibrated
            # fault probabilities. Equal family prior prevents model-count bias.
            self.evidence = math.exp(-100e-6/.05)*self.evidence-nll
            w = np.log(PRIOR)+self.evidence
            self.weights = np.exp(w-w.max()); self.weights /= self.weights.sum()
        gain = np.linalg.solve(s, self.p[:, 13:15, :]).transpose(0, 2, 1)
        self.x += np.einsum('mij,mj->mi', gain, innovation)
        residual = np.broadcast_to(np.eye(15), self.p.shape).copy()
        residual[:, :, 13:15] -= gain
        self.p = residual@self.p@residual.transpose(0, 2, 1)+gain@r@gain.transpose(0, 2, 1)
        self.p = .5*(self.p+self.p.transpose(0, 2, 1))
        clipped = np.clip(self.x[:, 6:10], -.7, .7)
        self.bound_hits += np.any(clipped != self.x[:, 6:10], axis=1)
        self.x[:, 6:10] = clipped
        # Keep signed phase/constant voltage unconstrained; divergence explicit.
        self.x[:, 12] = np.where(LINEAR_MODE, np.clip(self.x[:, 12], -.7, .7), self.x[:, 12])
        self.x, self.p = self.x[:, :13].copy(), self.p[:, :13, :13].copy()

    def decision(self):
        family = np.array([sum(w for w, f in zip(self.weights, FAMILIES) if f == key)
                           for key in ('nominal', 'motor', 'inverter', 'mixed')])
        winner = int(self.weights.argmax())
        key = ('nominal', 'motor', 'inverter', 'mixed')[int(family.argmax())]
        reason = None
        if self.samples < 200:
            reason = 'insufficient_samples'
        elif family.max() < .95:
            reason = 'weak_family_evidence'
        elif self.nis[winner] > 25:
            reason = 'predictive_mismatch'
        elif LINEAR_MODE[winner]:
            reason = 'resistive_structural_ambiguity'
        elif key == 'motor':
            # A purely resistive motor diagnosis is not unique to the motor:
            # u_actual=u_command-k*i is exactly the same as Rs_actual=Rs+k.
            z = self.x[1, 7:10]
            sd = np.sqrt(np.maximum(np.diag(self.p[1])[7:10], 0.))
            if np.all(np.abs(z) <= 2*sd+.03):
                reason = 'resistive_structural_ambiguity'
        return dict(label='uncertain' if reason else key, reason=reason,
                    family_weights=family.tolist(), best_model=NAMES[winner])

    def controller_estimate(self, select=False):
        decision = self.decision()
        index = int(self.weights.argmax()) if select and decision['label'] != 'uncertain' else 1
        return self.x[index, :6].copy(), self.x[index, 6:10].copy(), index
