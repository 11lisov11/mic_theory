"""Registered fixed80 joint10/joint12 observer and projection ablation."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import time

import numpy as np

from control.bias_aware_coupled_preview import preview, MODES
from control.current_only_induction_ekf import ObserverMotor
from control.leakage_adaptive_induction_ekf import motor_from_logs
from control.coupled_finite_belief import latent_cubature, estimation_risk, aggregate_points
from tools.verify_voltage_bias_transition import check_anchor

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'experiments/current_only_coupled_preview/finite_belief_20261006/results.json'
CAPTURES = ROOT/'experiments/current_only_coupled_preview/prerequisite_20261006/captures.json'
PARENT_SHA = '766f6489e879f9e5b33db9ac3674ae57d25c2206d47ca7eddf041adcb0a3537e'
CASES = ('nominal', 'parameter_drift', 'composite', 'slow_composite')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def record_preview(snapshot, mode, delta):
    result = preview(snapshot, mode=mode, frequency_hz=80, perturbation=delta)
    excluded = ('hypothetical_states', 'observer_estimates', 'commands', 'branches',
                'corrected_indices', 'controller_current_integral')
    row = {k: v for k, v in result.items() if k not in excluded}
    complete = result['failure'] is None and result['completed_steps'] == 1000
    row['risk'] = estimation_risk(result) if complete else None
    if complete:
        nominal = ObserverMotor(**snapshot['nominal'])
        motor = motor_from_logs(nominal, np.asarray(snapshot['estimated'])[6:10]+delta[6:10])
        current = result['hypothetical_states'][:, :2]
        row['hypothetical_stator_copper_j'] = float(1.5*motor.rs*np.sum(current**2)*.0001)
        row['command_voltage_norm_integral_v2s'] = float(np.sum(result['commands']**2)*.0001)
        estimates = result['observer_estimates']
        row['final_estimated_bias_v'] = estimates[-1, 10:12].tolist() if mode != 'joint10' else [0., 0.]
    else:
        row.update(hypothetical_stator_copper_j=None, command_voltage_norm_integral_v2s=None,
                   final_estimated_bias_v=None)
    return row


def execute(job):
    anchor, mode = job
    snapshot = anchor['snapshot']
    cube = latent_cubature(snapshot)
    center = record_preview(snapshot, mode, np.zeros(14))
    points = []
    for index, delta in enumerate(cube['points']):
        row = record_preview(snapshot, mode, delta)
        # Branch classification is not the primary diagnostic gate in this ablation.
        row.update(point=index, branch_changed=False, perturbation=delta.tolist())
        points.append(row)
    summary = aggregate_points(points, cube['weights'])
    for key in ('hypothetical_stator_copper_j', 'command_voltage_norm_integral_v2s'):
        summary[key] = float(sum(w*p[key] for w, p in zip(cube['weights'], points))) if summary['risk'] is not None else None
    meta = {k: anchor[k] for k in ('seed', 'scenario', 'start_step')}
    return dict(meta, mode=mode, center=center, points=points, summary=summary)


def validate_baselines(rows, parent):
    for row in rows:
        if row['mode'] != 'joint10':
            continue
        old = next(r for r in parent['rows'] if (r['seed'], r['scenario'], r['start_step'], r['frequency_hz']) ==
                   (row['seed'], row['scenario'], row['start_step'], 80))
        for new, previous in zip(row['points'], old['points']):
            if new['point'] != previous['point'] or new['failure'] != previous['failure'] or new['completed_steps'] != previous['completed_steps']:
                raise RuntimeError('baseline point identity changed')
            for key in ('hypothetical_peak_current_a', 'flux_reference_norm_budget_wb2s'):
                if not np.isclose(new[key], previous[key], rtol=1e-9, atol=1e-10):
                    raise RuntimeError(f'baseline {key} changed')
            if new['risk'] is not None:
                for key in ('speed', 'flux', 'total'):
                    if not np.isclose(new['risk'][key], previous['risk'][key], rtol=1e-9, atol=1e-10):
                        raise RuntimeError('baseline risk changed')


def summarize(rows):
    expected = {(c, s, t, m) for c in CASES for s in (108200, 108201) for t in (3500, 8000) for m in MODES}
    if len(rows) != 48 or {(r['scenario'], r['seed'], r['start_step'], r['mode']) for r in rows} != expected:
        raise ValueError('all48 unique registered cells required')
    by_case, comparisons = [], []
    for case in CASES:
        for mode in MODES:
            cells = [r for r in rows if r['scenario'] == case and r['mode'] == mode]
            healthy = all(r['summary']['risk'] is not None and r['center']['risk'] is not None for r in cells)
            by_case.append(dict(scenario=case, mode=mode,
                mean_finite_risk=float(np.mean([r['summary']['risk']['total'] for r in cells])) if healthy else None,
                mean_center_risk=float(np.mean([r['center']['risk']['total'] for r in cells])) if healthy else None,
                mean_stator_copper_j=float(np.mean([r['summary']['hypothetical_stator_copper_j'] for r in cells])) if healthy else None,
                mean_voltage_norm_integral_v2s=float(np.mean([r['summary']['command_voltage_norm_integral_v2s'] for r in cells])) if healthy else None,
                envelope_violations=sum(r['summary']['envelope_violations'] for r in cells),
                peak_current_a=max(r['summary']['max_hypothetical_current_a'] for r in cells),
                failed_points=sum(r['summary']['failed_points'] for r in cells),
                solver_unsuccessful_steps=sum(r['summary']['solver_unsuccessful_steps'] for r in cells)))
    for mode in MODES[1:]:
        ratios = []
        for case in CASES:
            ref = next(r for r in by_case if r['scenario'] == case and r['mode'] == 'joint10')
            arm = next(r for r in by_case if r['scenario'] == case and r['mode'] == mode)
            healthy = arm['mean_finite_risk'] is not None and ref['mean_finite_risk'] is not None
            ratios.append(dict(scenario=case, risk_ratio=None if not healthy else arm['mean_finite_risk']/ref['mean_finite_risk'],
                copper_ratio=None if not healthy else arm['mean_stator_copper_j']/ref['mean_stator_copper_j'],
                center_risk_increase=None if not healthy else arm['mean_center_risk']-ref['mean_center_risk']))
        subset = [r for r in by_case if r['mode'] == mode]
        baseline = [r for r in by_case if r['mode'] == 'joint10']
        comparable = all(r['risk_ratio'] is not None for r in ratios)
        gates = dict(complete=comparable,
            degraded_risk=comparable and all(r['risk_ratio'] <= .8 for r in ratios if r['scenario'] in ('parameter_drift', 'composite')),
            worst_case_risk=comparable and all(r['risk_ratio'] <= 1.1 for r in ratios),
            center_regret=comparable and all(r['center_risk_increase'] <= 1e-6 for r in ratios),
            copper=comparable and all(r['copper_ratio'] <= 1.05 for r in ratios),
            breaches=sum(r['envelope_violations'] for r in subset) <= .5*sum(r['envelope_violations'] for r in baseline),
            peak=max(r['peak_current_a'] for r in subset) <= max(r['peak_current_a'] for r in baseline),
            failures=sum(r['failed_points']+r['solver_unsuccessful_steps'] for r in subset) == 0)
        comparisons.append(dict(mode=mode, by_case=ratios, diagnostic_gates=gates, passed=all(gates.values())))
    return dict(by_case=by_case, comparisons=comparisons, new_independent_motor_seeds=0,
        confirmation_holdout_opened=False, statistical_superiority_claim=False, hardware_claim=False, novelty_claim=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=8)
    args = parser.parse_args()
    if args.jobs < 1 or (args.out/'results.json').exists() or (args.out/'derivative_check.json').exists():
        parser.error('positive workers and fresh evidence directory required')
    if digest(SOURCE) != PARENT_SHA:
        raise RuntimeError('frozen prior audit changed')
    parent = json.loads(SOURCE.read_text(encoding='utf-8'))
    if digest(CAPTURES) != parent['captures_sha256'] or any(digest(p) != h for p, h in parent['source_sha256'].items()):
        raise RuntimeError('frozen captures/sources changed')
    from tools.study_parameter_adaptive_speed import DEFAULT_BUNDLE
    from tools.study_current_only_speed_loop import load_plant_module
    if digest(DEFAULT_BUNDLE) != parent['bundle_sha256']:
        raise RuntimeError('motor prior bundle changed')
    hashes = dict(parent['source_sha256'])
    for relative in ('control/voltage_bias_induction_ekf.py', 'control/bias_aware_coupled_preview.py',
                     'tools/study_voltage_bias_observer.py', 'tools/verify_voltage_bias_transition.py',
                     'tools/verify_joint_task_derivatives.py', 'tests/test_voltage_bias_induction_ekf.py',
                     'docs/voltage_bias_observer_protocol.md'):
        hashes[str(ROOT/relative)] = digest(ROOT/relative)
    hashes[str(Path(load_plant_module().__file__))] = digest(load_plant_module().__file__)
    anchors = [a for c in json.loads(CAPTURES.read_text(encoding='utf-8')) for a in c['snapshots']]
    args.out.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        derivatives = list(pool.map(check_anchor, anchors))
        derivative_summary = dict(anchors=len(derivatives), directions=sum(len(r['directions']) for r in derivatives),
            failed_anchors=sum(not r['state_match'] for r in derivatives),
            failed_directions=sum(not d['passed'] for r in derivatives for d in r['directions']),
            maximum_error_tolerance_ratio=max(d['error_tolerance_ratio'] for r in derivatives for d in r['directions']))
        (args.out/'derivative_check.json').write_text(json.dumps(dict(summary=derivative_summary, rows=derivatives,
            source_sha256=hashes), indent=2, allow_nan=False), encoding='utf-8')
        if derivative_summary['anchors'] != 16 or derivative_summary['directions'] != 192 or derivative_summary['failed_anchors'] or derivative_summary['failed_directions']:
            raise RuntimeError('independent transition prerequisite failed; no comparison accepted')
        print(json.dumps(derivative_summary), flush=True)
        rows = []
        for row in pool.map(execute, [(a, m) for a in anchors for m in MODES]):
            rows.append(row)
            print(f'{len(rows)}/48 bias-observer cells', flush=True)
    validate_baselines(rows, parent)
    if any(digest(p) != h for p, h in hashes.items()) or digest(DEFAULT_BUNDLE) != parent['bundle_sha256']:
        raise RuntimeError('sources/bundle changed during study')
    result = dict(rows=rows, summary=summarize(rows), source_sha256=hashes, parent_raw_sha256=PARENT_SHA,
        captures_sha256=parent['captures_sha256'], bundle_sha256=parent['bundle_sha256'],
        runtime_s=time.perf_counter()-started, derivative_check_sha256=digest(args.out/'derivative_check.json'),
        contract='old-grid diagnostic ablation; fixed80; assumed constant bias; no statistical or hardware success claim')
    (args.out/'results.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps(result['summary']), flush=True)


if __name__ == '__main__':
    main()
