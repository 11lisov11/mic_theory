import math

import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF
from control.voltage_bias_induction_ekf import VoltageBiasInductionEKF
from control.voltage_bias_fixed80_foc import BiasAwareFixed80FOC
from control.conditional_spectral_commissioning import BlockFluxExcitation


@pytest.mark.parametrize('mode,cls', [('joint10', LeakageAdaptiveInductionEKF), ('bias_projected', VoltageBiasInductionEKF)])
def test_frozen_block_phase_reset_is_not_replaced_by_a_global_sinusoid(mode, cls):
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    obs = cls(motor, np.eye(2)*.0001)
    obs.x[:6] = [.7, .05, .35, .03, 3., .01]
    controller = BiasAwareFixed80FOC(obs, mode=mode)
    controller.command(obs.x[:6], speed_reference=3., vdc=325., time_s=.4, dt=.0001)
    assert isinstance(controller.flux_excitation, BlockFluxExcitation)
    assert controller.flux_excitation.block_start_s == .4
    t = .4001
    assert controller.flux_excitation.deviation(t) == .05*math.sin(2*math.pi*80*(t-.4))
