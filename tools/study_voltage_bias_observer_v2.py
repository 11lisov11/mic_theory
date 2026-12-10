"""Repeat unchanged ablation with correctly initialized delayed replay priors."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import time
from unittest.mock import patch

from tools import study_voltage_bias_observer as first
from tools.verify_voltage_bias_transition import check_anchor
from control.bias_aware_coupled_preview_v2 import preview
from control.bias_aware_coupled_preview import MODES


def execute(job):
    with patch.object(first, 'preview', preview):
        row = first.execute(job)
    for point in row['points']:
        point.pop('branch_changed')
    row['summary'].pop('changed_branch_points')
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=8)
    args = parser.parse_args()
    if args.jobs < 1 or (args.out/'results.json').exists() or (args.out/'derivative_check.json').exists():
        parser.error('positive jobs and fresh evidence directory required')
    old_path = first.ROOT/'experiments/voltage_bias_observer/prerequisite_20261006/results.json'
    old = json.loads(old_path.read_text(encoding='utf-8'))
    parent = json.loads(first.SOURCE.read_text(encoding='utf-8'))
    if first.digest(first.SOURCE) != first.PARENT_SHA or first.digest(first.CAPTURES) != old['captures_sha256'] or any(
            first.digest(p) != h for p, h in old['source_sha256'].items()):
        raise RuntimeError('original evidence or sources changed')
    from tools.study_parameter_adaptive_speed import DEFAULT_BUNDLE
    if first.digest(DEFAULT_BUNDLE) != old['bundle_sha256']:
        raise RuntimeError('motor bundle changed')
    hashes = dict(old['source_sha256'])
    for relative in ('control/bias_aware_coupled_preview_v2.py', 'tools/study_voltage_bias_observer_v2.py',
                     'tests/test_voltage_bias_preview_v2.py', 'docs/voltage_bias_observer_v2_protocol.md'):
        hashes[str(first.ROOT/relative)] = first.digest(first.ROOT/relative)
    anchors = [a for c in json.loads(first.CAPTURES.read_text(encoding='utf-8')) for a in c['snapshots']]
    args.out.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        checks = list(pool.map(check_anchor, anchors))
        derivative = dict(rows=checks, source_sha256=hashes,
            anchors=len(checks), directions=sum(len(r['directions']) for r in checks),
            failures=sum(not r['state_match'] for r in checks)+sum(not d['passed'] for r in checks for d in r['directions']))
        (args.out/'derivative_check.json').write_text(json.dumps(derivative, indent=2, allow_nan=False), encoding='utf-8')
        if derivative['anchors'] != 16 or derivative['directions'] != 192 or derivative['failures']:
            raise RuntimeError('independent transition prerequisite failed')
        print('16anchors/192independent directions passed; replay promotion repaired', flush=True)
        rows = []
        for row in pool.map(execute, [(a, m) for a in anchors for m in MODES]):
            rows.append(row)
            print(f'{len(rows)}/48 repaired bias-observer cells', flush=True)
    first.validate_baselines(rows, parent)
    if any(first.digest(p) != h for p, h in hashes.items()) or first.digest(DEFAULT_BUNDLE) != old['bundle_sha256']:
        raise RuntimeError('sources or prior changed')
    result = dict(rows=rows, summary=first.summarize(rows), source_sha256=hashes,
        parent_raw_sha256=first.PARENT_SHA, v1_raw_sha256=first.digest(old_path),
        captures_sha256=old['captures_sha256'], bundle_sha256=old['bundle_sha256'],
        runtime_s=time.perf_counter()-started, derivative_check_sha256=first.digest(args.out/'derivative_check.json'),
        contract='same registered gates/points; repaired delayed replay initialization; branch statistics NOT measured')
    (args.out/'results.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps(result['summary']), flush=True)


if __name__ == '__main__':
    main()
