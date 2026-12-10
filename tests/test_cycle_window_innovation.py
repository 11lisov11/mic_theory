from copy import deepcopy

import numpy as np
import pytest

from control.cycle_window_innovation import cycle_windows, cycle_score, CycleWindowInnovation, ARMS
from tools.study_cycle_window_innovation import prerequisites, synthetic_observations, instrument, analyze
from tools.study_phase_balanced_innovation import instrument as previous_instrument
from control.current_only_induction_ekf import ObserverMotor
from tools.study_voltage_bias_full_loop import CASES, DISTORTIONS, SEEDS


def test_slow_stable_acquired_with_fixed_age_without_changing_coverage_gate():
    result = prerequisites()
    assert result['prerequisites_passed']
    assert not result['fixed_100ms_stable']['accepted']
    for a in ARMS:
        assert result['results']['stable']['arms'][a]['accepted']
        assert result['stable_vector_errors'][a] < .01
        assert result['results']['stable']['arms'][a]['oldest_age_s'] <= .601


def test_step_is_rejected_but_temporal_phase_alias_still_passes():
    result = prerequisites()
    assert not result['results']['step']['arms']['guarded']['accepted']
    assert result['results']['temporal_alias']['arms']['guarded']['accepted']
    assert result['results']['temporal_alias']['arms']['guarded']['score'] == pytest.approx(.5, abs=.002)
    assert not result['temporal_certification_claim']


@pytest.mark.parametrize('mutation', ('future', 'future_receipt', 'duplicate', 'reverse', 'nan'))
def test_causality_and_schema_fail_closed(mutation):
    data = synthetic_observations('stable')
    if mutation == 'future':
        data[-1][0] = 8000
    elif mutation == 'future_receipt':
        data[-1][1] = 8004
    elif mutation == 'duplicate':
        data[1][0] = data[0][0]
    elif mutation == 'reverse':
        data.reverse()
    else:
        data[0][-1] = np.nan
    with pytest.raises(ValueError):
        cycle_windows(observations=data, end_index=8000, received_index=8003)


def test_dropout_and_noise_never_create_future_observations():
    data = synthetic_observations('stable')[::2]
    result = cycle_windows(observations=data, end_index=8000, received_index=8003)
    assert result['available_at_s'] >= result['evaluation_end_s']
    assert result['arms']['geometry']['accepted']
    assert all(a['span_s'] <= .6 for a in result['attempts'])


def test_constant_phase_and_empty_data_abstain():
    for data in ([], synthetic_observations('constant_phase')):
        result = cycle_windows(observations=data, end_index=8000, received_index=8003)
        assert all(not result['arms'][a]['accepted'] and result['arms'][a]['score'] is None for a in ARMS)


def test_partial_window_no_truth_interface_or_out_of_order_receipt():
    observer = CycleWindowInnovation(np.eye(2))
    kw = dict(sample_index=0, received_index=3, measured_current=[0., 0.], prior_current=[0., 0.], prior_flux=[.35, 0.])
    with pytest.raises(TypeError):
        observer.observe(**kw, true_angle=0.)
    observer.observe(**kw)
    observer.finish(received_index=10)
    assert all(not observer.cycle_windows[0]['arms'][a]['accepted'] for a in ARMS)
    assert all(observer.cycle_windows[0]['arms'][a]['reason'] == 'incomplete_window' for a in ARMS)


def test_read_only_shared_delayed_history():
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    old = previous_instrument(motor, 108200, 'composite', 'constant', duration=.004)
    new = instrument(motor, 108200, 'composite', 'constant', duration=.004)
    assert new['old_windows'] == old['old_windows'] and new['phase_windows'] == old['windows']
    assert new['old_diagnostic'] == old['old_diagnostic'] and new['phase_diagnostic'] == old['diagnostic']
    for key in old['row']:
        if 'runtime' not in key and 'latency' not in key:
            assert old['row'][key] == new['row'][key]


def test_missing_ticks_and_survivors_do_not_produce_scores():
    window = dict(arms={a: dict(accepted=True, score=1., span_s=.2, oldest_age_s=.2003) for a in ARMS})
    windows = [dict(deepcopy(window), start_s=k*.1, end_s=(k+1)*.1) for k in range(8, 25)]
    assert cycle_score(windows, 'guarded')['score'] == 1.
    assert not cycle_score(windows[:-1], 'guarded')['eligible']
    for w in windows[:4]:
        w['arms']['guarded'].update(accepted=False, score=None)
    assert cycle_score(windows, 'guarded')['score'] is None


def test_analyzer_retains_all_registry_cases_and_no_survivor_test():
    trials = [dict(row=dict(scenario=c, distortion=d, seed=s, failure=None, completed_steps=25000),
        identity_matched=True, diagnostics={a: dict(eligible=True, score=3. if d == 'constant' else 1.,
            accepted_windows=17, coverage=1.) for a in ARMS}) for c in CASES for d in DISTORTIONS for s in SEEDS]
    result = analyze(trials)
    assert result['full_diagnostic_gate_passed']
    assert not result['temporal_certification_claim']
    with pytest.raises(ValueError):
        analyze(trials[:-1])
    next(t for t in trials if t['row']['scenario'] == 'parameter_drift')['diagnostics']['guarded'].update(eligible=False, score=None)
    assert all(p['holm_adjusted_p'] is None for p in analyze(trials)['arms']['guarded']['primary'])
