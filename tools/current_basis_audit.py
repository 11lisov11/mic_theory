"""Derive model current metrics from frozen October trials. Never modify source rows."""
import csv
import hashlib
import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from control.current_basis import report_current, sine_references
from tools.study_real_adc_faults import (ARMS, CASES, CONFIG, DEFAULT_BUNDLE, DURATION,
                                         PROFILES, SEEDS, nominal_motor, prepare)


def derive(rows, bundle):
    nominal = nominal_motor(bundle)
    expected = set(itertools.product(SEEDS, CASES, PROFILES, ARMS))
    out = []
    for x in rows:
        key = tuple(x[k] for k in ('seed', 'scenario', 'profile', 'arm'))
        if key not in expected:
            raise ValueError(f'duplicate or unknown trial {key}')
        expected.remove(key)
        motor, _ = prepare(nominal, *key[:2])
        if x['expected_steps'] != round(DURATION / CONFIG.period):
            raise ValueError('incompatible October time base')
        complete = x['failure'] is None and x['expected_steps'] == x['completed_steps']
        duration = x['completed_steps'] * CONFIG.period
        m = report_current(x['peak_current_a'], x['stator_copper_j'], motor.rs, duration, complete=complete)
        if m['legacy_october_peak_above_marker'] != x['criterion_violated']:
            raise ValueError('frozen flag differs')
        out.append(dict(seed=key[0], scenario=key[1], profile=key[2], arm=key[3],
                        duration_s=duration, complete=complete, rs_y_ohm=motor.rs,
                        stator_copper_j=x['stator_copper_j'], **m))
    if expected:
        raise ValueError(f'{len(expected)} missing trials')
    return sorted(out, key=lambda x: (x['seed'],x['scenario'],x['profile'],x['arm']))


def main():
    source = ROOT/'experiments/real_adc_faults/pilot_20261014/rows.jsonl'
    out = ROOT/'research/current_basis'
    out.mkdir(parents=True, exist_ok=True)
    bundle = json.loads(DEFAULT_BUNDLE.read_text(encoding='utf-8'))
    nameplate = bundle['starting_regime']['nameplate']
    if nameplate['connection'] != 'D':
        raise ValueError('expected delta catalogue profile')
    refs = sine_references(nameplate['line_current_a'])
    data = derive([json.loads(l) for l in source.read_text(encoding='utf-8').splitlines()], bundle)
    with (out/'archive_current.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, list(data[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(data)
    full = [r for r in data if r['complete']]
    def summary(rows):
        return dict(count=len(rows),
                    max_peak_ab_a=max((x['peak_alpha_beta_a'] for x in rows),default=None),
                    max_line_rms_pooled_a=max((x['line_rms_pooled_a'] for x in rows),default=None),
                    above_october_marker=sum(r['legacy_october_peak_above_marker'] for r in rows),
                    above_sine_peak_reference=sum(r['peak_alpha_beta_a']>refs['line_sine_peak_a'] for r in rows),
                    above_catalogue_pooled_rms_reference=sum(r['line_rms_pooled_a']>refs['line_rms_a'] for r in rows))
    answer = dict(source=str(source.relative_to(ROOT)),rows_lf_sha256=hashlib.sha256(
        source.read_bytes().replace(b'\r\n',b'\n')).hexdigest(),incomplete=len(data)-len(full),
        catalogue_sine_references=refs,complete=summary(full),hardware_overcurrent=None,
        profiles={p:summary([x for x in full if x['profile']==p]) for p in PROFILES})
    text=json.dumps(answer,allow_nan=False,indent=2)
    (out/'archive_summary.json').write_text(text+'\n',encoding='utf-8')
    print(text)


if __name__ == '__main__':
    main()
