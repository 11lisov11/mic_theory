import numpy as np
import pytest

from control.phase_balanced_innovation import phase_statistics, PhaseBalancedInnovation, phase_run_score
from tools.study_phase_balanced_innovation import prerequisites, instrument, synthetic_trial
from tools.study_current_innovation_symmetry import instrument as old_instrument
from control.current_only_induction_ekf import ObserverMotor


def phase_grid():
    return np.arange(100)*(2*np.pi/100)


@pytest.mark.parametrize('harmonic', (1, 3, 5, 9))
def test_antipodal_odd_signal_cancels_on_paired_nodes(harmonic):
    p = phase_grid()
    r = phase_statistics(estimated_phase=p, whitened_innovation=np.column_stack((np.cos(harmonic*p), np.sin(harmonic*p))))
    assert r['accepted'] and r['phase_dc_norm'] < 1e-14 and r['paired_even_rms'] < 1e-14


def test_constant_recovered_and_even_harmonic_not_mistaken_for_odd():
    p = phase_grid()
    dc = [.2, -.1]
    r = phase_statistics(estimated_phase=p, whitened_innovation=np.tile(dc, (100, 1)))
    np.testing.assert_allclose(r['phase_dc_vector'], dc, atol=1e-14)
    even = phase_statistics(estimated_phase=p, whitened_innovation=np.column_stack((np.cos(2*p), np.sin(2*p))))
    assert even['phase_dc_norm'] < 1e-14 and even['paired_even_rms'] > .99 and even['paired_odd_rms'] < 1e-14


def test_counterexample_improves_and_all_registered_conditional_bounds_hold():
    result = prerequisites()
    assert result['prerequisites_passed'] and len(result['synthetic_rows']) == 32
    assert result['artifact_error_ratio'] < .1
    assert result['counterexample']['old_vector_error'] == pytest.approx(.3, abs=2e-7)


@pytest.mark.parametrize('strength', [0., .3, .6, .85])
def test_anisotropic_higher_harmonic_interpolation_bound(strength):
    r = np.array([[.0001, .00012], [.00012, .0009]])
    trial = synthetic_trial(9, strength, [.2, -.1], r)
    assert trial['bound_passed']


def test_wrap_rotation_reverse_and_duplicate_phases_preserve_integral():
    p = phase_grid()
    values = np.column_stack((.2+np.cos(3*p), -.1+np.sin(3*p)))
    first = phase_statistics(estimated_phase=p, whitened_innovation=values)
    for phase, z in ((p+2*np.pi, values), (p[::-1], values[::-1]),
                     (p+.63, values), (np.tile(p, 2), np.tile(values, (2, 1)))):
        new = phase_statistics(estimated_phase=phase, whitened_innovation=z)
        np.testing.assert_allclose(new['phase_dc_vector'], first['phase_dc_vector'], atol=1e-14)


def test_inadequate_coverage_and_samples_abstain_not_zero():
    for phase in (np.zeros(100), np.linspace(0., .3, 100), phase_grid()[:30]):
        r = phase_statistics(estimated_phase=phase, whitened_innovation=np.ones((len(phase), 2)))
        assert not r['accepted'] and r['phase_dc_norm'] is None


def test_unresolved_odd_harmonic_is_not_magically_identified():
    r = prerequisites()['unresolved_alias']
    assert r['phase']['accepted'] and r['phase']['phase_dc_norm'] == pytest.approx(1.)
    assert r['known_bound'] > 1.


@pytest.mark.parametrize('index', (0, 1))
def test_temporal_and_phase_errors_require_additional_bounds(index):
    s = prerequisites()['stress'][index]
    assert s['phase']['accepted'] and s['bound_passed']
    assert s['phase']['phase_dc_norm'] > 1e-5


def test_bounded_node_contamination_adds_at_most_its_norm():
    p = phase_grid()
    clean = np.column_stack((np.cos(3*p), np.sin(3*p)))
    contamination = .07*np.column_stack((np.cos(2*p)+.1, np.sin(2*p)))
    first = phase_statistics(estimated_phase=p, whitened_innovation=clean)
    second = phase_statistics(estimated_phase=p, whitened_innovation=clean+contamination)
    error = np.linalg.norm(np.array(second['phase_dc_vector'])-first['phase_dc_vector'])
    assert error <= np.max(np.linalg.norm(contamination, axis=1))+1e-14


def test_partial_window_and_truth_interface_rejected():
    obs = PhaseBalancedInnovation(np.eye(2))
    kwargs = dict(sample_index=0, received_index=0, measured_current=[1., 1.],
        prior_current=[0., 0.], prior_flux=[.35, 0.])
    with pytest.raises(TypeError):
        obs.observe(**kwargs, true_angle=0.)
    for k, p in enumerate(phase_grid()[:60]*100/60):
        obs.observe(**dict(kwargs, sample_index=k*10, received_index=k*10,
            prior_flux=[.35*np.cos(p), .35*np.sin(p)]))
    obs.finish(received_index=600)
    assert obs.phase_windows[0]['reason'] == 'incomplete_window'
    assert obs.phase_windows[0]['phase_dc_norm'] is None


def test_duplicate_or_missing_score_windows_and_coverage_not_ignored():
    windows = [dict(start_s=.1*k, end_s=.1*(k+1), accepted=True, phase_dc_norm=1.) for k in range(8, 25)]
    assert phase_run_score(windows)['score'] == 1.
    assert not phase_run_score(windows[:-1]+windows[:1])['eligible']
    for w in windows[:4]:
        w.update(accepted=False, phase_dc_norm=None)
    assert phase_run_score(windows)['score'] is None


def test_shared_delayed_history_and_controller_identical():
    motor = ObserverMotor(7.8, 20., .485, .484, .482, .00015, .0001, 1)
    old = old_instrument(motor, 108200, 'composite', 'constant', duration=.004)
    new = instrument(motor, 108200, 'composite', 'constant', duration=.004)
    assert new['old_windows'] == old['windows'] and new['old_diagnostic'] == old['diagnostic']
    for key in old['row']:
        if 'runtime' not in key and 'latency' not in key:
            assert old['row'][key] == new['row'][key], key


@pytest.mark.parametrize('phase,z', [(np.zeros((2, 2)), np.zeros((2, 2))),
    ([np.nan], [[0., 0.]]), ([0.], [[np.inf, 0.]]), ([0.], [[0.]])])
def test_invalid_samples_fail_closed(phase, z):
    with pytest.raises(ValueError):
        phase_statistics(estimated_phase=phase, whitened_innovation=z)
