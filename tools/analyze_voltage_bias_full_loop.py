"""Seed-level paired tests; never infer confirmation from survivors/timepoints."""

import argparse
from math import comb
import json
from pathlib import Path

import numpy as np

CASES = ('nominal', 'parameter_drift', 'composite', 'slow_composite')
DISTORTIONS = ('none', 'constant', 'current_sign')
SEEDS = tuple(range(108204, 108210))
MODES = ('joint10', 'bias_projected')
PRIMARY = ('parameter_drift', 'composite')


def sign_test(differences):
    d = np.asarray(differences, dtype=float)
    if d.ndim != 1 or len(d) != 6 or not np.all(np.isfinite(d)):
        raise ValueError('six finite SEED differences required')
    wins, losses, ties = int(np.sum(d < 0)), int(np.sum(d > 0)), int(np.sum(d == 0))
    n = wins+losses
    p = sum(comb(n, k) for k in range(wins, n+1))/2**n if n else 1.
    return dict(wins=wins, losses=losses, ties=ties, nontied_seeds=n, p_one_sided=p)


def holm(pvalues):
    p = np.asarray(pvalues, dtype=float)
    if p.shape != (2,) or not np.all(np.isfinite(p)) or np.any(p < 0) or np.any(p > 1):
        raise ValueError('registered two-test primary family required')
    order = np.argsort(p, kind='stable')
    adjusted = np.zeros(2)
    running = 0.
    for index, j in enumerate(order):
        running = max(running, (2-index)*p[j])
        adjusted[j] = min(1., running)
    return adjusted.tolist()


def summarize(rows):
    expected = {(c, d, s, m) for c in CASES for d in DISTORTIONS for s in SEEDS for m in MODES}
    keys = [(r['scenario'], r['distortion'], r['seed'], r['mode']) for r in rows]
    if len(rows) != 144 or set(keys) != expected:
        raise ValueError('all144 UNIQUE registered rows including failures required')
    cells = []
    for c in CASES:
        for d in DISTORTIONS:
            arms = {}
            for mode in MODES:
                group = sorted((r for r in rows if r['scenario'] == c and r['distortion'] == d and r['mode'] == mode), key=lambda r: r['seed'])
                complete = all(r['failure'] is None and r['completed_steps'] == 25000 for r in group)
                arms[mode] = dict(complete=complete, failed_runs=sum(r['failure'] is not None or r['completed_steps'] != 25000 for r in group),
                    criterion_breach_steps=sum(r['criterion_breach_steps'] for r in group),
                    peak_current_a=max(r['peak_current_a'] for r in group),
                    solver_unsuccessful_steps=sum(r['solver_unsuccessful_steps'] for r in group))
                for metric in ('tracking_mae_rad_s', 'estimation_mae_rad_s', 'copper_energy_j', 'command_voltage_norm_integral_v2s'):
                    arms[mode][metric] = float(np.mean([r[metric] for r in group])) if complete and all(r[metric] is not None and np.isfinite(r[metric]) for r in group) else None
            base, arm = arms['joint10'], arms['bias_projected']
            comparable = base['complete'] and arm['complete'] and base['tracking_mae_rad_s'] is not None and arm['tracking_mae_rad_s'] is not None
            pairs = []
            for seed in SEEDS:
                b, a = [next(r for r in rows if (r['scenario'], r['distortion'], r['seed'], r['mode']) == (c, d, seed, m)) for m in MODES]
                valid = b['failure'] is None and a['failure'] is None and b['completed_steps'] == a['completed_steps'] == 25000
                pairs.append(dict(seed=seed, baseline_mae=b['tracking_mae_rad_s'], candidate_mae=a['tracking_mae_rad_s'],
                    eligible=valid, difference=a['tracking_mae_rad_s']-b['tracking_mae_rad_s'] if valid and a['tracking_mae_rad_s'] is not None and b['tracking_mae_rad_s'] is not None else None))
            ratios = {k: arm[k]/base[k] if comparable and arm[k] is not None and base[k] is not None and base[k] > 0 else None
                for k in ('tracking_mae_rad_s', 'copper_energy_j', 'command_voltage_norm_integral_v2s')}
            cells.append(dict(scenario=c, distortion=d, arms=arms, comparable=comparable, ratios=ratios, pairs=pairs))
    primary = []
    for case in PRIMARY:
        cell = next(c for c in cells if c['scenario'] == case and c['distortion'] == 'constant')
        eligible = cell['comparable'] and all(p['eligible'] and p['difference'] is not None for p in cell['pairs'])
        primary.append(dict(scenario=case, eligible=eligible, pairs=cell['pairs'],
            test=sign_test([p['difference'] for p in cell['pairs']]) if eligible else None,
            tracking_ratio=cell['ratios']['tracking_mae_rad_s']))
    if all(p['eligible'] for p in primary):
        adjusted = holm([p['test']['p_one_sided'] for p in primary])
        for p, adj in zip(primary, adjusted):
            p['holm_adjusted_p'] = adj
    else:
        for p in primary:
            p['holm_adjusted_p'] = None
    healthy = all(c['comparable'] for c in cells)
    budget_equal = all(np.isclose(r['flux_reference_norm_budget_wb2s'], .000153125, rtol=0., atol=1e-12)
        for r in rows if r['failure'] is None and r['completed_steps'] == 25000)
    gates = dict(all_complete=healthy,
        primary_effect=all(p['eligible'] and p['tracking_ratio'] is not None and p['tracking_ratio'] <= .8 for p in primary),
        primary_family_significant=all(p['holm_adjusted_p'] is not None and p['holm_adjusted_p'] <= .05 for p in primary),
        finite_grid_tracking_regret=healthy and all(c['ratios']['tracking_mae_rad_s'] is not None and c['ratios']['tracking_mae_rad_s'] <= 1.1 for c in cells),
        finite_grid_copper=healthy and all(c['ratios']['copper_energy_j'] is not None and c['ratios']['copper_energy_j'] <= 1.05 for c in cells),
        finite_grid_voltage_cost=healthy and all(c['ratios']['command_voltage_norm_integral_v2s'] is not None and c['ratios']['command_voltage_norm_integral_v2s'] <= 1.05 for c in cells),
        no_increased_breaches=all(c['arms']['bias_projected']['criterion_breach_steps'] <= c['arms']['joint10']['criterion_breach_steps'] for c in cells),
        no_increased_peak=all(c['arms']['bias_projected']['peak_current_a'] <= c['arms']['joint10']['peak_current_a'] for c in cells),
        no_new_failures=all(c['arms']['bias_projected']['failed_runs']+c['arms']['bias_projected']['solver_unsuccessful_steps'] == 0 for c in cells),
        equal_reference_budget=budget_equal)
    return dict(cells=cells, primary=primary, gates=gates, full_gate_passed=all(gates.values()),
        complete_trials=sum(r['failure'] is None and r['completed_steps'] == 25000 for r in rows),
        failed_trials=sum(r['failure'] is not None or r['completed_steps'] != 25000 for r in rows),
        independent_exploratory_seed_clusters=6, final_holdout_opened=False,
        final_confirmation_claim=False, hardware_claim=False, novelty_claim=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    raw = json.loads((args.directory/'results.json').read_text(encoding='utf-8'))
    result = summarize(raw['rows'])
    if result != raw['summary']:
        raise ValueError('raw summary is not reproducible')
    (args.directory/'analysis.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps(dict(primary=result['primary'], gates=result['gates']), indent=2))


if __name__ == '__main__':
    main()
