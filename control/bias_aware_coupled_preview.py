"""Scoped adapters for the immutable current-only preview's joint10 interface.

Only process-isolated research calls are supported: scoped patches are not
thread-safe and must never be used in a live control task.
"""

from unittest.mock import patch
import numpy as np

from control import current_only_coupled_preview as frozen
from control import predictive_current_voltage_projection as voltage_projection
from control.current_constrained_commissioning import CurrentConstrainedCommissioningFOC
from control.voltage_bias_induction_ekf import VoltageBiasInductionEKF

MODES = ('joint10', 'bias_observer', 'bias_projected')


class _CapturedPosteriorAdapter(VoltageBiasInductionEKF):
    def controller_motor(self, **kwargs):
        # Frozen preview restores x/P/Q10 after constructing the observer.
        if self.x.shape == (10,):
            self.restore_joint10(self.x, self.p, self.q_spectral)
        return super().controller_motor(**kwargs)


class _Joint10ReadView:
    """The frozen finite-burst controller only reads the first10 estimates."""
    def __init__(self, observer):
        self.observer = observer

    @property
    def x(self):
        return self.observer.x[:10]

    @property
    def p(self):
        return self.observer.p[:10, :10]

    def __getattr__(self, name):
        return getattr(self.observer, name)


def preview(snapshot, *, mode, **kwargs):
    if mode not in MODES:
        raise ValueError('registered joint10/bias observer/projected arm required')
    if mode == 'joint10':
        return frozen.preview(snapshot, **kwargs)
    original_map = voltage_projection.current_voltage_map

    class BiasProjectionFOC(CurrentConstrainedCommissioningFOC):
        def __init__(self, motor, config, *, observer, **options):
            self.bias_observer = observer
            super().__init__(motor, config, observer=_Joint10ReadView(observer), **options)

        def command(self, estimate, **options):
            if mode == 'bias_observer':
                return super().command(estimate, **options)
            bias = self.bias_observer.x[10:12].copy()
            def corrected_map(state, motor, dt):
                offset, gain = original_map(state, motor, dt)
                return offset+gain@bias, gain
            # Same bus disk, current disk, objective and antiwindup as baseline.
            with patch.object(voltage_projection, 'current_voltage_map', corrected_map):
                return super().command(estimate, **options)

    with patch.object(frozen, 'LeakageAdaptiveInductionEKF', _CapturedPosteriorAdapter), \
         patch.object(frozen, 'CurrentConstrainedCommissioningFOC', BiasProjectionFOC):
        return frozen.preview(snapshot, **kwargs)
