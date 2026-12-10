"""New paired exploratory cohort for three current-only inverter observers."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import study_voltage_bias_full_loop as original
from control.antiuchebnik_inverter_observer import SignedVoltageInductionEKF, SignedVoltageFixed80FOC

SEEDS = tuple(range(130200, 130206))
CASES = ('nominal', 'composite', 'slow_composite')
DISTORTIONS = ('none', 'constant', 'current_sign')
ARMS = ('joint10', 'bias_projected', 'signed_projected')


def execute(job):
    mode = job['mode']
    old_controller = original.BiasAwareFixed80FOC

    def controller(observer, *, mode):
        return SignedVoltageFixed80FOC(observer) if mode == 'signed_projected' else old_controller(observer, mode=mode)

    observer = SignedVoltageInductionEKF if mode == 'signed_projected' else original.VoltageBiasInductionEKF
    with patch.object(original, 'MODES', ARMS), patch.object(original, 'VoltageBiasInductionEKF', observer), patch.object(original, 'BiasAwareFixed80FOC', controller):
        row, trace = original.run_trial(**job)
    return row, trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=8)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('fresh output directory required')
    nominal = original.nominal_motor(json.loads(original.DEFAULT_BUNDLE.read_text()))
    paths = [ROOT / p for p in ('control/antiuchebnik_inverter_observer.py', 'tools/study_antiuchebnik_inverter.py',
        'tools/study_voltage_bias_full_loop.py', 'control/voltage_bias_fixed80_foc.py',
        'control/voltage_bias_induction_ekf.py', 'control/leakage_adaptive_induction_ekf.py',
        'control/conditional_spectral_commissioning.py', 'control/current_only_speed_foc.py',
        'control/timestamped_current_observer.py', 'tools/study_current_observer_stress.py',
        'docs/antiuchebnik_simulation_protocol_20261013.md')]
    paths += [original.DEFAULT_BUNDLE, original.load_plant_module().__file__]
    digest = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    hashes = {str(p): digest(p) for p in paths}
    args.out.mkdir(parents=True)
    manifest = dict(seeds=SEEDS, cases=CASES, distortions=DISTORTIONS, arms=ARMS,
        source_sha256=hashes, duration_s=2.5, dt_s=original.DT, exploratory=True,
        holdout_opened=False, hardware_operated=False, expected_trials=162)
    (args.out/'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    jobs = [dict(nominal=nominal, seed=s, case=c, distortion=d, mode=a) for s in SEEDS for c in CASES for d in DISTORTIONS for a in ARMS]
    started = time.perf_counter()
    rows, traces = [], []
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(execute, job) for job in jobs]
        for future in as_completed(futures):
            row, trace = future.result()
            rows.append(row)
            traces.append(dict(seed=row['seed'], scenario=row['scenario'], distortion=row['distortion'], mode=row['mode'], trace=trace))
            with (args.out/'rows.jsonl').open('a', encoding='utf-8') as stream:
                stream.write(json.dumps(row, allow_nan=False)+'\n')
            if len(rows) % 9 == 0:
                print(f'{len(rows)}/{len(jobs)}; failures={sum(r["failure"] is not None for r in rows)}', flush=True)
    assert all(digest(p) == h for p, h in hashes.items()), 'frozen source changed'
    result = dict(manifest, rows=rows, traces=traces, runtime_s=time.perf_counter()-started)
    (args.out/'results.json').write_text(json.dumps(result, allow_nan=False), encoding='utf-8')
    print(f'Finished {len(rows)} new paired trials in {result["runtime_s"]:.1f}s', flush=True)


if __name__ == '__main__':
    main()
