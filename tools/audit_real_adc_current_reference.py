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
        cfg, motor = self.config, self.motor
        d = cfg.flux_reference/motor.lm*min(1., time_s/.05)
        flux = math.hypot(estimate[2], estimate[3])
        torque = 2*motor.inertia*cfg.speed_bandwidth*(speed_reference-estimate[4])+self.speed_integral
        if cfg.load_feedforward:
            torque += float(np.clip(estimate[5], -cfg.torque_limit, cfg.torque_limit))
        torque = float(np.clip(torque, -cfg.torque_limit, cfg.torque_limit)) if time_s >= cfg.preflux_s else 0.
        qlimit = math.sqrt(max(0., cfg.current_limit**2-d*d))
        q = float(np.clip(torque/(1.5*motor.pole_pairs*(motor.lm/motor.lr)*max(flux, .08)), -qlimit, qlimit))
        records.append((time_s, motor.lm, d, q, math.hypot(d, q)))
        return super().command(estimate, speed_reference=speed_reference, vdc=vdc, time_s=time_s, dt=dt)


def main():
    out = ROOT/'experiments/real_adc_faults/pilot_20261014'
    result = json.loads((out/'results.json').read_text())
    original = max(result['rows'], key=lambda r: r['peak_current_a'])
    study.CurrentOnlySpeedFOC = AuditedFoc
    nominal = study.nominal_motor(json.loads(study.DEFAULT_BUNDLE.read_text()))
    row, _ = study.run_trial(nominal, original['seed'], original['scenario'], original['profile'], original['arm'], trace=False)
    assert row['tape_sha256'] == original['tape_sha256'] and row['failure'] == original['failure']
    for key in ('tracking_mae_rad_s', 'stator_copper_j', 'peak_current_a'):
        assert math.isclose(row[key], original[key], rel_tol=1e-12, abs_tol=1e-12)
    values = np.array(records)
    audit = dict(seed=original['seed'], scenario=original['scenario'], profile=original['profile'], arm=original['arm'],
        seed_already_consumed=True, new_confirmation=False, hardware_operated=False,
        identical_input_measurement_tape=True, identical_outcome_metrics=True,
        configured_current_limit_a=1.25, max_id_reference_a=float(values[:, 2].max()),
        max_reference_norm_a=float(values[:, 4].max()), reference_over_limit_steps=int(np.sum(values[:, 4] > 1.25+1e-10)),
        minimum_estimated_lm_h=float(values[:, 1].min()),
        source_level_min_lm_h=nominal.lm*math.exp(-.7),
        source_level_max_unclipped_id_a=.35/(nominal.lm*math.exp(-.7)))
    (out/'current_reference_audit.json').write_text(json.dumps(audit, indent=2), encoding='utf-8')
    print(json.dumps(audit, indent=2), flush=True)


if __name__ == '__main__': main()
