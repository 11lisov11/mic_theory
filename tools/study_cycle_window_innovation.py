"""Causal acquisition ablation on unchanged training loops; no live control."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import time
from unittest.mock import patch

import numpy as np

from control.cycle_window_innovation import CycleWindowInnovation, cycle_windows, cycle_score, ARMS
from control.phase_balanced_innovation import phase_run_score, phase_statistics
from control.current_innovation_symmetry import run_score
from control.timestamped_current_observer import TimestampedCurrentObserver
from tools.study_current_innovation_symmetry import METRICS, summarize
from tools.study_voltage_bias_full_loop import run_trial, digest, ROOT, CASES, DISTORTIONS, SEEDS
from tools.study_current_only_speed_loop import nominal_motor, DEFAULT_BUNDLE

PARENT = ROOT/'experiments/phase_balanced_innovation/training_replay_20261006/results.json'
PARENT_SHA = '738376512043ddeb80fe64bccee4d418eaf3007bedc731bd15337d0082be4816'


def synthetic_observations(kind):
    samples = np.arange(0, 8000, 10)
    t = samples*.0001
    phi = 2*np.pi*t/.25
    dc = np.tile([.2, -.1], (len(t), 1))
    if kind == 'step':
        dc[t >= .55, 0] += 1.
    if kind == 'temporal_alias':
        values = np.column_stack((np.cos(phi)**2, np.zeros(len(phi))))
    else:
        values = dc+np.column_stack((np.cos(3*phi), .3*np.sin(3*phi)))
    if kind == 'constant_phase':
        phi = np.zeros_like(phi)
    return [[int(k), int(k+3), float(p), float(a), float(b)] for k, p, (a, b) in zip(samples, phi, values)]


def prerequisites():
    results = {kind: cycle_windows(observations=synthetic_observations(kind), end_index=8000,
        received_index=8003) for kind in ('stable', 'step', 'temporal_alias', 'constant_phase')}
    stable = results['stable']
    stable_data = np.array(synthetic_observations('stable'))
    recent = stable_data[stable_data[:, 0] >= 7000]
    fixed = phase_statistics(estimated_phase=recent[:, 2], whitened_innovation=recent[:, 3:5])
    errors = {arm: float(np.linalg.norm(np.array(stable['arms'][arm]['phase_dc_vector'])-[.2, -.1]))
        if stable['arms'][arm]['accepted'] else None for arm in ARMS}
    passed = (not fixed['accepted'] and all(stable['arms'][a]['accepted'] and errors[a] < .01 for a in ARMS)
        and not results['step']['arms']['guarded']['accepted']
        and all(not results['constant_phase']['arms'][a]['accepted'] for a in ARMS)
        and results['temporal_alias']['arms']['guarded']['accepted'])
    return dict(results=results, fixed_100ms_stable=fixed, stable_vector_errors=errors,
        temporal_alias_hypothesis_phase_dc=[.5, 0.], temporal_alias_instantaneous_odd_phase_dc=[0., 0.],
        prerequisites_passed=passed, temporal_certification_claim=False)


def instrument(nominal, seed, case, distortion, *, duration=2.5):
    collectors = []
    original = TimestampedCurrentObserver.correct
    def capture(replay, current, sample_index):
        if not collectors:
            collectors.append(CycleWindowInnovation(replay.observer.r.copy()))
        prior, _ = replay.priors[sample_index]
        collectors[0].observe(sample_index=sample_index, received_index=replay.index,
            measured_current=current, prior_current=prior[:2], prior_flux=prior[2:4])
        return original(replay, current, sample_index)
    with patch.object(TimestampedCurrentObserver, 'correct', capture):
        row, _ = run_trial(nominal, seed, case, distortion, 'joint10', duration=duration)
    old_windows = collectors[0].finish(received_index=row['completed_steps']) if collectors else []
    phase_windows = collectors[0].phase_windows if collectors else []
    windows = collectors[0].cycle_windows if collectors else []
    old_diag, phase_diag = run_score(old_windows), phase_run_score(phase_windows)
    scores = {arm: cycle_score(windows, arm) for arm in ARMS}
    if row['failure'] is not None or row['completed_steps'] != 25000:
        old_diag.update(eligible=False, score=None, supplemental_even_fraction=None)
        phase_diag.update(eligible=False, score=None)
        for s in scores.values():
            s.update(eligible=False, score=None)
    return dict(row=row, windows=windows, phase_windows=phase_windows, old_windows=old_windows,
        old_diagnostic=old_diag, phase_diagnostic=phase_diag, diagnostics=scores,
        observations=collectors[0].observations if collectors else [])


def execute(job):
    return instrument(**job)


def analyze(trials):
    arms = {}
    for arm in ARMS:
        adapted = [dict(row=t['row'], diagnostic=t['diagnostics'][arm], identity_matched=t['identity_matched']) for t in trials]
        arms[arm] = summarize(adapted)
    slow = [t for t in trials if t['row']['scenario'] == 'slow_composite']
    acquisition = {a: dict(mean_tick_coverage=float(np.mean([t['diagnostics'][a]['coverage'] for t in slow])),
        eligible_runs=sum(t['diagnostics'][a]['eligible'] for t in slow), registered_runs=len(slow)) for a in ARMS}
    acquisition_gate = all(x['registered_runs'] == 18 and x['mean_tick_coverage'] >= .5 for x in acquisition.values())
    return dict(arms=arms, slow_acquisition=acquisition, acquisition_gate_passed=acquisition_gate,
        full_diagnostic_gate_passed=acquisition_gate and all(s['diagnostic_gate_passed'] for s in arms.values()),
        new_seed_clusters=0, final_holdout_opened=False, controller_improvement_claim=False,
        temporal_certification_claim=False, novelty_claim=False, hardware_claim=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--jobs', default=8, type=int)
    args = parser.parse_args()
    if args.jobs < 1 or args.out.exists():
        parser.error('fresh directory/positive worker count required')
    parent = json.loads(PARENT.read_text(encoding='utf-8'))
    if digest(PARENT) != PARENT_SHA or any(digest(p) != h for p, h in parent['source_sha256'].items()) or digest(DEFAULT_BUNDLE) != parent['bundle_sha256']:
        raise RuntimeError('frozen source/prior/raw changed')
    hashes = dict(parent['source_sha256'])
    for rel in ('control/cycle_window_innovation.py', 'tools/study_cycle_window_innovation.py',
        'tests/test_cycle_window_innovation.py', 'docs/cycle_window_innovation_protocol.md'):
        hashes[str(ROOT/rel)] = digest(ROOT/rel)
    args.out.mkdir(parents=True)
    started = time.perf_counter()
    pre = prerequisites()
    (args.out/'prerequisite.json').write_text(json.dumps(pre, indent=2, allow_nan=False), encoding='utf-8')
    if not pre['prerequisites_passed']:
        raise RuntimeError('preregistered toy prerequisite failed; no motor replay')
    nominal = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding='utf-8')))
    jobs = [dict(nominal=nominal, seed=s, case=c, distortion=d) for c in CASES for d in DISTORTIONS for s in SEEDS]
    trials, observations = [], []
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for trial in pool.map(execute, jobs):
            row = trial['row']
            old = next(t for t in parent['trials'] if all(t['row'][k] == row[k] for k in ('seed', 'scenario', 'distortion', 'mode')))
            metrics = row['failure'] is None and old['row']['failure'] is None and row['completed_steps'] == old['row']['completed_steps'] == 25000
            metrics = metrics and all(row[k] is not None and old['row'][k] is not None and np.isclose(row[k], old['row'][k], rtol=1e-9, atol=1e-10) for k in METRICS)
            windows = trial['phase_windows'] == old['windows'] and trial['phase_diagnostic'] == old['diagnostic']
            windows = windows and trial['old_windows'] == old['old_windows'] and trial['old_diagnostic'] == old['old_diagnostic']
            trial.update(historical_metrics_matched=bool(metrics), old_diagnostics_matched=bool(windows), identity_matched=bool(metrics and windows))
            if not trial['identity_matched']:
                for d in trial['diagnostics'].values():
                    d.update(eligible=False, score=None)
            observations.append(dict(seed=row['seed'], scenario=row['scenario'], distortion=row['distortion'],
                observations=trial.pop('observations')))
            trials.append(trial)
            if len(trials)%12 == 0:
                print(f'{len(trials)}/72; identity failures{sum(not t["identity_matched"] for t in trials)}', flush=True)
    if any(digest(p) != h for p, h in hashes.items()) or digest(DEFAULT_BUNDLE) != parent['bundle_sha256']:
        raise RuntimeError('source/prior changed during replay')
    obs_path = args.out/'observations.json'
    obs_path.write_text(json.dumps(dict(columns=['sample_index', 'received_index', 'estimated_flux_phase',
        'whitened_current_innovation_alpha', 'whitened_current_innovation_beta'], trials=observations),
        allow_nan=False, separators=(',', ':')), encoding='utf-8')
    result = dict(trials=trials, summary=analyze(trials), source_sha256=hashes,
        bundle_sha256=parent['bundle_sha256'], parent_raw_sha256=PARENT_SHA,
        observations_sha256=digest(obs_path), prerequisite_sha256=digest(args.out/'prerequisite.json'),
        runtime_s=time.perf_counter()-started, contract='current-only causal acquisition; consumed seeds; identical controller')
    (args.out/'results.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps(dict(slow=result['summary']['slow_acquisition'], full_gate=result['summary']['full_diagnostic_gate_passed'])), flush=True)


if __name__ == '__main__':
    main()
