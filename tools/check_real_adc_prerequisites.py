"""Numerical refinement on an already-consumed seed, before fresh pilots."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.study_real_adc_faults import run_trial, nominal_motor, DEFAULT_BUNDLE, digest


def execute(args):
    case, step = args
    nominal = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text()))
    row, _ = run_trial(nominal, 108200, case, 'normal', 'boundary_motor',
                       max_step=step, trace=False)
    return dict(case=case, max_step_s=step, row=row)


def main():
    cases = ('nominal', 'motor_Rs', 'inverter_phase', 'mixed')
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(execute, [(c, h) for c in cases for h in (25e-6, 12.5e-6)]))
    comparison = []
    for case in cases:
        a, b = [r['row'] for r in rows if r['case'] == case]
        differences = {key: None if a[key] is None or b[key] is None else abs(a[key]-b[key])/max(abs(b[key]), 1e-6)
                       for key in ('tracking_mae_rad_s', 'stator_copper_j', 'peak_current_a')}
        comparison.append(dict(case=case, relative_differences=differences,
                               passed=a['failure'] is None and b['failure'] is None and all(v is not None and v < .01 for v in differences.values())))
    out = ROOT/'experiments/real_adc_faults/prerequisites_v5_20261014.json'
    if out.exists(): raise ValueError('fresh prerequisite result required')
    out.parent.mkdir(parents=True, exist_ok=True)
    result = dict(seed=108200, seed_already_consumed=True, fresh_pilot_seeds_opened=False,
                  rows=rows, comparison=comparison, passed=all(c['passed'] for c in comparison))
    out.write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps(comparison), flush=True)
    if not result['passed']: raise SystemExit('numerical refinement failed')


if __name__ == '__main__': main()
