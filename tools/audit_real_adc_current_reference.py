"""Read-only instrumentation on an already-consumed trajectory; no retuning."""
import json
import math
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import tools.study_real_adc_faults as study

Original = study.CurrentOnlySpeedFOC
records = []


class AuditedFoc(Original):
    def command(self, estimate, *, speed_reference, vdc, time_s, dt):
        voltage = super().command(estimate, speed_reference=speed_reference, vdc=vdc, time_s=time_s, dt=dt)
        d, q = self.last_reference
        records.append((time_s, self.motor.lm, d, q, math.hypot(d, q)))
        return voltage


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="New run directory, never the frozen October pilot")
    out = parser.parse_args().out
    records.clear()
    result = json.loads((out/'results.json').read_text())
    if not all('dq_command_excess_steps' in x for x in result['rows']):
        raise ValueError("Use the archived code revision to replay archived controllers")
    original = max(result['rows'], key=lambda r: r['peak_current_a'])
    nominal = study.nominal_motor(json.loads(study.DEFAULT_BUNDLE.read_text()))
    from unittest.mock import patch
    with patch.object(study, 'CurrentOnlySpeedFOC', AuditedFoc):
        row, _ = study.run_trial(nominal, original['seed'], original['scenario'], original['profile'], original['arm'], trace=False)
    assert row['tape_sha256'] == original['tape_sha256'] and row['failure'] == original['failure']
    for key in ('tracking_mae_rad_s', 'stator_copper_j', 'peak_current_a'):
        assert math.isclose(row[key], original[key], rel_tol=1e-12, abs_tol=1e-12)
    values = np.array(records)
    audit = dict(seed=original['seed'], scenario=original['scenario'], profile=original['profile'], arm=original['arm'],
        seed_already_consumed=True, new_confirmation=False, hardware_operated=False,
        identical_input_measurement_tape=True, identical_outcome_metrics=True,
        configured_current_limit_a=original['dq_command_budget_a'], max_id_reference_a=float(values[:, 2].max()),
        max_reference_norm_a=float(values[:, 4].max()), reference_over_limit_steps=int(np.sum(values[:, 4] > original['dq_command_budget_a']+1e-10)),
        minimum_estimated_lm_h=float(values[:, 1].min()),
        source_level_min_lm_h=nominal.lm*math.exp(-.7),
        source_level_max_unclipped_id_a=.35/(nominal.lm*math.exp(-.7)))
    (out/'current_reference_audit.json').write_text(json.dumps(audit, indent=2), encoding='utf-8')
    print(json.dumps(audit, indent=2), flush=True)


if __name__ == '__main__': main()
