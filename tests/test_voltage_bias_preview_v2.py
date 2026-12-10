from unittest.mock import patch

import numpy as np
import pytest

from control.bias_aware_coupled_preview_v2 import preview
from control import current_only_coupled_preview as frozen
from control.current_only_induction_ekf import ObserverMotor
from control.current_only_speed_foc import SpeedFocConfig
from dataclasses import asdict


def snapshot(delay=3):
    return dict(estimated=[.7, .05, .35, 0., 3., .01, 0., 0., 0., 0.],
        covariance=(np.eye(10)*.001).tolist(), measurement_covariance=(np.eye(2)*.0001).tolist(),
        process_density=[1e-5]*10,
        nominal=asdict(ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)),
        config=asdict(SpeedFocConfig(speed_bandwidth=80., load_feedforward=True,
            torque_limit=.6, current_limit=1.25)), current_integral=[0., 0.], speed_integral=0.,
        speed_reference=3., vdc=325., time_s=.8, prediction_limit=1.25, delay_steps=delay)


@pytest.mark.parametrize('mode', ['bias_observer', 'bias_projected'])
@pytest.mark.parametrize('delay', [0, 3])
def test_actual_corrections_and_rewinds_preserve_joint12(mode, delay):
    old = frozen.TimestampedCurrentObserver
    result = preview(snapshot(delay), mode=mode, frequency_hz=80, steps=20)
    assert result['failure'] is None and result['completed_steps'] == 20
    assert result['observer_estimates'].shape == (20, 12)
    assert result['corrected_indices'] == list(range(17)) if delay else result['corrected_indices'] == list(range(1, 20))
    assert frozen.TimestampedCurrentObserver is old


@pytest.mark.parametrize('mode', ['bias_observer', 'bias_projected'])
def test_dropped_delayed_samples_are_not_reinserted(mode):
    mask = np.ones(20, dtype=bool)
    mask[[1, 3, 7]] = False
    result = preview(snapshot(), mode=mode, frequency_hz=80, received=mask, steps=20)
    assert result['failure'] is None
    assert result['corrected_indices'] == [i for i in range(17) if mask[i]]
    assert result['replay_steps'] == 3*len(result['corrected_indices'])


def test_first_failure_is_preserved_and_repair_changes_only_replay_initialization():
    from control.bias_aware_coupled_preview import preview as v1
    old = v1(snapshot(), mode='bias_projected', frequency_hz=80, steps=20)
    new = preview(snapshot(), mode='bias_projected', frequency_hz=80, steps=20)
    assert old['failure'] is not None and old['completed_steps'] == 3
    assert new['failure'] is None
    np.testing.assert_array_equal(old['commands'], new['commands'][:3])


def test_no_current_samples_remains_no_oracle_after_repair():
    delta = np.zeros(14)
    delta[4], delta[10] = 2., 3.
    mask = np.zeros(20, dtype=bool)
    first = preview(snapshot(), mode='bias_projected', frequency_hz=80, received=mask, steps=20)
    second = preview(snapshot(), mode='bias_projected', frequency_hz=80, received=mask, perturbation=delta, steps=20)
    np.testing.assert_array_equal(first['commands'], second['commands'])
    np.testing.assert_array_equal(first['observer_estimates'], second['observer_estimates'])
