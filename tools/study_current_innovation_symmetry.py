"""Instrument frozen training-only loops without altering command or estimator."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import time
from unittest.mock import patch

import numpy as np

from control.current_innovation_symmetry import InnovationSymmetry, run_score
from control.timestamped_current_observer import TimestampedCurrentObserver
from tools.study_voltage_bias_full_loop import (
    run_trial, digest, ROOT, CASES, DISTORTIONS, SEEDS,
)
from tools.study_current_only_speed_loop import nominal_motor, DEFAULT_BUNDLE
from tools.analyze_voltage_bias_full_loop import sign_test, holm

PARENT = ROOT/'experiments/voltage_bias_full_loop/fresh_training_phase_matched_20261006/results.json'
PARENT_SHA = '95f9e609c1e93a47f0104afd0885c434975ace51546a44013c533cd8e0fa2f71'
METRICS = ('tracking_mae_rad_s', 'estimation_mae_rad_s', 'peak_current_a',
    'copper_energy_j', 'command_voltage_norm_integral_v2s', 'steady_torque_std_nm',
    'criterion_breach_steps', 'flux_reference_norm_budget_wb2s')


def instrument(nominal, seed, case, distortion, *, duration=2.5):
    diagnostics = []
    original = TimestampedCurrentObserver.correct
    def capture(replay, current, sample_index):
        if not diagnostics:
            diagnostics.append(InnovationSymmetry(replay.observer.r.copy()))
        prior, _ = replay.priors[sample_index]
        diagnostics[0].observe(sample_index=sample_index, received_index=replay.index,
            measured_current=current, prior_current=prior[:2], prior_flux=prior[2:4])
        return original(replay, current, sample_index)
    with patch.object(TimestampedCurrentObserver, 'correct', capture):
        row, _ = run_trial(nominal, seed, case, distortion, 'joint10', duration=duration)
    windows = diagnostics[0].finish(received_index=row['completed_steps']) if diagnostics else []
    score = run_score(windows)
    if row['failure'] is not None or row['completed_steps'] != 25000:
        score.update(eligible=False, score=None, supplemental_even_fraction=None)
    return dict(row=row, windows=windows, diagnostic=score)


def execute(job):
    return instrument(**job)


def pairwise_auc(positive, negative):
    a, b = np.asarray(positive, dtype=float), np.asarray(negative, dtype=float)
    if a.shape != (6,) or b.shape != (6,) or not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):
        raise ValueError('six complete seed scores per condition required')
    return float(np.mean((a[:, None] > b[None, :])+ .5*(a[:, None] == b[None, :])))


def summarize(trials):
    expected = {(c, d, s) for c in CASES for d in DISTORTIONS for s in SEEDS}
    keys = [(t['row']['scenario'], t['row']['distortion'], t['row']['seed']) for t in trials]
    if len(keys) != 72 or set(keys) != expected:
        raise ValueError('all72 unique registered jobs including failures required')
    lookup = {k: t for k, t in zip(keys, trials)}
    cells, primary = [], []
    for case in CASES:
        groups = {d: [lookup[case, d, s] for s in SEEDS] for d in DISTORTIONS}
        eligible = all(t['diagnostic']['eligible'] and t['identity_matched']
            and t['row']['failure'] is None and t['row']['completed_steps'] == 25000
            for g in groups.values() for t in g)
        scores = {d: [t['diagnostic']['score'] for t in g] for d, g in groups.items()}
        differences = [max(scores['none'][i], scores['current_sign'][i])-scores['constant'][i]
            for i in range(6)] if eligible else None
        cell = dict(scenario=case, eligible=eligible, scores=scores, paired_joint_differences=differences,
            auc_against_none=pairwise_auc(scores['constant'], scores['none']) if eligible else None,
            auc_against_current_sign=pairwise_auc(scores['constant'], scores['current_sign']) if eligible else None,
            accepted_windows={d: [t['diagnostic']['accepted_windows'] for t in g] for d, g in groups.items()})
        cells.append(cell)
        if case in ('parameter_drift', 'composite'):
            primary.append(dict(scenario=case, eligible=eligible,
                test=sign_test(differences) if eligible else None, paired_joint_differences=differences))
    adjusted = holm([p['test']['p_one_sided'] for p in primary]) if all(p['eligible'] for p in primary) else [None, None]
    for p, adj in zip(primary, adjusted):
        p['holm_adjusted_p'] = adj
    gates = dict(all_identity_matched=all(t['identity_matched'] for t in trials),
        all_complete=all(t['row']['failure'] is None and t['row']['completed_steps'] == 25000 for t in trials),
        all_coverage_eligible=all(t['diagnostic']['eligible'] for t in trials),
        primary_exploratory_separation=all(p['holm_adjusted_p'] is not None and p['holm_adjusted_p'] <= .05 for p in primary),
        all_case_auc=all(c['eligible'] and c['auc_against_none'] >= .75 and c['auc_against_current_sign'] >= .75 for c in cells))
    return dict(cells=cells, primary=primary, gates=gates, diagnostic_gate_passed=all(gates.values()),
        training_only=True, new_seed_clusters=0, final_holdout_opened=False,
        controller_improvement_claim=False, novelty_claim=False, hardware_claim=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--jobs', default=8, type=int)
    args = parser.parse_args()
    if args.jobs < 1 or args.out.exists():
        parser.error('fresh directory and positive worker count required')
    parent = json.loads(PARENT.read_text(encoding='utf-8'))
    if digest(PARENT) != PARENT_SHA or any(digest(p) != h for p, h in parent['source_sha256'].items()):
        raise RuntimeError('frozen raw or dependencies changed')
    if digest(DEFAULT_BUNDLE) != parent['bundle_sha256']:
        raise RuntimeError('prior bundle changed')
    hashes = dict(parent['source_sha256'])
    for rel in ('control/current_innovation_symmetry.py', 'tools/study_current_innovation_symmetry.py',
                'tests/test_current_innovation_symmetry.py', 'docs/current_innovation_symmetry_protocol.md'):
        hashes[str(ROOT/rel)] = digest(ROOT/rel)
    nominal = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding='utf-8')))
    jobs = [dict(nominal=nominal, seed=s, case=c, distortion=d) for c in CASES for d in DISTORTIONS for s in SEEDS]
    args.out.mkdir(parents=True)
    started = time.perf_counter()
    trials = []
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for trial in pool.map(execute, jobs):
            row = trial['row']
            old = next(r for r in parent['rows'] if all(r[k] == row[k] for k in ('seed', 'scenario', 'distortion', 'mode')))
            matched = row['failure'] is None and old['failure'] is None and row['completed_steps'] == old['completed_steps'] == 25000
            matched = matched and all(row[k] is not None and old[k] is not None and np.isclose(row[k], old[k], rtol=1e-9, atol=1e-10) for k in METRICS)
            trial['identity_matched'] = bool(matched)
            if not matched:
                trial['diagnostic'].update(eligible=False, score=None, supplemental_even_fraction=None)
            trials.append(trial)
            if len(trials)%12 == 0:
                print(f'{len(trials)}/72; identity failures={sum(not t["identity_matched"] for t in trials)}', flush=True)
    if any(digest(p) != h for p, h in hashes.items()) or digest(DEFAULT_BUNDLE) != parent['bundle_sha256']:
        raise RuntimeError('sources changed during diagnostic')
    result = dict(trials=trials, summary=summarize(trials), source_sha256=hashes,
        bundle_sha256=parent['bundle_sha256'], parent_raw_sha256=PARENT_SHA,
        runtime_s=time.perf_counter()-started, contract='consumed training seeds only; no control changes')
    (args.out/'results.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps(result['summary']), flush=True)


if __name__ == '__main__':
    main()
