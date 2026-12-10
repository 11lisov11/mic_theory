"""Recapture OLD training estimates; audit feedback previews, not a new policy."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import time
from unittest.mock import patch

import numpy as np

from control.current_only_coupled_preview import estimated_snapshot, preview, local_task_check
from control.conditional_spectral_commissioning import ConditionalSpectralCommissioningFOC
from tools import study_conditional_spectral_commissioning as frozen
from tools.audit_joint_task_information import STD, RAW_SHA, CASES

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'experiments/conditional_spectral_commissioning/pilot_20261006/results.json'
METRICS = ('tracking_mae_rad_s', 'estimation_mae_rad_s', 'peak_current_a',
           'copper_energy_j', 'steady_torque_std_nm', 'flux_reference_norm_budget_wb2s')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def capture(job):
    snapshots = []
    class CapturingFOC(ConditionalSpectralCommissioningFOC):
        def command(self, estimate, **kwargs):
            step = round(kwargs['time_s']/.0001)
            if step in (3500, 8000):
                snapshots.append(dict(seed=job['seed'], scenario=job['case'], start_step=step,
                    snapshot=estimated_snapshot(self, speed_reference=kwargs['speed_reference'],
                        vdc=kwargs['vdc'], time_s=kwargs['time_s'],
                        delay_steps=3 if job['case'] in ('composite', 'slow_composite') else 0)))
            return super().command(estimate, **kwargs)
    with patch.object(frozen, 'ConditionalSpectralCommissioningFOC', CapturingFOC):
        row, _ = frozen.execute(dict(job, mode='fixed80'))
    if row['failure'] is not None or row['completed_steps'] != 25000 or len(snapshots) != 2:
        raise RuntimeError('incomplete frozen baseline capture')
    return dict(seed=row['seed'], scenario=row['scenario'], metrics={k: row[k] for k in METRICS},
                snapshots=snapshots)


def score(anchor):
    snapshot = anchor['snapshot']
    meta = {k: anchor[k] for k in ('seed', 'scenario', 'start_step')}
    rng_seed = anchor['seed']+310000+anchor['start_step']
    rng = np.random.default_rng(rng_seed)
    noise = rng.multivariate_normal(np.zeros(2), snapshot['measurement_covariance'], size=1000)
    mask = rng.random(1000) >= .005 if snapshot['delay_steps'] else np.ones(1000, dtype=bool)
    rows = []
    for realization in ('point', 'common_noise'):
        for frequency in (10, 40, 80):
            result = preview(snapshot, frequency_hz=frequency,
                noise=noise if realization == 'common_noise' else None,
                received=mask if realization == 'common_noise' else None)
            excluded = ('hypothetical_states', 'observer_estimates', 'commands', 'branches',
                        'corrected_indices', 'controller_current_integral')
            summary = {k: v for k, v in result.items() if k not in excluded}
            summary['branch_step_counts'] = result['branches'].sum(axis=0).tolist() if len(result['branches']) else [0]*4
            rows.append(dict(meta, realization=realization, frequency_hz=frequency, noise_seed=rng_seed, **summary))
    checks = local_task_check(snapshot, scales=STD, steps=200)
    return rows, dict(meta, **checks)


def summarize(rows, checks):
    if len(rows) != 96 or len(checks) != 16:
        raise ValueError('complete registered grid required')
    coordinates = [r for c in checks for r in c['coordinates']]
    return dict(full_previews=len(rows), failed_previews=sum(r['failure'] is not None for r in rows),
        hypothetical_envelope_violations=sum(r['hypothetical_envelope_violated'] for r in rows),
        max_hypothetical_current_a=max(r['hypothetical_peak_current_a'] for r in rows),
        failed_local_baselines=sum(c['failure'] is not None for c in checks),
        checked_coordinates=len(coordinates), usable_coordinates=sum(r['local_map_usable'] for r in coordinates),
        changed_branch_coordinates=sum(r['branch_changed'] for r in coordinates),
        nonconverged_coordinates=sum(not r['converged'] for r in coordinates),
        wholly_usable_anchors=sum(c['failure'] is None and len(c['coordinates']) == 14 and
            all(r['local_map_usable'] for r in c['coordinates']) for c in checks),
        new_independent_motor_seeds=0, confirmation_holdout_opened=False,
        gain_claim=False, calibrated_risk_claim=False, hardware_claim=False, novelty_claim=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=8)
    args = parser.parse_args()
    if args.jobs < 1 or (args.out/'results.json').exists() or (args.out/'captures.json').exists():
        parser.error('positive jobs and fresh evidence directory required')
    if digest(SOURCE) != RAW_SHA:
        raise RuntimeError('old evidence checksum mismatch')
    old = json.loads(SOURCE.read_text(encoding='utf-8'))
    if any(digest(p) != h for p, h in old['source_sha256'].items()):
        raise RuntimeError('old frozen sources changed')
    benchmark = frozen.frozen.frozen.benchmark
    if digest(benchmark.DEFAULT_BUNDLE) != old['bundle_sha256']:
        raise RuntimeError('motor prior bundle changed')
    hashes = frozen.source_hashes()
    for relative in ('control/current_only_coupled_preview.py', 'tools/study_current_only_coupled_preview.py',
                     'tests/test_current_only_coupled_preview.py', 'docs/current_only_coupled_preview_protocol.md',
                     'tools/audit_joint_task_information.py'):
        hashes[str(ROOT/relative)] = digest(ROOT/relative)
    nominal = benchmark.nominal_motor(json.loads(benchmark.DEFAULT_BUNDLE.read_text(encoding='utf-8')))
    args.out.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    jobs = [dict(nominal=nominal, seed=seed, case=case, duration=2.5) for case in CASES for seed in (108200, 108201)]
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        captures = list(pool.map(capture, jobs))
        for cell in captures:
            reference = next(r for r in old['rows'] if r['seed'] == cell['seed'] and
                r['scenario'] == cell['scenario'] and r['method'] == 'fixed80')
            for metric, value in cell['metrics'].items():
                if not np.isclose(value, reference[metric], rtol=1e-10, atol=1e-12):
                    raise RuntimeError(f'frozen baseline changed: {cell["scenario"]}/{cell["seed"]}/{metric}')
        (args.out/'captures.json').write_text(json.dumps(captures, indent=2, allow_nan=False), encoding='utf-8')
        print('8 old baselines reproduced;16 estimated-only snapshots captured', flush=True)
        outputs = []
        for output in pool.map(score, [a for c in captures for a in c['snapshots']]):
            outputs.append(output)
            print(f'{len(outputs)}/16 anchors audited', flush=True)
    rows = [r for out, _ in outputs for r in out]
    checks = [c for _, c in outputs]
    if any(digest(p) != h for p, h in hashes.items()) or digest(benchmark.DEFAULT_BUNDLE) != old['bundle_sha256']:
        raise RuntimeError('sources or bundle changed during experiment')
    result = dict(summary=summarize(rows, checks), rows=rows, local_checks=checks, runtime_s=time.perf_counter()-started,
        source_sha256=hashes, source_results_sha256=RAW_SHA, captures_sha256=digest(args.out/'captures.json'),
        bundle_sha256=old['bundle_sha256'], contract='current-only delayed feedback; old seeds only; not a new control policy')
    (args.out/'results.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps(result['summary']), flush=True)


if __name__ == '__main__':
    main()
