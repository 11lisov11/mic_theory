"""Independent scalar RK4 plant with piecewise ideal gate voltages.

Extra voltage errors are evaluated at every RK4 stage using physical current.
Finite-aperture integrals are extra physical states; no observer calls here.
No diode recovery, gate deadtime waveform, ADC offset, or magnetic saturation.
"""
import math
import numpy as np
from models.switched_induction_kernels import physical_advance


class SwitchedInduction:
    def __init__(self, motor, *, constant=(0., 0.), phase_drop=0., resistive_drop=0.):
        self.motor = motor
        self.constant = tuple(constant)
        self.phase_drop = phase_drop
        self.resistive_drop = resistive_drop
        self.motor_array = np.array([motor.rs, motor.rr, motor.ls, motor.lr, motor.lm,
                                     motor.inertia, motor.friction, motor.pole_pairs])
        self.error_array = np.array([*constant, phase_drop, resistive_drop], float)
        self.x = np.zeros(8)
        self.peak = 0.
        self.copper = 0.

    def derivative(self, x, voltage, load, aperture_active, aperture):
        ia, ib, pa, pb, omega = x[:5]
        m = self.motor
        kr, ar = m.lm/m.lr, m.rr/m.lr
        leak = m.ls-m.lm*m.lm/m.lr
        phase = (ia, -.5*ia+math.sqrt(3)/2*ib, -.5*ia-math.sqrt(3)/2*ib)
        signs = tuple(math.tanh(v/.05) for v in phase)
        da = ar*(m.lm*ia-pa)-m.pole_pairs*omega*pb
        db = ar*(m.lm*ib-pb)+m.pole_pairs*omega*pa
        ua = voltage[0]+self.constant[0]-self.phase_drop*(2/3)*(signs[0]-.5*signs[1]-.5*signs[2])-self.resistive_drop*ia
        ub = voltage[1]+self.constant[1]-self.phase_drop*(signs[1]-signs[2])/math.sqrt(3)-self.resistive_drop*ib
        torque = 1.5*m.pole_pairs*kr*(pa*ib-pb*ia)
        return np.array([(ua-m.rs*ia-kr*da)/leak, (ub-m.rs*ib-kr*db)/leak,
            da, db, (torque-load-m.friction*omega)/m.inertia, 0.,
            ia/aperture if aperture_active else 0., ib/aperture if aperture_active else 0.])

    def step(self, voltage, load, dt, *, aperture_active=False, aperture=2e-6):
        self.x, peak, copper = physical_advance(self.x, np.asarray(voltage, float), self.motor_array,
            self.error_array, load, dt, aperture_active, aperture)
        self.peak = max(self.peak, peak); self.copper += copper
        if not np.all(np.isfinite(self.x)) or np.linalg.norm(self.x[:2]) > 20:
            raise FloatingPointError('physical plant diverged or exceeded research stop 20 A')
