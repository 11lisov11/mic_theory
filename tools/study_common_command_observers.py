"""Read-only acquisition and parallel fixed-observer consumed-seed pilot."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import time
from unittest.mock import patch

import numpy as np

from control.common_command_observer_replay import (
    initial_record, prediction_record, record_digest, replay_tape, validate_tape, MODES,
)
from control.timestamped_current_observer import TimestampedCurrentObserver
from control.voltage_bias_fixed80_foc import BiasAwareFixed80FOC
from tools.study_voltage_bias_full_loop import ROOT, CASES, DISTORTIONS, run_trial, digest
from tools.study_current_innovation_symmetry import METRICS
from tools.study_current_only_speed_loop import DEFAULT_BUNDLE, nominal_motor

PARENT = ROOT/'experiments/voltage_bias_full_loop/fresh_training_phase_matched_20261006/results.json'
PARENT_SHA = '95f9e609c1e93a47f0104afd0885c434975ace51546a44013c533cd8e0fa2f71'
SEED = 108204


def capture_tape(nominal, seed, case, distortion, *, duration=2.5):
    tape, records, holder, pending = {}, [], [], {}
    init, correct = TimestampedCurrentObserver.__init__, TimestampedCurrentObserver.correct
    predict, command = TimestampedCurrentObserver.predict, BiasAwareFixed80FOC.command
    def initialize(replay, *args, **kwargs):
        init(replay, *args, **kwargs)
        if holder:
            raise ValueError('one process-local source observer required')
        holder.append(replay)
        tape.update(initial=initial_record(replay), steps=[])
    def measure(replay, current, sample_index):
        if pending:
            raise ValueError('one measurement per registered receipt step')
        records.append(prediction_record(replay, current, sample_index))
        pending['measurement'] = dict(sample_index=sample_index, received_index=replay.index,
            current=np.asarray(current).tolist())
        return correct(replay, current, sample_index)
    def commanded(controller, *args, **kwargs):
        value = command(controller, *args, **kwargs)
        pending['command'] = np.asarray(value).tolist()
        return value
    def predicted(replay, voltage, dt):
        index = replay.index
        predict(replay, voltage, dt)
        tape['steps'].append(dict(index=index, dt=dt, command=pending['command'],
            measurement=pending.get('measurement')))
        pending.clear()
    # Wrappers never change a return value, posterior, input, Q, or controller.
    with patch.object(TimestampedCurrentObserver, '__init__', initialize), \
         patch.object(TimestampedCurrentObserver, 'correct', measure), \
         patch.object(TimestampedCurrentObserver, 'predict', predicted), \
         patch.object(BiasAwareFixed80FOC, 'command', commanded):
        row, _ = run_trial(nominal, seed, case, distortion, 'joint10', duration=duration)
    if not tape.get('steps'):
        raise ValueError('no complete source input step')
    validate_tape(tape)
    source = holder[0]
    identity = dict(final_x=source.observer.x.tolist(), final_p=source.observer.p.tolist(),
        prediction_records_sha256=record_digest(records),
        downweighted_samples=source.downweighted, replay_steps=source.replay_steps)
    return row, tape, identity


def execute(job):
    row, tape, identity = capture_tape(**job)
    arms = [replay_tape(tape, m) for m in MODES]
    old = arms[0]
    exact = old['failure'] is None and old['completed_steps'] == row['completed_steps']
    exact = exact and all(old[k] == identity[k] for k in identity)
    return dict(row=row, tape=tape, source_identity=identity, arms=arms,
        exact_source_replay_matched=bool(exact))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=6)
    args = parser.parse_args()
    if args.out.exists() or args.jobs < 1:
        parser.error('fresh directory/positive worker count required')
    parent = json.loads(PARENT.read_text(encoding='utf-8'))
    if (digest(PARENT) != PARENT_SHA or any(digest(p) != h for p, h in parent['source_sha256'].items())
            or digest(DEFAULT_BUNDLE) != parent['bundle_sha256']):
        raise RuntimeError('frozen parent or prior changed')
    hashes = dict(parent['source_sha256'])
    for rel in ('control/common_command_observer_replay.py', 'tools/study_common_command_observers.py',
            'tests/test_common_command_observer_replay.py', 'docs/common_command_observer_protocol.md'):
        hashes[str(ROOT/rel)] = digest(ROOT/rel)
    args.out.mkdir(parents=True)
    nominal = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding='utf-8')))
    jobs = [dict(nominal=nominal, seed=SEED, case=c, distortion=d) for c in CASES for d in DISTORTIONS]
    trials, tapes = [], []
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for trial in pool.map(execute, jobs):
            row = trial['row']
            old = next(r for r in parent['rows'] if all(r[k] == row[k] for k in ('seed', 'scenario', 'distortion', 'mode')))
            matched = row['failure'] is None and row['completed_steps'] == old['completed_steps'] == 25000
            matched = matched and all(np.isclose(row[k], old[k], rtol=1e-9, atol=1e-10) for k in METRICS)
            trial['historical_metrics_matched'] = bool(matched)
            tape = trial.pop('tape')
            name = f"{row['scenario']}_{row['distortion']}.json"
            path = args.out/name
            # Working file contains no seed, case, true state or distortion label.
            path.write_text(json.dumps(tape, allow_nan=False, separators=(',', ':')), encoding='utf-8')
            trial.update(tape_file=name, tape_sha256=digest(path))
            tapes.append(dict(file=name, sha256=digest(path)))
            trials.append(trial)
            print(f'{len(trials)}/12 tapes; historical={matched}; exact replay={trial["exact_source_replay_matched"]}', flush=True)
    if any(digest(p) != h for p, h in hashes.items()) or digest(DEFAULT_BUNDLE) != parent['bundle_sha256']:
        raise RuntimeError('source/prior changed during study')
    summary = dict(registered_trials=12, completed_source_trials=sum(t['row']['failure'] is None and t['row']['completed_steps'] == 25000 for t in trials),
        historical_metrics_matched=sum(t['historical_metrics_matched'] for t in trials),
        exact_source_replay_matched=sum(t['exact_source_replay_matched'] for t in trials),
        failed_observer_replays=sum(a['failure'] is not None for t in trials for a in t['arms']),
        new_seed_clusters=0, independent_seed_clusters=1, statistical_superiority_claim=False,
        controller_improvement_claim=False, novelty_claim=False, hardware_claim=False,
        holdout_opened=False)
    raw = dict(trials=trials, summary=summary, source_sha256=hashes, bundle_sha256=parent['bundle_sha256'],
        parent_raw_sha256=PARENT_SHA, tapes=tapes, runtime_s=time.perf_counter()-started,
        contract='consumed single-seed pilot; identical commands; received currents only')
    (args.out/'results.json').write_text(json.dumps(raw, allow_nan=False, indent=2), encoding='utf-8')
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
