"""Shared-history phase-balancing prerequisite; consumed training seeds only."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import time
from unittest.mock import patch

import numpy as np

from control.phase_balanced_innovation import PhaseBalancedInnovation, phase_run_score, phase_statistics
from control.current_innovation_symmetry import InnovationSymmetry, run_score
from control.timestamped_current_observer import TimestampedCurrentObserver
from tools.study_current_innovation_symmetry import summarize, METRICS
from tools.study_voltage_bias_full_loop import run_trial, digest, ROOT, CASES, DISTORTIONS, SEEDS
from tools.study_current_only_speed_loop import nominal_motor, DEFAULT_BUNDLE, calibrated_covariance

PARENT = ROOT/'experiments/current_innovation_symmetry/training_diagnostic_20261006/results.json'
PARENT_SHA = '69f2789718b7fbf5a1c5081f066904affb66bbcfd0a86f5a0e64e1d89435da7e'


def synthetic_trial(harmonic, strength, dc, covariance):
    grid = np.linspace(-np.pi, np.pi, 40001)
    cdf = (grid+np.pi+strength*np.sin(harmonic*grid)/harmonic)/(2*np.pi)
    phi = np.interp((np.arange(100)+.5)/100, cdf, grid)
    old = InnovationSymmetry(covariance)
    dc = np.asarray(dc, dtype=float)
    residual = dc+np.column_stack((np.cos(harmonic*phi), .3*np.sin(harmonic*phi)))
    flux = .35*np.column_stack((np.cos(phi), np.sin(phi)))
    for k in range(100):
        old.observe(sample_index=k*10, received_index=k*10, measured_current=residual[k],
            prior_current=[0., 0.], prior_flux=flux[k])
    old_result = old.finish(received_index=1000)[0]
    whitened = residual@old.whitening.T
    result = phase_statistics(estimated_phase=phi, whitened_innovation=whitened)
    design = np.column_stack((np.ones(100), np.cos(phi), np.sin(phi)))
    old_dc = np.linalg.lstsq(design, whitened, rcond=None)[0][0]
    truth = old.whitening@dc
    h = harmonic**2*float(np.linalg.norm(old.whitening, ord=2))
    error = float(np.linalg.norm(np.asarray(result['phase_dc_vector'])-truth)) if result['accepted'] else None
    return dict(harmonic=harmonic, density_strength=strength, evaluated_dc=dc.tolist(),
        old_accepted=old_result['accepted'], old_vector_error=float(np.linalg.norm(old_dc-truth)),
        phase_vector_error=error, known_curvature_bound=h,
        integrated_error_bound=h*result['interpolation_bound_factor'], phase=result,
        bound_passed=result['accepted'] and error <= h*result['interpolation_bound_factor']+1e-10)


def prerequisites():
    r = calibrated_covariance('anisotropic_noise', 'full_covariance_ekf')
    rows = [synthetic_trial(n, c, dc, r) for n in (1, 3, 5, 9)
        for c in (0., .3, .6, .85) for dc in ([0., 0.], [.2, -.1])]
    counterexample = synthetic_trial(3, .6, [0., 0.], np.eye(2))
    ratio = counterexample['phase_vector_error']/counterexample['old_vector_error']
    phi = np.tile(np.arange(13)*(2*np.pi/13), 8)
    alias = phase_statistics(estimated_phase=phi,
        whitened_innovation=np.column_stack((np.cos(13*phi), np.zeros(len(phi)))))
    grid = np.linspace(-np.pi, np.pi, 40001)
    cdf = (grid+np.pi+.6*np.sin(3*grid)/3)/(2*np.pi)
    true_phase = np.interp((np.arange(100)+.5)/100, cdf, grid)
    amplitude = 1.+.04*np.arange(100)/99
    varying = phase_statistics(estimated_phase=true_phase,
        whitened_innovation=np.column_stack((amplitude*np.cos(3*true_phase), np.zeros(100))))
    warped = phase_statistics(estimated_phase=true_phase+.05*np.sin(3*true_phase),
        whitened_innovation=np.column_stack((np.cos(3*true_phase), np.zeros(100))))
    stress = [dict(name='4percent_amplitude_ramp', phase=varying, known_extra_bound=.04),
        dict(name='estimated_phase_warp_0.05rad', phase=warped, known_extra_bound=3*.05)]
    for s in stress:
        s['conditional_bound'] = 9*s['phase']['interpolation_bound_factor']+s['known_extra_bound']
        s['bound_passed'] = s['phase']['accepted'] and s['phase']['phase_dc_norm'] <= s['conditional_bound']+1e-10
    return dict(synthetic_rows=rows, counterexample=counterexample, artifact_error_ratio=ratio,
        unresolved_alias=dict(harmonic=13, phase=alias, true_uniform_dc=[0., 0.],
            known_bound=169*alias['interpolation_bound_factor']),
        stress=stress,
        prerequisites_passed=ratio <= .1 and counterexample['bound_passed'] and all(r['bound_passed'] for r in rows)
            and all(s['bound_passed'] for s in stress))


def instrument(nominal, seed, case, distortion, *, duration=2.5):
    collectors = []
    original = TimestampedCurrentObserver.correct
    def capture(replay, current, sample_index):
        if not collectors:
            collectors.append(PhaseBalancedInnovation(replay.observer.r.copy()))
        prior, _ = replay.priors[sample_index]
        collectors[0].observe(sample_index=sample_index, received_index=replay.index,
            measured_current=current, prior_current=prior[:2], prior_flux=prior[2:4])
        return original(replay, current, sample_index)
    with patch.object(TimestampedCurrentObserver, 'correct', capture):
        row, _ = run_trial(nominal, seed, case, distortion, 'joint10', duration=duration)
    old_windows = collectors[0].finish(received_index=row['completed_steps']) if collectors else []
    windows = collectors[0].phase_windows if collectors else []
    old_score, score = run_score(old_windows), phase_run_score(windows)
    if row['failure'] is not None or row['completed_steps'] != 25000:
        old_score.update(eligible=False, score=None, supplemental_even_fraction=None)
        score.update(eligible=False, score=None)
    return dict(row=row, windows=windows, old_windows=old_windows,
        diagnostic=score, old_diagnostic=old_score)


def execute(job):
    return instrument(**job)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--jobs', default=8, type=int)
    args = parser.parse_args()
    if args.jobs < 1 or args.out.exists():
        parser.error('fresh directory and positive workers required')
    parent = json.loads(PARENT.read_text(encoding='utf-8'))
    if digest(PARENT) != PARENT_SHA or any(digest(p) != h for p, h in parent['source_sha256'].items()):
        raise RuntimeError('frozen sources/raw changed')
    if digest(DEFAULT_BUNDLE) != parent['bundle_sha256']:
        raise RuntimeError('prior bundle changed')
    hashes = dict(parent['source_sha256'])
    for rel in ('control/phase_balanced_innovation.py', 'tools/study_phase_balanced_innovation.py',
        'tests/test_phase_balanced_innovation.py', 'docs/phase_balanced_innovation_protocol.md'):
        hashes[str(ROOT/rel)] = digest(ROOT/rel)
    args.out.mkdir(parents=True)
    started = time.perf_counter()
    pre = prerequisites()
    (args.out/'prerequisite.json').write_text(json.dumps(pre, indent=2, allow_nan=False), encoding='utf-8')
    if not pre['prerequisites_passed']:
        raise RuntimeError('synthetic preregistered prerequisite failed: no motor replay')
    nominal = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding='utf-8')))
    jobs = [dict(nominal=nominal, seed=s, case=c, distortion=d) for c in CASES for d in DISTORTIONS for s in SEEDS]
    trials = []
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for trial in pool.map(execute, jobs):
            row = trial['row']
            old = next(t for t in parent['trials'] if all(t['row'][k] == row[k] for k in ('seed', 'scenario', 'distortion', 'mode')))
            matched = row['failure'] is None and old['row']['failure'] is None and row['completed_steps'] == old['row']['completed_steps'] == 25000
            matched = matched and all(row[k] is not None and old['row'][k] is not None and np.isclose(row[k], old['row'][k], rtol=1e-9, atol=1e-10) for k in METRICS)
            window_match = trial['old_windows'] == old['windows'] and trial['old_diagnostic'] == old['diagnostic']
            trial['historical_metrics_matched'], trial['old_diagnostic_matched'] = bool(matched), window_match
            trial['identity_matched'] = bool(matched and window_match)
            if not trial['identity_matched']:
                trial['diagnostic'].update(eligible=False, score=None)
            trials.append(trial)
            if len(trials)%12 == 0:
                print(f'{len(trials)}/72; identity failures{sum(not t["identity_matched"] for t in trials)}', flush=True)
    if any(digest(p) != h for p, h in hashes.items()) or digest(DEFAULT_BUNDLE) != parent['bundle_sha256']:
        raise RuntimeError('sources/bundle changed during replay')
    result = dict(trials=trials, summary=summarize(trials), source_sha256=hashes,
        bundle_sha256=parent['bundle_sha256'], parent_raw_sha256=PARENT_SHA,
        prerequisite_sha256=digest(args.out/'prerequisite.json'), runtime_s=time.perf_counter()-started,
        contract='consumed training seeds; shared current-prior diagnostics; unchanged controller')
    (args.out/'results.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps(result['summary']), flush=True)


if __name__ == '__main__':
    main()
