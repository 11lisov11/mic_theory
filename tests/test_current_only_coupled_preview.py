from copy import deepcopy
from dataclasses import asdict
from unittest.mock import patch

import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from control.current_only_speed_foc import SpeedFocConfig
from control.current_only_coupled_preview import preview, local_task_check


def snapshot(delay=0):
    return dict(estimated=[.7, .05, .35, 0., 3., .01, 0., 0., 0., 0.],
        covariance=(np.eye(10)*.001).tolist(), measurement_covariance=(np.eye(2)*.0001).tolist(),
        process_density=[1e-5]*10,
        nominal=asdict(ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)),
        config=asdict(SpeedFocConfig(speed_bandwidth=80., load_feedforward=True,
            torque_limit=.6, current_limit=1.25)), current_integral=[0., 0.], speed_integral=0.,
        speed_reference=3., vdc=325., time_s=.8, prediction_limit=1.25, delay_steps=delay)


@pytest.mark.parametrize('delay,expected', [(0, list(range(1, 8))), (3, list(range(5)))])
def test_current_samples_corrected_once_at_original_indices(delay, expected):
    result = preview(snapshot(delay), frequency_hz=80, steps=8)
    assert result['failure'] is None
    assert result['corrected_indices'] == expected
    assert result['completed_steps'] == 8
    assert result['replay_steps'] == len(expected)*delay


def test_hypothetical_speed_parameters_and_bias_cannot_reach_policy_without_currents():
    source = snapshot()
    untouched = deepcopy(source)
    mask = np.zeros(20, dtype=bool)
    first = preview(source, frequency_hz=80, received=mask, steps=20)
    delta = np.zeros(14)
    delta[4], delta[6], delta[10], delta[12] = 2., .02, .1, .01
    source['true_speed'] = 99999
    source['true_angle'] = -99999
    second = preview(source, frequency_hz=80, received=mask, perturbation=delta, steps=20)
    assert first['failure'] is second['failure'] is None
    np.testing.assert_array_equal(first['commands'], second['commands'])
    np.testing.assert_array_equal(first['observer_estimates'], second['observer_estimates'])
    assert not np.allclose(first['hypothetical_states'], second['hypothetical_states'])
    assert {k: source[k] for k in untouched} == untouched


def test_current_offset_does_not_directly_force_hypothetical_model():
    delta = np.zeros(14)
    delta[12:14] = [.1, -.1]
    mask = np.zeros(10, dtype=bool)
    first = preview(snapshot(), frequency_hz=40, received=mask, steps=10)
    second = preview(snapshot(), frequency_hz=40, received=mask, perturbation=delta, steps=10)
    np.testing.assert_array_equal(first['hypothetical_states'], second['hypothetical_states'])


def test_point_model_and_observer_agree_without_model_or_measurement_perturbations():
    result = preview(snapshot(), frequency_hz=80, steps=20)
    assert result['failure'] is None
    np.testing.assert_allclose(result['hypothetical_states'], result['observer_estimates'][:, :6], atol=1e-10)


@pytest.mark.parametrize('frequency', [10, 40, 80])
def test_whole_cycle_budget_and_current_projection_are_recomputed(frequency):
    result = preview(snapshot(), frequency_hz=frequency)
    assert result['failure'] is None
    assert result['completed_steps'] == 1000
    assert result['filter_calls'] == 1000
    assert result['flux_reference_norm_budget_wb2s'] == pytest.approx(.1*(.35*.05)**2/2, abs=1e-14)


@pytest.mark.parametrize('change', [dict(delay_steps=4), dict(delay_steps=True), dict(time_s=.80001),
    dict(vdc=0), dict(current_integral=[0.]), dict(process_density=[-1.]*10),
    dict(covariance=(-np.eye(10)).tolist()), dict(measurement_covariance=[[1., 2.], [2., 1.]])])
def test_invalid_snapshot_rejected(change):
    source = snapshot()
    source.update(change)
    with pytest.raises(ValueError):
        preview(source, frequency_hz=80, steps=8)


def test_invalid_noise_mask_and_scale_rejected():
    with pytest.raises(ValueError):
        preview(snapshot(), frequency_hz=80, received=np.ones(8), steps=8)
    with pytest.raises(ValueError):
        preview(snapshot(), frequency_hz=80, noise=np.zeros((7, 2)), steps=8)
    with pytest.raises(ValueError):
        local_task_check(snapshot(), scales=np.zeros(14), steps=8)


def test_changed_branch_rejects_even_converged_local_map():
    def fake(source, **kwargs):
        delta = kwargs.get('perturbation', np.zeros(14))
        states = np.zeros((2, 6))
        states[:, 2], states[:, 4] = .35, delta[4]
        branches = np.zeros((2, 4), dtype=int)
        branches[0, 0] = int(np.any(delta))
        return dict(failure=None, completed_steps=2, hypothetical_peak_current_a=.7,
            hypothetical_states=states, branches=branches)
    with patch('control.current_only_coupled_preview.preview', fake):
        result = local_task_check(snapshot(), scales=np.ones(14), steps=2)
    assert len(result['coordinates']) == 14
    assert all(r['branch_changed'] and r['converged'] and not r['local_map_usable'] for r in result['coordinates'])


def test_failed_baseline_is_not_an_accepted_local_map():
    with patch('control.current_only_coupled_preview.preview', return_value=dict(
        failure='infeasible', completed_steps=0, hypothetical_peak_current_a=2.)):
        result = local_task_check(snapshot(), scales=np.ones(14), steps=2)
    assert result['failure'] == 'infeasible'
    assert result['coordinates'] == []
