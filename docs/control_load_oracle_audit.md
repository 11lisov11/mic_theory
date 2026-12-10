# Exact-load-torque oracle ablation across eight local controllers

Status: synthetic host simulation, 2026-10-04. No hardware or power-stage use.

## Hypothesis

The common runner passes the plant's exact `load_torque_nm` to every
controller. This is not an available measurement on the proposed drive.
Hypothesis: withholding it while holding the plant and all other inputs fixed
will reveal how much the reported controller performance relies on that oracle.
This is a sensitivity audit, not a proposal to use zero as a load observer.

Both arms suppress the full `real_motor.state` feedback payload found in the
previous [measurement-contract audit](control_methods_measurement_audit.md).
The `load_known` arm passes the exact plant load; `load_hidden` passes zero to
the controller but **does not** remove the actual mechanical load from the
plant. Exact simulated current magnitude and DC voltage remain available.
Consequently neither arm is a validated current-only sensorless implementation.
No true rotor angle is passed to a working controller.

## Predeclared protocol

- Eight unchanged local controllers: protected AI-PWM H1, FCS-MPC, FOC-SVM,
  hysteresis DTC, DTC-SVM, deadbeat current, adaptive FOC and neural H2.
- Two scenarios: load step and stator-resistance error. Pilot seeds
  39000-39002 were only used to validate the instrumented runner. Holdout
  seeds 39100-39119 were then run with the same fixed code and 2500 PWM steps
  (0.25 s) per arm.
- 320 paired comparisons / 640 trials. Within a pair, the random motor draw,
  trajectory, current, voltage model and switch constraints are identical.
- Outcome: mean absolute mechanical-speed error in rad/s. Effect is
  `load_hidden - load_known`; positive means the exact-load arm has lower
  error. Seed-group resampling and approximate max-absolute-t 95% simultaneous
  intervals cover the family of 16 controller/scenario cells (10,000 draws).
- Source SHA-256 values and base plant/inverter parameters are stored in
  `experiments/control_methods/load_oracle_holdout/summary.json`. The source
  hashes matched at reporting time. Some imported control modules remain
  untracked or dirty in the current workspace; a clean checkout alone cannot
  yet reproduce this study.

## Holdout result

| Scenario | Method | Known | Hidden | Hidden - known | Simultaneous 95% interval |
| --- | --- | ---: | ---: | ---: | ---: |
| Load step | Deadbeat current | 86.374 | 86.375 | +0.001 | [0.000, 0.001] |
| Load step | DTC hysteresis | 84.952 | 84.952 | 0.000 | [0.000, 0.000] |
| Load step | DTC-SVM | 74.096 | 74.007 | -0.089 | [-0.128, -0.051] |
| Load step | FCS-MPC | 52.268 | 52.266 | -0.003 | [-0.033, 0.027] |
| Load step | FOC-SVM | 81.419 | 81.350 | -0.069 | [-0.099, -0.040] |
| Load step | AI-PWM H1 | 59.441 | 59.442 | +0.001 | [-0.039, 0.040] |
| Load step | Neural H2 | 56.831 | 56.781 | -0.050 | [-0.112, 0.012] |
| Load step | Adaptive FOC | 86.214 | 86.214 | 0.000 | [0.000, 0.000] |
| Rs error | Deadbeat current | 83.005 | 83.153 | +0.148 | [0.097, 0.199] |
| Rs error | DTC hysteresis | 81.757 | 81.757 | 0.000 | [0.000, 0.000] |
| Rs error | DTC-SVM | 73.538 | 73.315 | -0.222 | [-0.298, -0.147] |
| Rs error | FCS-MPC | 51.509 | 51.489 | -0.020 | [-0.228, 0.187] |
| Rs error | FOC-SVM | 79.156 | 79.168 | +0.012 | [0.003, 0.021] |
| Rs error | AI-PWM H1 | 57.932 | 57.116 | -0.816 | [-1.221, -0.411] |
| Rs error | Neural H2 | 56.415 | 56.758 | +0.343 | [0.246, 0.439] |
| Rs error | Adaptive FOC | 82.588 | 82.588 | 0.000 | [0.000, 0.000] |

Table values are rounded to three decimals; the machine-readable summary
retains full precision (for example, the load-step deadbeat lower bound is
+0.000424 rad/s, not exactly zero).

Eight of 16 intervals exclude zero in this synthetic comparison, including
one near-zero deadbeat effect that has negligible engineering magnitude. The
largest absolute mean change is 0.816 rad/s (about 1.4% of that cell's
known-load error), and the direction varies by method. This **does not**
establish that hiding the load improves control: the hidden arm receives an
unrealistic constant-zero load estimate, the current signal is idealized,
and the 0.25 s startup/disturbance window is not a steady-state or hardware
test. There is no consistent benefit across scenarios for H1 or H2.

All 320 known-load trials together delivered a nonzero exact torque to the
controller 600,000 times; the hidden arm delivered it zero times. Both arms
delivered zero full-state payloads. There were zero detected abstract
shoot-through violations. That safety metric says nothing about real IPM
dead-time, ADC synchronization or suitability for mains energization.

## Consequence for the next comparison

The exact-load channel should be removed from any claim about deployable
sensorless control. Each controller instead needs a causal load estimate or
a robust uncertainty interval computed from *the same* physically available
phase-current and voltage samples. To fairly rank control methods, first
implement that measurement contract, then tune on training seeds and repeat
independent holdouts with load changes, parameter drift, low-speed operation,
and simultaneous uncertainty on tracking, current, switching and failures.
Scalar V/f still requires an adapter to the common inverter interface.

Reproduce in the present workspace:

```text
python tools/study_control_load_oracle.py --seed-offset 39100 --seeds 20 --steps 2500 --out experiments/control_methods/load_oracle_holdout
python -m pytest tests/test_control_load_oracle.py tests/test_control_feedback_analysis.py -q -p no:cacheprovider
```
