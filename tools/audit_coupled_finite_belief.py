"""100ms CURRENT-only coupled previews over an assumed finite joint prior."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import time

import numpy as np

from control.current_only_coupled_preview import preview
from control.coupled_finite_belief import latent_cubature, estimation_risk, aggregate_points

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'experiments/current_only_coupled_preview/prerequisite_20261006'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def execute(job):
    anchor, frequency = job
    snapshot = anchor['snapshot']
    cubature = latent_cubature(snapshot)
    center = preview(snapshot, frequency_hz=frequency)
    points = []
    for index, delta in enumerate(cubature['points']):
        result = preview(snapshot, frequency_hz=frequency, perturbation=delta)
        excluded = ('hypothetical_states', 'observer_estimates', 'commands', 'branches',
                    'corrected_indices', 'controller_current_integral')
        record = {k: v for k, v in result.items() if k not in excluded}
        record.update(point=index, perturbation=delta.tolist(),
            risk=estimation_risk(result) if result['failure'] is None and result['completed_steps'] == 1000 else None,
            branch_changed=not np.array_equal(result['branches'], center['branches']))
        points.append(record)
    meta = {k: anchor[k] for k in ('seed', 'scenario', 'start_step')}
    center_record = dict(failure=center['failure'], completed_steps=center['completed_steps'],
        hypothetical_peak_current_a=center['hypothetical_peak_current_a'],
        risk=estimation_risk(center) if center['failure'] is None and center['completed_steps'] == 1000 else None)
    return dict(meta, frequency_hz=frequency, points=points, center=center_record,
        summary=aggregate_points(points, cubature['weights']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=8)
    args = parser.parse_args()
    if args.jobs < 1 or (args.out/'results.json').exists():
        parser.error('fresh evidence file and positive worker count required')
    parent = json.loads((SOURCE/'results.json').read_text(encoding='utf-8'))
    if digest(SOURCE/'captures.json') != parent['captures_sha256'] or any(
            digest(p) != h for p, h in parent['source_sha256'].items()):
        raise RuntimeError('frozen parent evidence or sources changed')
    hashes = dict(parent['source_sha256'])
    for relative in ('control/coupled_finite_belief.py', 'tools/audit_coupled_finite_belief.py',
                     'tests/test_coupled_finite_belief.py', 'docs/coupled_finite_belief_protocol.md'):
        hashes[str(ROOT/relative)] = digest(ROOT/relative)
    captures = json.loads((SOURCE/'captures.json').read_text(encoding='utf-8'))
    anchors = [a for c in captures for a in c['snapshots']]
    if len(anchors) != 16:
        raise ValueError('all16 frozen estimated anchors required')
    args.out.mkdir(parents=True, exist_ok=True)
    started, rows = time.perf_counter(), []
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for row in pool.map(execute, [(a, f) for a in anchors for f in (10, 40, 80)]):
            rows.append(row)
            print(f'{len(rows)}/48 finite-belief cells', flush=True)
    points = [p for row in rows for p in row['points']]
    summary = dict(cells=len(rows), finite_points=len(points), total_previews=len(points)+len(rows),
        failed_points=sum(p['failure'] is not None or p['completed_steps'] != 1000 for p in points),
        envelope_violations=sum(p['hypothetical_envelope_violated'] for p in points),
        max_hypothetical_current_a=max(p['hypothetical_peak_current_a'] for p in points),
        changed_branch_points=sum(p['branch_changed'] for p in points),
        diagnostic_feasible_cells=sum(r['summary']['diagnostic_feasible'] for r in rows),
        new_independent_motor_seeds=0, confirmation_holdout_opened=False, gain_claim=False,
        calibrated_risk_claim=False, hardware_claim=False, novelty_claim=False)
    if any(digest(p) != h for p, h in hashes.items()):
        raise RuntimeError('sources changed during finite-belief audit')
    result = dict(summary=summary, rows=rows, runtime_s=time.perf_counter()-started, source_sha256=hashes,
        parent_results_sha256=digest(SOURCE/'results.json'), captures_sha256=parent['captures_sha256'],
        bundle_sha256=parent['bundle_sha256'], contract='assumed finite cubature; no probability certificate or selected live controller')
    (args.out/'results.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
