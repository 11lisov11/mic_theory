"""Run only the four already-consumed validation examples with the corrected FOC."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.study_real_adc_faults import DEFAULT_BUNDLE, SEEDS, nominal_motor, run_trial


def main():
    seed = int(sys.argv[1])
    if seed not in SEEDS:
        raise ValueError("October pilot seeds only")
    model = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding='utf-8')))
    result, _ = run_trial(model, seed, 'inverter_phase', 'low_speed', 'adaptive_motor', trace=False)
    if result['failure'] or result['completed_steps'] != 12000 or result['dq_command_excess_steps']:
        raise RuntimeError(str(result))
    keys = ('seed', 'profile', 'arm', 'scenario', 'completed_steps', 'dq_command_peak_a',
            'dq_command_budget_a','dq_command_excess_steps', 'peak_alpha_beta_a',
            'line_rms_pooled_a', 'stator_copper_j', 'tracking_mae_rad_s', 'tape_sha256',
            'legacy_october_peak_above_marker', 'hardware_overcurrent')
    print(json.dumps({k:result[k] for k in keys}, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
