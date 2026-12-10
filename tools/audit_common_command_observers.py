"""Re-read immutable working tapes and repeat all24 observer replays."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from control.common_command_observer_replay import replay_tape
from tools.study_voltage_bias_full_loop import digest
from tools.study_common_command_observers import PARENT, PARENT_SHA
from tools.study_current_only_speed_loop import DEFAULT_BUNDLE

RAW_SHA = '6ace9f3d8f3c0dda9e3f31b1852545dbb9061d56bdf10755ab8e275501fd77b4'


def execute(job):
    path, mode, expected = job
    tape = json.loads(Path(path).read_text(encoding='utf-8'))
    actual = replay_tape(tape, mode)
    return dict(file=Path(path).name, mode=mode, exact_repeat_matched=actual == expected,
        completed_steps=actual['completed_steps'], failure=actual['failure'])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    p.add_argument('--jobs', type=int, default=6)
    args = p.parse_args()
    if args.jobs < 1:
        p.error('positive worker count required')
    path = args.directory/'results.json'
    raw = json.loads(path.read_text(encoding='utf-8'))
    if (digest(path) != RAW_SHA or digest(PARENT) != PARENT_SHA
            or digest(DEFAULT_BUNDLE) != raw['bundle_sha256']
            or any(digest(f) != h for f, h in raw['source_sha256'].items())):
        raise RuntimeError('frozen raw/parent/prior/dependencies changed')
    jobs = []
    for t in raw['trials']:
        tape_path = args.directory/t['tape_file']
        if digest(tape_path) != t['tape_sha256']:
            raise RuntimeError('working input tape changed')
        jobs.extend((str(tape_path), a['mode'], a) for a in t['arms'])
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        rows = list(pool.map(execute, jobs))
    result = dict(raw_sha256=RAW_SHA, rows=rows,
        all24_exact_repeats_matched=len(rows) == 24 and all(r['exact_repeat_matched'] for r in rows),
        true_state_inputs_used=False, new_seed_clusters=0, hardware_claim=False)
    (args.directory/'replay_audit.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result), flush=True)
    if not result['all24_exact_repeats_matched']:
        raise RuntimeError('observer repeat mismatch')


if __name__ == '__main__':
    main()
