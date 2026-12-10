# Audit of the common control-method simulation interface

Status: host simulation only, 2026-10-04. No hardware or power-stage test.

## Question and method coverage

Can the current common simulator support a fair claim about *sensorless* control?
This audit covers eight local implementations: protected AI-PWM H1, one-step
FCS-MPC, FOC-SVM, hysteresis DTC, DTC-SVM, deadbeat current control,
"sensorless adaptive FOC", and neural horizon PWM H2. These are code variants,
not a comprehensive survey of every published controller. Scalar V/f exists in
`control/scalar_vf.py` but has no equivalent two-level-inverter adapter here, so
it is not ranked against the eight methods.

## Measurement-contract finding

The shared trial runner passes `real_motor.state` as `measured_state` whenever
feedback is requested. That object includes stator and rotor fluxes, rotor
speed, and temperatures. It is the internal state of the numerical plant, not
a signal obtainable from the proposed current/voltage measurements. Several
controllers overwrite their twins from it. In particular, the implementation
named `sensorless_adaptive_foc_baseline` reads rotor flux directly from this
object before making its MRAS speed update. The runner also supplies the exact
simulated load torque to every controller. The safety input is the exact
simulated current magnitude, not an instrument/noise model in these scenarios.
Thus the existing cross-controller table is **not** a deployable sensorless
comparison, regardless of which method has the lowest numerical speed error.

The paired audit removes only the `measured_state` delivery. It leaves current
magnitude, exact load torque, DC voltage, commands, plant, switching constraints,
and randomized motor parameters unchanged. This isolates dependence on that
state channel. The no-state arm is an ablation, **not** a working sensorless
observer: withholding all state corrections is not equivalent to replacing
them with a current-based estimator.

## Protocol

- Host-only two-level-inverter/alpha-beta induction-motor simulation.
- Two scenarios: load step and stator-resistance error; 20 untouched seeds
  38000-38019, 2500 PWM steps (0.25 s) per arm.
- Eight controllers x two scenarios x 20 seeds x two measurement policies =
  640 trials / 320 paired comparisons. Both arms of each pair use the same
  randomized motor parameters.
- Mean absolute mechanical-speed error is the diagnostic outcome. Positive
  `no-state minus oracle` means lower error with simulator-state access.
- For the family of 16 controller/scenario effects, uncertainty is estimated
  by resampling whole seed groups and using an approximate max-absolute-t
  95% simultaneous interval (10,000 resamples). The simultaneity adjustment
  matters: unadjusted per-cell intervals are not evidence for a familywise
  discovery after examining all 16 cells.
- The study recorded SHA-256 hashes of all imported simulation/controller
  sources. All hashes still matched at report time. The shared runner and
  several controller files are currently untracked or dirty in the worktree;
  this result is reproducible from the captured workspace, not yet from a
  clean checkout of the repository.

## Result

Mean absolute speed error is in rad/s. The interval is for the paired effect
`no-state minus oracle`, also in rad/s. Values are rounded for display only.

| Scenario | Local method | Oracle | No state | Paired effect | Simultaneous 95% interval |
| --- | --- | ---: | ---: | ---: | ---: |
| Load step | AI-PWM H1 | 55.69 | 61.26 | +5.57 | [-7.25, 18.38] |
| Load step | FCS-MPC | 62.04 | 62.10 | +0.05 | [-19.72, 19.83] |
| Load step | FOC-SVM | 77.91 | 79.11 | +1.21 | [-1.07, 3.48] |
| Load step | DTC hysteresis | 85.59 | 85.34 | -0.25 | [-2.98, 2.48] |
| Load step | DTC-SVM | 70.27 | 69.61 | -0.67 | [-2.90, 1.57] |
| Load step | Deadbeat current | 87.76 | 87.97 | +0.21 | [-0.11, 0.53] |
| Load step | Adaptive FOC | 87.39 | 87.24 | -0.15 | [-0.30, 0.0014] |
| Load step | Neural horizon H2 | 61.00 | 60.03 | -0.97 | [-15.14, 13.20] |
| Rs error | AI-PWM H1 | 54.32 | 58.47 | +4.15 | [-6.75, 15.05] |
| Rs error | FCS-MPC | 59.85 | 58.98 | -0.87 | [-17.25, 15.51] |
| Rs error | FOC-SVM | 78.15 | 80.66 | +2.51 | [-0.17, 5.18] |
| Rs error | DTC hysteresis | 83.74 | 85.72 | +1.98 | [-5.03, 9.00] |
| Rs error | DTC-SVM | 69.28 | 71.36 | +2.08 | [-0.79, 4.95] |
| Rs error | Deadbeat current | 87.14 | 88.09 | +0.94 | [-0.59, 2.48] |
| Rs error | Adaptive FOC | 85.34 | 86.70 | +1.36 | [-0.82, 3.54] |
| Rs error | Neural horizon H2 | 55.47 | 57.33 | +1.86 | [-15.76, 19.48] |

The oracle arm received 780,168 full-state payloads in total; the no-state
arm received zero. Every one of the 16 simultaneous intervals includes zero.
There were zero detected shoot-through violations in these synthetic traces;
that is a narrow simulated safety check, not validation of physical gate
timing, motor start-up, or mains operation. Mean speed errors remain large,
and a 0.25 s startup/disturbance window is not a steady-state assessment.
Neither AI superiority nor equivalence of the two feedback policies follows.

## Next experiment required for a fair comparison

1. Define one physically available input contract: sampled phase currents
   (with offsets, ADC timing, noise, clipping and missing samples), measured
   DC-bus voltage, commanded switch vector, timestamps, and optional AS5600
   only in explicitly sensor-equipped arms. Do not pass plant flux, speed,
   angle, temperature or exact load torque as runtime measurements.
2. Connect each method through an adapter/observer that consumes that same
   contract. For FOC/DTC/MPC, state estimates must be reconstructed from the
   allowed measurements. Rename or rewrite the "sensorless" FOC baseline so
   it cannot read simulator flux. Add a V/f adapter to the same inverter and
   safety interface.
3. Freeze tuning on training seeds, then evaluate independent held-out motor
   draws and scenarios: zero/low speed, startup under load, reversals,
   regeneration, field weakening, sensor errors, drift, and degradation.
   Measure tracking, current, losses, ripple, switching, latency and failure
   rate with predeclared acceptance thresholds and simultaneous uncertainty.
4. Only after that consider MCU resource/timing tests and isolated low-voltage
   hardware. This report does not authorize high-voltage tests.

Reproduce the audit in the present workspace:

```text
python tools/study_control_feedback_oracle.py --seed-offset 38000 --seeds 20 --steps 2500 --out experiments/control_methods/feedback_oracle_holdout
python tools/analyze_control_feedback_oracle.py --trials experiments/control_methods/feedback_oracle_holdout/trials.csv --out experiments/control_methods/feedback_oracle_holdout/simultaneous_analysis.json
python -m pytest tests/test_control_feedback_oracle.py tests/test_control_feedback_analysis.py -q -p no:cacheprovider
```
