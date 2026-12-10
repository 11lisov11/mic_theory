# Asymmetric current-noise test, 2026-10-04

Status: **host-only counterexample to a naive C6 current-residual symmetry**.
This is an uncertainty-calibration finding, not a new motor-control law,
hardware result, or worldwide novelty claim.

## Question and frozen protocol

Does the sixfold rotation of measured-current prediction residuals remain
area-efficient when the two measured alpha-beta current channels have
different, correlated noise? The alpha-beta induction-motor plant, nominal
FCS controller, randomized motor parameters, 80 V simulated DC bus and
10 kHz step are shared across both arms. The policy receives only noisy
stator current, its own model estimates, commanded vector and known DC
voltage. Plant rotor angle, flux, speed and exact load do not enter it.

The *isotropic* arm has Gaussian sensor standard deviations (0.01, 0.01) A
and zero cross-correlation. The *anisotropic* arm has (0.01, 0.03) A and
correlation 0.4 in stationary alpha-beta coordinates. These are chosen
synthetic perturbations, **not measured noise parameters of the real ADC**.
Both arms use the same motor/command seeds for each split.

Four fixed candidate regions use the same 95% whole-trajectory split-
conformal calibration: a global axis-aligned box, a C6-rotated box based on
the measured current sector, a continuous measured-current rotation, and a
global covariance-estimated ellipse. The ellipse centre/covariance are fitted
only on training trajectories; its radius is calibrated on separate
trajectories. This is a stronger baseline than comparing C6 only with a raw
box. The experiment first used two pilot splits for smoke testing, then
froze the methods and evaluated a separate 20-split holdout (seed 20261008).
Each holdout split contains 100 training, 200 calibration and 300 untouched
test trajectories, each with 40 scored PWM steps after burn-in. Coverage is
counted at the whole-trajectory level, 6,000 test trajectories per method
per arm.

## Holdout

| Noise arm | Region | Mean area, A^2 | Trajectory coverage |
| --- | --- | ---: | ---: |
| Isotropic | Raw box | 0.008867 | 5712/6000 (95.20%) |
| Isotropic | C6 current box | 0.008963 | 5711/6000 (95.18%) |
| Isotropic | Continuous-current box | 0.009054 | 5721/6000 (95.35%) |
| Isotropic | Global ellipse | 0.008004 | 5721/6000 (95.35%) |
| Anisotropic | Raw box | 0.026942 | 5729/6000 (95.48%) |
| Anisotropic | C6 current box | 0.065205 | 5740/6000 (95.67%) |
| Anisotropic | Continuous-current box | 0.065418 | 5754/6000 (95.90%) |
| Anisotropic | Global ellipse | 0.021979 | 5708/6000 (95.13%) |

The C6/ellipse paired area ratio is 1.120 under isotropic noise, split-
bootstrap 95% interval [1.102, 1.139]. Under anisotropic noise it is
2.969 [2.896, 3.048]. The *paired change* of this ratio between arms is
1.849 [1.775, 1.930], resampling whole split pairs. Coverage remains
near nominal for both methods; the C6 region is not buying a comparable
coverage improvement for its roughly threefold area in the anisotropic arm.
All split rows, source SHA-256 hashes and exact interval values are in
`experiments/asymmetric_current_noise/holdout_20261008.json` and
`experiments/asymmetric_current_noise/analysis_20261008.json`.

## Interpretation and boundary

Sixfold rotation is a property of an idealized electrical geometry, not
automatically of the *measurement system*. A fixed alpha-beta noise
covariance with unequal variances and nonzero correlation does not rotate
with the current sector. Pooling residuals after C6 rotation therefore
mixes noise orientations and inflates an axis-aligned calibrated box.
This is a simulation-supported explanation, not a proof about every motor,
ADC arrangement or noise process. The ellipse benefits from its fitted
covariance and does not itself select inverter vectors or regulate speed.

The finding rules out carrying the earlier hidden-state C6 advantage
directly into a measured-current controller. Before proposing an
information-aware probing law, its risk/uncertainty geometry must include
channel covariance estimated from *training* measurements. A next test
must compare such a law against covariance-aware Kalman/observer and
noise-robust MPC baselines at matched current ripple and switching rate,
with independent motor and sensor shifts. A result on calibrated region
area alone would not support an efficiency or torque-control claim.

Relevant prior art already studies [noise covariance in sensorless
induction-machine EKF/UKF estimation](https://ieeexplore.ieee.org/document/8952756/)
and [robust MPC of drives under measurement noise](https://ieeexplore.ieee.org/document/11131322/).
The exact C6/noise interaction tested here should be checked against a
broader literature search before any originality statement.

## Reproduce

```text
python -m pytest tests/test_asymmetric_current_noise.py tests/test_analyze_asymmetric_current_noise.py -q -p no:cacheprovider
python tools/study_asymmetric_current_noise.py --seed 20261008 --splits 20 --train 100 --calibration 200 --test 300 --steps 40 --out experiments/asymmetric_current_noise/holdout_20261008.json
python tools/analyze_asymmetric_current_noise.py --input experiments/asymmetric_current_noise/holdout_20261008.json --out experiments/asymmetric_current_noise/analysis_20261008.json
```

All work was done in the existing dirty/untracked research checkout. No
connected hardware was commanded.
