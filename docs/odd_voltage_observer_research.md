# Odd-voltage nuisance observer: consumed common-command pilot

## Scope

Two new fixed arms: Odd12 uses d_j*tanh(i_est_j/0.05 A); Constant+odd14 adds
c_j. Both use zero-mean nuisance coefficients, 1 V^2 independent prior, Q=0.
The odd basis is evaluated on the observer's OWN estimated current at every
RK4 stage. Analytic transition includes this current dependence. Assumed basis
and covariance are not measured converter physics. Neither observer controls
the plant in this experiment. Baselines remain frozen joint10 and Constant12.

12 identical-command/received-current tapes, ONE previously consumed seed108204.
24/24 registered new replays; completed 24,
failures 0. No hidden-state, actual-voltage,
disturbance-label inputs or new seed consumption. Holdouts were not opened.

## All Outcomes

Each table cell is measured-current PRIOR prediction RMS[A] / Gaussian NLL.
Scores are timestamp priors before correction and robust inflation, samples>=.8s.
These are not physical speed/flux accuracy or closed-loop improvement. Every
disturbance and unfavorable outcome is retained; see raw for NIS and NIS>25.

| Evaluation case / disturbance | Joint10 | Constant12 | Odd12 | Constant+odd14 |
|---|---:|---:|---:|---:|
| nominal / none | 0.032023216 / -5.2641189 | 0.032023276 / -5.2640739 | 0.032021554 / -5.2648007 | 0.032024677 / -5.2641316 |
| nominal / constant | 0.79382226 / 806.43 | 0.032758505 / -5.1829795 | 0.75150988 / 663.61896 | 0.03277004 / -5.1812546 |
| nominal / current_sign | 0.037567711 / -4.2813487 | 0.037679009 / -4.2732331 | 0.032116038 / -5.2667081 | 0.032137168 / -5.2636585 |
| parameter_drift / none | 0.032172812 / -5.2602092 | 0.032172092 / -5.2601606 | 0.03217408 / -5.2606881 | 0.032171265 / -5.2607107 |
| parameter_drift / constant | 1.1270356 / 1221.0824 | 0.035545509 / -5.1226686 | 0.76265534 / 883.67475 | 0.035284646 / -5.1321586 |
| parameter_drift / current_sign | 0.038025181 / -4.3300419 | 0.038036525 / -4.3289727 | 0.032533141 / -5.2718675 | 0.032543416 / -5.2712889 |
| composite / none | 0.0362935 / -4.0980683 | 0.036289814 / -4.0983616 | 0.036289266 / -4.098982 | 0.036291329 / -4.0989293 |
| composite / constant | 0.28472206 / 106.64859 | 0.03798753 / -3.9573139 | 0.24125547 / 72.715953 | 0.037991022 / -3.9567566 |
| composite / current_sign | 0.041718325 / -3.0454843 | 0.041721264 / -3.043777 | 0.036471749 / -4.0703342 | 0.036470006 / -4.0706419 |
| slow_composite / none | 0.037825864 / -4.0371937 | 0.03777583 / -4.0374698 | 0.03799432 / -4.0445584 | 0.037777324 / -4.0453222 |
| slow_composite / constant | 0.14070717 / 6.5361624 | 0.039631517 / -3.9198066 | 0.071704099 / -1.7047896 | 0.039595414 / -3.9215288 |
| slow_composite / current_sign | 0.042735561 / -3.5379089 | 0.044216855 / -3.4333905 | 0.037698773 / -4.0255088 | 0.037677522 / -4.0261026 |

![Descriptive relative scores](C:/mic_theory/experiments/odd_voltage_observers/consumed_pilot_20261006/odd_voltage_scores.png)

## Descriptive Interpretation

On current_sign histories Odd12 RMS/joint10 ratios were 0.854884, 0.855568,
0.874238 and 0.882141 (11.79--14.51% lower measured-current prediction RMS).
Gaussian NLL also decreased in all four. These are point comparisons on ONE
CONSUMED seed, NOT independent statistical evidence or motor-control gains.
Constant+odd14 is close to Odd12 on odd distortions and to Constant12 on constant
distortions; no label-dependent working choice was made. Odd12 alone remains
poor on constant bias, and its low-speed no-distortion RMS is 0.4453% worse
than joint10 even while its NLL is lower. Keep this disagreement and all outcomes.

## Regression Problem

The focused363-test run retained one pre-existing legacy projection test failure
(362 passed). Independent rerun of that old test also failed without importing
the new odd observer. Its absolute off-diagonal tolerance1e-20 rejects3/40
registered draws; maximal normalized isotropy residual5.38e-16. Full diagnostic:
`frozen_projection_guard_diagnostic.json`. Frozen old source hashes unchanged.

A separate roundoff_isotropic_current_projection version normalizes the Gram
matrix and admits only64 machine-epsilon residual. Its own tests preserve
current/voltage budgets on all40 old draws and reject genuine anisotropy1e-8
across five gain scales. It is not substituted into historical controllers or
the odd-observer pilot, and does not rewrite the failed old regression as passed.

## Limits And Next Step

No statistical superiority, efficiency gain, new control-law, AI or hardware
claim. These12 histories are correlated within ONE consumed seed and include
baseline divergence. NLL and RMS may disagree. Low residual does not guarantee
correct speed/parameters or calibrated uncertainty. The alpha/beta odd basis is
a deliberate restricted comparator, not a complete three-phase deadtime model.

Keep the family design/prior fixed; next acquire the same registered histories
on the other already consumed training seed clusters108205--108209 before any
selector or fresh control experiment. Compare against both strong baselines,
retain adverse cases and test sensitivity/physical identifiability separately.
Motor110200--110219/99200--99219 and synthetic820700--820747 stay locked.
The isotropic motor still has no absolute mechanical shaft-angle information;
80Hz flux-reference probing is not PWM carrier frequency.

## Integrity And Reproduction

29 new pre-outcome tests passed; combined relevant old/new tests60 passed before
the pilot. This is a focused subset, not the full repo suite. All24 new observer outputs exactly reproduced on full repeated tapes. Focused regression: 363 tests, 1 failures, 0 errors, 0 skips. See recorded legacy-guard diagnostic below.
Raw SHA `232fdc4444ec7f5503888c7d2c5d94171a45ccfdad8282a843c1c3d1f8ede111`. All67 recorded source digests and
12 tape digests verified unchanged. Host runtime111.746s is not
an MCU timing benchmark. No historical evidence or controller source modified.

`python -m tools.study_odd_voltage_observers --out <FRESH_DIRECTORY> --jobs 6`
`python -m tools.audit_odd_voltage_observers <DIRECTORY> --raw-sha 232fdc4444ec7f5503888c7d2c5d94171a45ccfdad8282a843c1c3d1f8ede111 --jobs 6`
`python -m tools.report_odd_voltage_observers <DIRECTORY> --raw-sha 232fdc4444ec7f5503888c7d2c5d94171a45ccfdad8282a843c1c3d1f8ede111`
