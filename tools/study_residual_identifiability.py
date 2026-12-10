"""Deterministic local load/Rs information diagnostic, not closed-loop results."""

import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from control.current_residual_sensitivity import predicted_current_sensitivity, conditional_information
from tools.study_current_only_speed_loop import DEFAULT_BUNDLE, nominal_motor, physical_covariance


def build():
    motor = nominal_motor(json.loads(DEFAULT_BUNDLE.read_text(encoding="utf-8")))
    scales = [.05, .05, .02, .02, 5., .05, 1.]
    rows = []
    for speed in (0., 3., 150.):
        state = np.array([.4, .2, .14, .05, speed, .03])
        # Synthetic initial estimate, never copied from a plant's true state.
        for n in (16, 64, 256):
            t = np.arange(n)*.0001
            plans = {
                "none": np.zeros((n, 2)),
                "constant": np.tile([3., 0.], (n, 1)),
                "rotating_1250_hz": 3.*np.column_stack((np.cos(2*np.pi*1250*t), np.sin(2*np.pi*1250*t))),
                "four_axis": 3.*np.array([(1., 0.), (0., 1.), (-1., 0.), (0., -1.)])[np.arange(n)%4],
            }
            for name, probe in plans.items():
                commands = np.tile([30., 10.], (n, 1))+probe
                _, sensitivity = predicted_current_sensitivity(state, commands, .0001, motor)
                info = conditional_information(sensitivity, physical_covariance("anisotropic_noise"), scales)
                rows.append(dict(initial_estimated_speed_rad_s=speed, horizon_steps=n,
                    plan=name, rms_probe_voltage=float(np.sqrt(np.mean(np.sum(probe**2, axis=1)))), **info))
    _, zero = predicted_current_sensitivity(np.zeros(6), np.zeros((64, 2)), .0001, motor)
    zero_info = conditional_information(zero, physical_covariance("anisotropic_noise"), scales)
    result = dict(scope="local model-linearized information only; no control or novelty advantage demonstrated",
        motor_parameters_identified=False, hardware_claim=False, rows=rows,
        unexcited_zero_state=zero_info, parameter_scales=scales,
        initial_estimate_except_speed=[.4, .2, .14, .05, None, .03],
        dt_s=.0001, base_voltage=[30., 10.],
        source_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in (
            Path(__file__).resolve(), ROOT/"control/current_residual_sensitivity.py",
            ROOT/"control/current_only_induction_ekf.py", DEFAULT_BUNDLE)})
    output = ROOT/"experiments/current_residual_identifiability/local_diagnostic_20261004"
    output.mkdir(parents=True, exist_ok=True)
    (output/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    lines = ["# Local load/Rs identifiability diagnostic", "", result["scope"], "",
             "Initial states here are synthetic estimates, not measured motor operation. The independent current samples are assumed to share a known covariance, with no temporal correlation.",
             "Five initial-state directions are nuisance variables; load and Rs are target directions. Column scales are declared physical perturbations. Rank two alone is not statistical detectability.",
             "The zero-current/zero-flux unexcited condition gives zero local information for both targets. No estimator or AI can infer those perturbations from this model's identical zero-current trajectory.", "",
             "| Estimated speed rad/s | Horizon ms | Probe | Probe RMS V | Weakest scaled singular value | Residual cosine |",
             "|---:|---:|---|---:|---:|---:|"]
    for r in rows:
        cosine = "undefined" if r["residual_cosine"] is None else f"{r['residual_cosine']:.5f}"
        lines.append(f"| {r['initial_estimated_speed_rad_s']:g} | {r['horizon_steps']*.1:g} | {r['plan']} | {r['rms_probe_voltage']:.1f} | {r['smallest_singular_value']:.6g} | {cosine} |")
    lines += ["", "This is a diagnostic foundation for excitation-aware residual classification, not its validation. The short horizon need not be long enough to detect the weakest direction against measurement noise.",
              "Probes have equal vector RMS, not equal copper losses, final flux, mean voltage, torque disturbance or switching burden. The constant probe changes mean voltage; periodic probes have zero mean. Do not advertise a control improvement from this table.",
              "Unknown Rr/Lm, correlated ADC errors, closed-loop endogenous voltage plans and finite parameter changes need separate validation. No held-out controller seeds were used to design this diagnostic."]
    (output/"report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print(json.dumps(dict(cases=len(rows), unexcited_information=zero_info)))


if __name__ == "__main__":
    build()
