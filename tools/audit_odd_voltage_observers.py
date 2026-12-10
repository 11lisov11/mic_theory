"""Exact repeat audit for every new arm, with frozen sources and tapes checked."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from tools.study_odd_voltage_observers import check_inputs, execute, SOURCE
from tools.study_voltage_bias_full_loop import digest


def checked_raw(directory, expected_sha):
    path = directory/'results.json'
    if digest(path) != expected_sha:
        raise RuntimeError('registered outcome digest mismatch')
    raw = json.loads(path.read_text(encoding='utf-8'))
    parent = check_inputs()
    if (any(digest(p) != h for p, h in raw['source_sha256'].items())
            or len(raw['trials']) != len(parent['trials']) or len(raw['trials']) != 12):
        raise RuntimeError('frozen sources or registered histories changed')
    for t, old in zip(raw['trials'], parent['trials']):
        if (t['baseline_arms'] != old['arms'] or t['tape_sha256'] != old['tape_sha256']
                or t['tape_file'] != old['tape_file'] or t['seed'] != old['row']['seed']
                or t['scenario'] != old['row']['scenario']
                or t['distortion'] != old['row']['distortion']
                or [a['mode'] for a in t['new_arms']] != ['joint12_odd', 'joint14_constant_odd']):
            raise RuntimeError('baseline/working tape/evaluation identity mismatch')
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--raw-sha', required=True)
    parser.add_argument('--jobs', type=int, default=6)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('positive worker count required')
    raw = checked_raw(args.directory, args.raw_sha)
    jobs = [(str(SOURCE/t['tape_file']), a['mode']) for t in raw['trials'] for a in t['new_arms']]
    expected = [a for t in raw['trials'] for a in t['new_arms']]
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        rows = [dict(mode=value['mode'], exact_repeat_matched=value == old,
                     completed_steps=value['completed_steps'], failure=value['failure'])
                for value, old in zip(pool.map(execute, jobs), expected)]
    checked_raw(args.directory, args.raw_sha)
    result = dict(raw_sha256=args.raw_sha, rows=rows,
                  all24_exact_repeats_matched=len(rows) == 24 and all(r['exact_repeat_matched'] for r in rows))
    (args.directory/'replay_audit.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result), flush=True)
    if not result['all24_exact_repeats_matched']:
        raise RuntimeError('observer repeat mismatch')


if __name__ == '__main__':
    main()
