"""Fresh synthetic seed study of restricted phase-time sensing ambiguity."""

import argparse
import hashlib
import json
from math import comb
from pathlib import Path
import time

import numpy as np

from control.temporal_contrast_probe import (
    TIMES, BASE_OMEGA, coefficients, schedule, budgets, plan, estimate_dc, design,
    geometry,
)

ROOT = Path(__file__).resolve().parents[1]
SEEDS = tuple(range(820600, 820648))
CASES = ('matched_iid', 'matched_ar', 'phase_mismatch', 'temporal_mismatch')
ARMS = ('unprobed', 'single3', 'fixed_plus', 'fixed_minus', 'planned')
R = np.array([[.0001, .00008], [.00008, .0004]])


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def arm_coefficients(planning):
    return dict(unprobed=np.zeros(3), single3=coefficients(0.),
        fixed_plus=coefficients(1/3), fixed_minus=coefficients(1/3, (1, 1, -1)),
        planned=np.asarray(planning['selected']['coefficients']))


def prerequisites(planning):
    arms = arm_coefficients(planning)
    theta = np.arange(10).reshape(5, 2)*.03
    checks = []
    for arm, a in arms.items():
        p = schedule(TIMES, a)
        fit = estimate_dc(times=TIMES, commanded_probe_phase=p, measured_response=design(TIMES, p)@theta)
        error = float(np.linalg.norm(np.asarray(fit['estimate'])-theta[0])) if fit['usable'] else None
        checks.append(dict(arm=arm, rank=fit['rank'], usable=fit['usable'], noisefree_vector_error=error,
            passed=(not fit['usable']) if arm == 'unprobed' else fit['usable'] and error < 1e-12))
    ratios = planning['selected']['model_variance_ratios']
    return dict(checks=checks, prerequisites_passed=all(c['passed'] for c in checks),
        predicted_matched_rmse_ratios=[float(np.sqrt(r)) for r in ratios],
        selected_is_strong_fixed_reference=bool(np.array_equal(arms['planned'], arms['fixed_plus'])),
        primary_effect_target_unchanged=.85,
        interpretation='geometry prediction precedes outcomes; preserve the registered15percent target')


def sign_p(d):
    d = np.asarray(d, dtype=float)
    if d.shape != (48,) or not np.all(np.isfinite(d)):
        raise ValueError('48 complete seed-paired differences required')
    wins, losses, ties = int(np.sum(d < 0)), int(np.sum(d > 0)), int(np.sum(d == 0))
    n = wins+losses
    return dict(wins=wins, losses=losses, ties=ties,
        p_one_sided=sum(comb(n, k) for k in range(wins, n+1))/2**n if n else 1.)


def summarize(rows):
    expected = {(s, c, a) for s in SEEDS for c in CASES for a in ARMS}
    keys = [(r['seed'], r['case'], r['arm']) for r in rows]
    if len(rows) != 960 or set(keys) != expected:
        raise ValueError('all960 unique registered rows including abstentions required')
    lookup = {key: row for key, row in zip(keys, rows)}
    cells = []
    for case in CASES:
        arms = {}
        for arm in ARMS:
            group = [lookup[s, case, arm] for s in SEEDS]
            complete = all(r['usable'] and r['error_norm'] is not None and r['failure'] is None for r in group)
            arms[arm] = dict(complete=complete, abstentions=sum(not r['usable'] for r in group),
                failures=sum(r['failure'] is not None for r in group),
                rmse=float(np.sqrt(np.mean([r['error_norm']**2 for r in group]))) if complete else None,
                median_error=float(np.median([r['error_norm'] for r in group])) if complete else None)
        cells.append(dict(case=case, arms=arms))
    primary = []
    for case in CASES[:2]:
        cell = next(c for c in cells if c['case'] == case)
        eligible = cell['arms']['planned']['complete'] and cell['arms']['single3']['complete']
        differences = [lookup[s, case, 'planned']['error_norm']-lookup[s, case, 'single3']['error_norm'] for s in SEEDS] if eligible else None
        primary.append(dict(case=case, eligible=eligible, paired_differences=differences,
            rmse_ratio=cell['arms']['planned']['rmse']/cell['arms']['single3']['rmse'] if eligible else None,
            test=sign_p(differences) if eligible else None, holm_p=None))
    if all(p['eligible'] for p in primary):
        order = sorted(range(2), key=lambda j: primary[j]['test']['p_one_sided'])
        running = 0.
        for rank, j in enumerate(order):
            running = max(running, (2-rank)*primary[j]['test']['p_one_sided'])
            primary[j]['holm_p'] = min(1., running)
    strong = []
    stress = []
    for c in cells:
        arms = c['arms']
        if c['case'] in CASES[:2]:
            strong.append(arms['planned']['rmse']/arms['fixed_plus']['rmse'] if arms['planned']['complete'] and arms['fixed_plus']['complete'] else None)
        else:
            stress.append(arms['planned']['rmse']/arms['single3']['rmse'] if arms['planned']['complete'] and arms['single3']['complete'] else None)
    budget_ok = all(r['arm'] == 'unprobed' or (np.isclose(r['budgets']['deviation_energy_rad2s'], .0025, atol=1e-12)
        and np.isclose(r['budgets']['derivative_energy_rad2_per_s'], .0025*(4*np.pi)**2*9, atol=1e-12)
        and r['budgets']['peak_deviation_upper_rad'] <= .18 and r['budgets']['peak_rate_deviation_upper_rad_s'] <= 6.) for r in rows)
    gates = dict(all_coded_complete=all(c['arms'][a]['complete'] for c in cells for a in ARMS if a != 'unprobed'),
        equal_budgets_and_peak_bounds=budget_ok,
        matched_effect=all(p['eligible'] and p['rmse_ratio'] <= .85 for p in primary),
        primary_family_significant=all(p['holm_p'] is not None and p['holm_p'] <= .05 for p in primary),
        strong_fixed_nonregret=all(r is not None and r <= 1.05 for r in strong),
        stress_nonregret=all(r is not None and r <= 1.1 for r in stress))
    return dict(cells=cells, primary=primary, strong_reference_ratios=strong, stress_reference_ratios=stress,
        gates=gates, full_transfer_gate_passed=all(gates.values()), synthetic_only=True,
        motor_holdout_opened=False, further_synthetic_holdout_opened=False,
        motor_control_improvement_claim=False, novelty_claim=False, hardware_claim=False)


def run_trial(seed, case, arm, a):
    rng = np.random.default_rng(seed)
    theta = rng.normal(size=(5, 2))*np.array([.2, .5, .5, .5, .5])[:, None]
    rho = .6 if case == 'matched_ar' else 0.
    noise = rng.normal(size=(len(TIMES), 2))@np.linalg.cholesky(R).T
    if rho:
        for k in range(1, len(noise)):
            noise[k] = rho*noise[k-1]+np.sqrt(1-rho**2)*noise[k]
    commanded = schedule(TIMES, a)
    # This is a sensing TOY; realized phase/model parameters are evaluation-only.
    realized = commanded+.05*np.sin(BASE_OMEGA*TIMES) if case == 'phase_mismatch' else commanded
    actual_x = design(TIMES, realized)
    if case == 'temporal_mismatch':
        actual_x[:, 3] = np.cos(1.05*BASE_OMEGA*TIMES)*np.cos(realized)
        actual_x[:, 4] = np.sin(1.05*BASE_OMEGA*TIMES)*np.cos(realized)
    y = actual_x@theta+noise
    failure = None
    try:
        result = estimate_dc(times=TIMES, commanded_probe_phase=commanded, measured_response=y, noise_rho=rho)
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as error:
        failure = str(error)
        result = dict(usable=False, estimate=None, rank=None, condition=None, dc_variance_factor=None)
    error = float(np.linalg.norm(np.asarray(result['estimate'])-theta[0])) if result['usable'] else None
    return dict(seed=seed, case=case, arm=arm, failure=failure, error_norm=error,
        evaluated_true_dc=theta[0].tolist(), budgets=budgets(a), **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('fresh evidence directory required')
    parent_path = ROOT/'experiments/cycle_window_innovation/training_replay_20261006/results.json'
    parent = json.loads(parent_path.read_text(encoding='utf-8'))
    if digest(parent_path) != '45ad7d2286f9b9a23fa6eed54a2cf76cb4d0717d153ace221bf3d17e4d6bdbd4' or any(digest(p) != h for p, h in parent['source_sha256'].items()):
        raise RuntimeError('historical frozen evidence changed')
    hashes = {str(ROOT/rel): digest(ROOT/rel) for rel in ('control/temporal_contrast_probe.py',
        'tools/study_temporal_contrast_probe.py', 'tests/test_temporal_contrast_probe.py', 'docs/temporal_contrast_probe_protocol.md')}
    started = time.perf_counter()
    planning = plan()
    arms = arm_coefficients(planning)
    args.out.mkdir(parents=True)
    (args.out/'planning.json').write_text(json.dumps(planning, indent=2, allow_nan=False), encoding='utf-8')
    pre = prerequisites(planning)
    (args.out/'prerequisite.json').write_text(json.dumps(pre, indent=2, allow_nan=False), encoding='utf-8')
    if not pre['prerequisites_passed']:
        raise RuntimeError('rank/noisefree prerequisite failed; no synthetic seeds opened')
    rows = [run_trial(s, c, arm, a) for c in CASES for s in SEEDS for arm, a in arms.items()]
    if any(digest(p) != h for p, h in hashes.items()) or any(digest(p) != h for p, h in parent['source_sha256'].items()):
        raise RuntimeError('source changed during study')
    raw = dict(rows=rows, summary=summarize(rows), source_sha256=hashes,
        historical_source_sha256=parent['source_sha256'], historical_raw_sha256=digest(parent_path),
        planning_sha256=digest(args.out/'planning.json'), runtime_s=time.perf_counter()-started,
        prerequisite_sha256=digest(args.out/'prerequisite.json'),
        seeds=list(SEEDS), contract='restricted synthetic phase-time sensing; NOT motor dynamics')
    (args.out/'results.json').write_text(json.dumps(raw, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps(dict(gates=raw['summary']['gates'], primary=raw['summary']['primary'],
        strong=raw['summary']['strong_reference_ratios'], stress=raw['summary']['stress_reference_ratios'])), flush=True)


if __name__ == '__main__':
    main()
