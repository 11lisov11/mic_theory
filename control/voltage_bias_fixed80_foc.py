"""Isolated process-local full-loop reference; no live/threaded control use."""

from unittest.mock import patch

from control import predictive_current_voltage_projection as projection
from control.bias_aware_coupled_preview import _Joint10ReadView
from control.conditional_spectral_commissioning import ConditionalSpectralCommissioningFOC
from control.current_only_speed_foc import SpeedFocConfig

MODES = ('joint10', 'bias_projected')


class BiasAwareFixed80FOC(ConditionalSpectralCommissioningFOC):
    def __init__(self, observer, *, mode):
        if mode not in MODES or observer.x.shape != ((10,) if mode == 'joint10' else (12,)):
            raise ValueError('registered arm and corresponding current-only observer required')
        self.bias_observer, self.bias_mode = observer, mode
        self.original_voltage_map = projection.current_voltage_map
        view = observer if mode == 'joint10' else _Joint10ReadView(observer)
        config = SpeedFocConfig(speed_bandwidth=80., load_feedforward=True, torque_limit=.6, current_limit=1.25)
        super().__init__(observer.controller_motor(), config, observer=view, forecast_observer=None,
            profile='none', projection_enabled=True, prediction_limit=1.25,
            spectral_mode='fixed80')

    def command(self, estimate, **kwargs):
        if self.bias_mode == 'joint10':
            return super().command(estimate, **kwargs)
        bias = self.bias_observer.x[10:12].copy()
        def estimated_map(state, motor, dt):
            offset, gain = self.original_voltage_map(state, motor, dt)
            return offset+gain@bias, gain
        with patch.object(projection, 'current_voltage_map', estimated_map):
            return super().command(estimate, **kwargs)
