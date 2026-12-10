from copy import deepcopy
from itertools import product

import numpy as np
import pytest

from control.current_only_induction_ekf import ObserverMotor
from control.leakage_adaptive_induction_ekf import LeakageAdaptiveInductionEKF
from control.voltage_bias_induction_ekf import VoltageBiasInductionEKF
from control.voltage_bias_fixed80_foc import BiasAwareFixed80FOC
from tools.study_voltage_bias_full_loop import run_trial, distortion_vector, extra_voltage
from tools.analyze_voltage_bias_full_loop import sign_test, holm, summarize, CASES, DISTORTIONS, SEEDS, MODES


def nominal():
    return ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)


def rows():
    return [dict(scenario=c, distortion=d, seed=s, mode=m, failure=None, completed_steps=25000,
        tracking_mae_rad_s=1. if m == 'joint10' else .7, estimation_mae_rad_s=.2,
        copper_energy_j=1., command_voltage_norm_integral_v2s=1., criterion_breach_steps=0,
        peak_current_a=1., solver_unsuccessful_steps=0, flux_reference_norm_budget_wb2s=.000153125)
        for c, d, s, m in product(CASES, DISTORTIONS, SEEDS, MODES)]


def test_sign_test_and_two_family_holm_including_ties():
    assert sign_test([-1.]*6)['p_one_sided'] == 1/64
    assert holm([1/64, 1/64]) == [1/32, 1/32]
    assert sign_test([0.]*6)['p_one_sided'] == 1.
    assert sign_test([-1., -1., -1., 1., 0., 0.])['nontied_seeds'] == 4
    assert holm([.6, .01]) == [.6, .02]


def test_complete_seed_grid_and_failures_cannot_be_excluded():
    data = rows()
    before = deepcopy(data)
    result = summarize(data)
    assert result['full_gate_passed']
    assert data == before
    row = next(r for r in data if r['scenario'] == 'composite' and r['distortion'] == 'constant' and r['mode'] == 'bias_projected')
    row.update(failure='infeasible', completed_steps=100)
    result = summarize(data)
    assert not result['full_gate_passed']
    assert all(p['holm_adjusted_p'] is None for p in result['primary'])
    assert result['failed_trials'] == 1
    with pytest.raises(ValueError):
        summarize(data[:-1])


def test_model_mismatch_regret_and_unequal_budget_reject_primary_only_success():
    data = rows()
    for r in data:
        if r['distortion'] == 'current_sign' and r['mode'] == 'bias_projected':
            r['tracking_mae_rad_s'] = 2.
    result = summarize(data)
    assert result['gates']['primary_family_significant']
    assert not result['gates']['finite_grid_tracking_regret']
    assert not result['full_gate_passed']
    data = rows()
    data[0]['flux_reference_norm_budget_wb2s'] = 0.
    assert not summarize(data)['gates']['equal_reference_budget']


def test_distortion_is_shared_deterministic_and_evaluation_only():
    first, second = distortion_vector(108204), distortion_vector(108204)
    np.testing.assert_array_equal(first, second)
    np.testing.assert_array_equal(extra_voltage('none', [100., -100.], first), np.zeros(2))
    np.testing.assert_array_equal(extra_voltage('constant', [100., -100.], first), first)
    np.testing.assert_allclose(extra_voltage('current_sign', [.05, -.05], first), [np.tanh(1), -np.tanh(1)])


def test_zero_estimated_bias_reduces_to_identical_projected_command():
    r = np.eye(2)*.0001
    old, new = LeakageAdaptiveInductionEKF(nominal(), r), VoltageBiasInductionEKF(nominal(), r)
    old.x[:6] = [.7, .05, .35, .03, 3., .01]
    new.restore_joint10(old.x, old.p, old.q_spectral)
    first, second = BiasAwareFixed80FOC(old, mode='joint10'), BiasAwareFixed80FOC(new, mode='bias_projected')
    kwargs = dict(speed_reference=3., vdc=325., time_s=.8, dt=.0001)
    np.testing.assert_array_equal(first.command(old.x[:6], **kwargs), second.command(new.x[:6], **kwargs))


@pytest.mark.parametrize('mode', MODES)
def test_complete_from_time_zero_delayed_noisy_loop_has_no_adapter_mismatch(mode):
    row, trace = run_trial(nominal(), 108200, 'composite', 'constant', mode, duration=.002)
    assert row['failure'] is None and row['completed_steps'] == 20
    assert row['replay_steps'] > 0
    assert len(trace) == 1


@pytest.mark.parametrize('values', [(108200, 'unknown', 'none', 'joint10'),
    (108200, 'nominal', 'unknown', 'joint10'), (108200, 'nominal', 'none', 'unknown')])
def test_invalid_job_rejected(values):
    with pytest.raises(ValueError):
        run_trial(nominal(), *values)
