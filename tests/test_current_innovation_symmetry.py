from copy import deepcopy

import numpy as np
import pytest

from control.current_innovation_symmetry import InnovationSymmetry, run_score
from tools.study_current_innovation_symmetry import instrument, summarize, pairwise_auc, CASES, DISTORTIONS, SEEDS
from tools.study_voltage_bias_full_loop import run_trial
from control.current_only_induction_ekf import ObserverMotor


def nominal():
    return ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)


def synthetic(constant, cosine, sine, *, span=2*np.pi, covariance=None):
    r = np.array([[.0001, .00012], [.00012, .0009]]) if covariance is None else covariance
    detector = InnovationSymmetry(r)
    for k in range(100):
        phi = span*k/100-np.pi
        residual = constant+cosine*np.cos(phi)+sine*np.sin(phi)
        detector.observe(sample_index=k*10, received_index=k*10+3,
            measured_current=residual, prior_current=[0., 0.],
            prior_flux=.35*np.array([np.cos(phi), np.sin(phi)]))
    return detector, detector.finish(received_index=1003)[0]


def test_antipodal_harmonic_fit_with_anisotropic_whitening():
    detector, window = synthetic(np.array([.03, -.06]), np.array([.2, .1]), np.array([-.1, .2]))
    assert window['accepted'] and window['phase_bins'] == 12
    assert window['available_at_s'] >= window['end_s']
    assert window['even_norm'] == pytest.approx(np.linalg.norm(detector.whitening@[.03, -.06]), abs=1e-12)
    assert window['unexplained_rms'] < 1e-12


def test_odd_signal_does_not_fabricate_even_component():
    _, window = synthetic(np.zeros(2), np.array([.2, .1]), np.array([-.1, .2]))
    assert window['even_norm'] < 1e-12 and window['even_fraction'] < 1e-24


def test_poor_excitation_abstains_not_zero():
    _, window = synthetic(np.array([.03, -.06]), np.zeros(2), np.zeros(2), span=.2)
    assert not window['accepted'] and window['even_norm'] is None
    assert window['reason'] == 'insufficient_phase_coverage'


@pytest.mark.parametrize('r', [np.zeros((2, 2)), np.array([[1., 2.], [0., 1.]]), np.eye(3)])
def test_invalid_covariance_rejected(r):
    with pytest.raises((ValueError, np.linalg.LinAlgError)):
        InnovationSymmetry(r)


def test_chronology_and_no_truth_interface():
    diagnostic = InnovationSymmetry(np.eye(2))
    kwargs = dict(sample_index=0, received_index=3, measured_current=[0., 0.], prior_current=[0., 0.], prior_flux=[0., 0.])
    diagnostic.observe(**kwargs)
    with pytest.raises(ValueError):
        diagnostic.observe(**kwargs)
    with pytest.raises(TypeError):
        diagnostic.observe(**dict(kwargs, true_bias=[1., 1.]))
    assert diagnostic.finish(received_index=1000)[0]['reason'] == 'insufficient_samples'


def test_score_missing_windows_and_coverage_are_not_survivors():
    windows = [dict(start_s=k*.1, end_s=(k+1)*.1, accepted=True, even_norm=2., even_fraction=.5) for k in range(8, 25)]
    assert run_score(windows)['score'] == 2.
    assert not run_score(windows[:-1])['eligible']
    assert not run_score(windows[:-1]+windows[:1])['eligible']
    for window in windows[:4]:
        window.update(accepted=False, even_norm=None)
    assert run_score(windows)['score'] is None


def trials():
    return [dict(row=dict(scenario=c, distortion=d, seed=s, failure=None, completed_steps=25000),
        identity_matched=True, diagnostic=dict(eligible=True, score=3. if d == 'constant' else 1., accepted_windows=17))
        for c in CASES for d in DISTORTIONS for s in SEEDS]


def test_seed_level_family_and_strict_registry():
    data = trials()
    old = deepcopy(data)
    result = summarize(data)
    assert result['diagnostic_gate_passed'] and data == old
    assert all(p['holm_adjusted_p'] == 1/32 for p in result['primary'])
    with pytest.raises(ValueError):
        summarize(data[:-1])
    data[0]['diagnostic'].update(eligible=False, score=None)
    assert not summarize(data)['diagnostic_gate_passed']
    data = trials()
    next(t for t in data if t['row']['scenario'] == 'composite')['diagnostic'].update(eligible=False, score=None)
    assert all(p['holm_adjusted_p'] is None for p in summarize(data)['primary'])


def test_pairwise_auc_ties_and_no_missing_scores():
    assert pairwise_auc([2.]*6, [1.]*6) == 1.
    assert pairwise_auc([1.]*6, [1.]*6) == .5
    with pytest.raises(ValueError):
        pairwise_auc([None]*6, [1.]*6)


def test_instrumentation_is_readonly_and_delayed_phase_uses_prior():
    row, _ = run_trial(nominal(), 108200, 'composite', 'constant', 'joint10', duration=.004)
    result = instrument(nominal(), 108200, 'composite', 'constant', duration=.004)
    for key in row:
        if 'runtime' not in key and 'latency' not in key:
            assert result['row'][key] == row[key], key
    assert not result['diagnostic']['eligible'] and result['diagnostic']['score'] is None


def test_partial_cycle_and_reversed_receive_time_never_count_as_valid():
    detector = InnovationSymmetry(np.eye(2))
    for k in range(60):
        phase = 2*np.pi*k/60
        detector.observe(sample_index=10*k, received_index=10*k+3, measured_current=[1., 0.],
            prior_current=[0., 0.], prior_flux=[.35*np.cos(phase), .35*np.sin(phase)])
    with pytest.raises(ValueError):
        detector.finish(received_index=590)
    window = detector.finish(received_index=600)[0]
    assert not window['accepted'] and window['reason'] == 'incomplete_window'
