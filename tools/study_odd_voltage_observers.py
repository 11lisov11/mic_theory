"""Compare fixed odd nuisance observers on frozen common-command pilot tapes."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import time

from control.odd_voltage_observer_replay import MODES, replay_tape
from tools.study_current_only_speed_loop import DEFAULT_BUNDLE
from tools.study_voltage_bias_full_loop import ROOT, digest

SOURCE = ROOT/'experiments/common_command_observers/consumed_pilot_20261006'
SOURCE_SHA = '6ace9f3d8f3c0dda9e3f31b1852545dbb9061d56bdf10755ab8e275501fd77b4'
NEW_SOURCES = (
    'control/odd_voltage_induction_ekf.py', 'control/odd_voltage_observer_replay.py',
    'tools/study_odd_voltage_observers.py', 'tests/test_odd_voltage_observers.py',
    'docs/odd_voltage_observer_protocol.md',
)


def check_inputs():
    raw_path = SOURCE/'results.json'
    raw = json.loads(raw_path.read_text(encoding='utf-8'))
    if (digest(raw_path) != SOURCE_SHA or len(raw['trials']) != 12
            or digest(DEFAULT_BUNDLE) != raw['bundle_sha256']
            or any(digest(p) != h for p, h in raw['source_sha256'].items())
            or any(digest(SOURCE/t['tape_file']) != t['tape_sha256'] for t in raw['trials'])
            or raw['summary']['historical_metrics_matched'] != 12
            or raw['summary']['exact_source_replay_matched'] != 12):
        raise RuntimeError('frozen raw/source/prior/tapes or acquisition gate changed')
    return raw


def execute(job):
    path, mode = job
    tape = json.loads(Path(path).read_text(encoding='utf-8'))
    # Neither path names nor evaluator labels enter the working observer.
    return replay_tape(tape, mode)


def summarize(trials):
    comparisons = []
    for t in trials:
        for candidate in t['new_arms']:
            for base in t['baseline_arms']:
                eligible = all(a['failure'] is None and a['completed_steps'] == 25000
                    and a['scores']['scored_samples'] > 0 for a in (base, candidate))
                comparisons.append(dict(scenario=t['scenario'], distortion=t['distortion'],
                    candidate=candidate['mode'], baseline=base['mode'], eligible=eligible,
                    rms_ratio=(candidate['scores']['measured_prediction_rms_a']/
                               base['scores']['measured_prediction_rms_a']) if eligible else None,
                    nll_difference=(candidate['scores']['mean_gaussian_nll']-
                                    base['scores']['mean_gaussian_nll']) if eligible else None))
    return dict(registered_histories=12, new_replays=24,
        completed_new_replays=sum(a['failure'] is None and a['completed_steps'] == 25000
                                 for t in trials for a in t['new_arms']),
        failed_new_replays=sum(a['failure'] is not None for t in trials for a in t['new_arms']),
        comparisons=comparisons, new_seed_clusters=0, independent_seed_clusters=1,
        statistical_superiority_claim=False, controller_improvement_claim=False,
        novelty_claim=False, hardware_claim=False, holdout_opened=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=6)
    args = parser.parse_args()
    if args.out.exists() or args.jobs < 1:
        parser.error('fresh output directory and positive worker count required')
    source = check_inputs()
    hashes = dict(source['source_sha256'])
    hashes.update({str(ROOT/p): digest(ROOT/p) for p in NEW_SOURCES})
    args.out.mkdir(parents=True)
    jobs = [(str(SOURCE/t['tape_file']), mode) for t in source['trials'] for mode in MODES]
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        arms = []
        for arm in pool.map(execute, jobs):
            arms.append(arm)
            print(f"{len(arms)}/24 {arm['mode']}: steps={arm['completed_steps']}, failure={arm['failure']}", flush=True)
    trials = []
    for index, t in enumerate(source['trials']):
        trials.append(dict(scenario=t['row']['scenario'], distortion=t['row']['distortion'],
            seed=t['row']['seed'], tape_file=t['tape_file'], tape_sha256=t['tape_sha256'],
            baseline_arms=t['arms'], new_arms=arms[2*index:2*index+2]))
    check_inputs()
    if any(digest(p) != h for p, h in hashes.items()):
        raise RuntimeError('frozen experiment implementation changed during replay')
    result = dict(source_raw_sha256=SOURCE_SHA, source_directory=str(SOURCE),
        source_sha256=hashes, bundle_sha256=source['bundle_sha256'],
        runtime_s=time.perf_counter()-started, trials=trials, summary=summarize(trials),
        contract='ONE consumed cluster; common commands; received measured-current prior scoring; no selector')
    path = args.out/'results.json'
    path.write_text(json.dumps(result, allow_nan=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result['summary'].items() if k != 'comparisons'}), flush=True)
    print(f'raw_sha256={digest(path)}', flush=True)


if __name__ == '__main__':
    main()
