"""Reconstruct acquisition solely from received current-prior observation prefixes."""

import argparse
import json
from pathlib import Path

import numpy as np

from control.cycle_window_innovation import cycle_windows
from tools.study_voltage_bias_full_loop import digest, CASES, DISTORTIONS, SEEDS

COLUMNS = ['sample_index', 'received_index', 'estimated_flux_phase',
    'whitened_current_innovation_alpha', 'whitened_current_innovation_beta']


def replay_record(trial, record):
    if set(record) != {'seed', 'scenario', 'distortion', 'observations'}:
        raise ValueError('only registered metadata and current-prior observations allowed')
    if any(record[k] != trial['row'][k] for k in ('seed', 'scenario', 'distortion')):
        raise ValueError('observation job identity mismatch')
    data = np.asarray(record['observations'], dtype=float)
    if data.size == 0:
        data = np.empty((0, 5))
    if (data.ndim != 2 or data.shape[1] != 5 or not np.all(np.isfinite(data))
            or np.any(data[:, :2] != np.floor(data[:, :2])) or np.any(data[:, :2] < 0)
            or np.any(data[:, 1] < data[:, 0]) or np.any(np.diff(data[:, 0]) <= 0)
            or np.any(np.diff(data[:, 1]) < 0) or np.any(data[:, 0] >= trial['row']['completed_steps'])
            or np.any(data[:, 1] > trial['row']['completed_steps'])):
        raise ValueError('invalid complete current-prior observation sequence')
    checked = 0
    for w in trial['windows']:
        if 'available_at_s' not in w:
            # Partial failed loops have no completed endpoint, never score them.
            continue
        end = round(w['end_s']/.0001)
        receipt = round(w['available_at_s']/.0001)
        prefix = data[(data[:, 0] < end) & (data[:, 1] <= receipt)]
        result = cycle_windows(observations=prefix, end_index=end, received_index=receipt)
        if any(result[k] != w[k] for k in ('arms', 'attempts', 'available_at_s', 'evaluation_end_s')):
            raise ValueError(f'causal observation replay mismatch at endpoint{end}')
        checked += 1
    return checked


def audit(directory):
    raw = json.loads((directory/'results.json').read_text(encoding='utf-8'))
    observations = json.loads((directory/'observations.json').read_text(encoding='utf-8'))
    if observations['columns'] != COLUMNS or digest(directory/'observations.json') != raw['observations_sha256']:
        raise ValueError('observation schema/evidence changed')
    if any(digest(p) != h for p, h in raw['source_sha256'].items()):
        raise ValueError('frozen sources changed')
    expected = {(c, d, s) for c in CASES for d in DISTORTIONS for s in SEEDS}
    keys = [(r['scenario'], r['distortion'], r['seed']) for r in observations['trials']]
    row_keys = [(r['row']['scenario'], r['row']['distortion'], r['row']['seed']) for r in raw['trials']]
    if len(keys) != 72 or set(keys) != expected or len(row_keys) != 72 or set(row_keys) != expected:
        raise ValueError('all72 unique jobs required')
    records = {key: record for key, record in zip(keys, observations['trials'])}
    counts = [replay_record(trial, records[key]) for trial, key in zip(raw['trials'], row_keys)]
    result = dict(causal_replay_passed=True, checked_jobs=72, checked_windows=sum(counts),
        windows_per_job=counts, current_prior_samples=sum(len(r['observations']) for r in records.values()),
        raw_sha256=digest(directory/'results.json'), observations_sha256=raw['observations_sha256'],
        derived_auditor_sha256=digest(__file__), final_holdout_opened=False,
        controller_improvement_claim=False, temporal_certification_claim=False)
    (directory/'causal_observation_audit.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    print(json.dumps(audit(parser.parse_args().directory)))
