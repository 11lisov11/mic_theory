"""Independent row/count/arithmetic audit, including untouched legacy sources."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from control.current_basis import OCTOBER_ALPHA_BETA_MARKER_A


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('out', type=Path); args = p.parse_args()
    result = json.loads((args.out/'results.json').read_text())
    lines = [json.loads(s) for s in (args.out/'rows.jsonl').read_text().splitlines()]
    analysis = json.loads((args.out/'analysis.json').read_text())
    key = lambda r: (r['seed'], r['scenario'], r['profile'], r['arm'])
    raw = {key(r): r for r in lines}; combined = {key(r): r for r in result['rows']}
    assert len(raw) == len(lines) == len(combined) == result['expected_trials']
    assert raw == combined
    hashes = {path: digest(path) == expected for path, expected in result['source_sha256'].items()}
    assert all(hashes.values())
    numerical = []
    for group in analysis['metrics']:
        selected = [r for r in lines if (r['profile'], r['scenario'], r['arm']) ==
                    (group['profile'], group['scenario'], group['arm'])]
        assert len(selected) == 4
        for out_key, in_key in (('tracking_mae_rad_s', 'tracking_mae_rad_s'),
                               ('stator_copper_j', 'stator_copper_j'),
                               ('peak_current_mean_a', 'peak_current_a'),
                               ('adc_missing_fraction', 'missed_fraction'),
                               ('measurement_rmse_a', 'measured_current_rmse_a')):
            if any(r[in_key] is None or r['failure'] for r in selected):
                assert group[out_key] is None
            else:
                assert close(sum(r[in_key] for r in selected)/4, group[out_key])
        expected = Counter('failed' if r['failure'] else r['classification'] for r in selected)
        assert all(group['classifications'][name] == expected[name] for name in group['classifications'])
        assert group['criterion_breach_trials'] == sum(r['peak_current_a'] > OCTOBER_ALPHA_BETA_MARKER_A for r in selected)
        numerical.append((group['profile'], group['scenario'], group['arm']))
    for group in analysis['diagnosis']:
        selected = [r for r in lines if (r['profile'], r['arm']) == (group['profile'], group['arm'])]
        definite = [r for r in selected if not r['failure'] and r['classification'] != 'uncertain']
        assert group['defined'] == len(definite)
        assert group['correct'] == sum(r['classification'] == r['true_family'] for r in definite)
    legacy = {}
    root = Path(__file__).resolve().parents[1]
    for name in ('inverter_pilot_20261013', 'adc_pilot_20261013', 'flux_pilot_20261013'):
        path = root/'experiments/antiuchebnik'/name/'manifest.json'
        manifest = json.loads(path.read_text())
        for source, sha in manifest['source_sha256'].items():
            legacy[source] = digest(source) == sha
    assert all(legacy.values())
    identical = []; unequal = []
    for r in lines:
        if r['scenario'] != 'motor_Rs': continue
        partner = raw[(r['seed'], 'inverter_resistive', r['profile'], r['arm'])]
        target = dict(seed=r['seed'], profile=r['profile'], arm=r['arm'])
        (identical if r['tape_sha256'] == partner['tape_sha256'] else unequal).append(target)
    proof = dict(row_file_matches_results=True, unique_trajectories=len(raw),
                 independently_checked_metric_groups=len(numerical), source_hash_checks=hashes,
                 unchanged_legacy_sources=legacy, identical_resistive_pair_tapes=identical,
                 nonidentical_resistive_pair_tapes=unequal, verifier_sha256=digest(__file__))
    (args.out/'independent_verification.json').write_text(json.dumps(proof, indent=2), encoding='utf-8')
    print(json.dumps(dict(unique_trajectories=len(raw), metric_groups=len(numerical),
        source_checks=len(hashes), legacy_sources=len(legacy), identical_pair_tapes=len(identical),
        nonidentical_pair_tapes=len(unequal)), indent=2), flush=True)


if __name__ == '__main__': main()
