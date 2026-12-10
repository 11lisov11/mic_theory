# Current-only coupled preview and finite-belief prerequisite

## Result

The known-input/held-voltage proxy has been replaced by an isolated feedback
preview containing the current-only joint EKF, delayed current correction and
replay, current/speed PI memory, final-voltage current projection and antiwindup.
Hypothetical physical state and observer estimate are separate; hypothetical
speed/flux/parameters are NEVER sent directly to the policy. No deployed selector.

8 OLD fixed80 motor trajectories (108200--108201 x4cases) reproduced tracking,
estimation, copper, current peak, torque ripple and reference budget within
relative1e-10/absolute1e-12.16 estimated-only anchors captured AFTER correction
before command at.35/.8s. No new independent seeds or holdout were used.

Point/common-noise futures: 96 complete100ms10/40/80Hz forecasts,
0 failures, 0 hypothetical
1.35A criterion breaches, maximum 0.944211649A.
All three spectra have equal finite complete-cycle5% reference budgets.
20ms central finite-difference checks: 224/224
local directions usable; 0 changed branches,
0 nonconvergent, 16/16 anchors
wholly usable at the REGISTERED tiny perturbations. This is numerical convergence,
not an independent analytic derivative proof or a physical uncertainty guarantee.

Finite captured-P10 plus ASSUMED1V voltage/.01A sensor-offset prior:
1392 previews (1344 weighted latent points plus48centers),
0 failed points, 127 criterion breaches,
max hypothetical current 1.853403687A,
191/1344 finite points change at least one
projection/antiwindup/parameter-bound/robust-NIS branch relative to their center.
8/48 cells pass the finite-point diagnostic criterion.
No failed point was discarded or surviving weights renormalized.

## All Frequencies, Not Only Minima

| Scenario | Hz | Mean finite estimation risk | Max hypothetical current A | Changed-branch points /112 | Failed points |
|---|---:|---:|---:|---:|---:|
| nominal | 10 | 120.271 | 1.719176 | 15 | 0 |
| nominal | 40 | 118.501 | 1.725347 | 16 | 0 |
| nominal | 80 | 117.522 | 1.754999 | 16 | 0 |
| parameter_drift | 10 | 121.96 | 1.804123 | 16 | 0 |
| parameter_drift | 40 | 125.428 | 1.826739 | 16 | 0 |
| parameter_drift | 80 | 125.347 | 1.853404 | 16 | 0 |
| composite | 10 | 117.411 | 1.810383 | 16 | 0 |
| composite | 40 | 124.672 | 1.816135 | 16 | 0 |
| composite | 80 | 125.595 | 1.826178 | 16 | 0 |
| slow_composite | 10 | 39.7356 | 1.372263 | 16 | 0 |
| slow_composite | 40 | 38.8731 | 1.373396 | 16 | 0 |
| slow_composite | 80 | 38.8403 | 1.408970 | 16 | 0 |

Diagnostic minimum choices: {'None': 13, '40': 1, '80': 1, '10': 1}. Minimum/80 ratios in
analysis.json are <=1 by construction when80 is feasible. They are NOT
actual speed-error, energy, efficiency or statistical improvements. Risk is
speed-estimation squared error (1rad/s normalization) plus flux-norm-estimation
squared error (.02Wb normalization), not command tracking.

## Interpretation And Limits

Violations by Cholesky column: {10: 65, 11: 62}; changed branches:
{10: 96, 11: 95}. Columns10/11 are PURE independent stationary-alpha/beta
voltage-bias directions, not mixed parameter directions. Their cubature amplitude
is +/-sqrt(14)*1V = +/-3.741657V, NOT +/-1V. All127 criterion breaches and all191
changed-branch points come from these directions in THIS assumed prior/grid.
Other tested initial-state/parameter/sensor-offset directions do not breach the
criterion here; this does not exclude other disturbances or certify robustness.
The fixed-alpha/beta constant bias model is NOT a demonstrated description of
real inverter error; actual current-dependent switching distortions can be
different. These results identify a model-sensitive hypothesis, not a measured
hardware fault. Next isolate voltage-bias estimation versus parameter adaptation.

Infinitesimal branch stability must not automatically be extrapolated to a finite
uncertainty distribution. Use the recorded finite-point outcomes before proposing
a covariance-only optimizer. Smooth local maps can coexist with different
finite-point feedback branches; neither alone establishes calibrated Bayes risk.

Captured P10 is an EKF covariance, not experimentally verified uncertainty.
Nuisance priors are assumed independent. Cubature is a finite moment rule, not a
worst-case envelope or a credible probability certificate. Noise, quantization,
impulses, process draws and online drift are absent in the finite-prior audit.
Reference speed is HELD at its anchor, unlike a full live speed ramp.
Three pre-horizon delayed samples are omitted because the prior replay ring was
not captured. Future Gaussian/noise comparisons in the parent use only one
registered realization per anchor. All anchors are reused OLD training data;
late load recovery and severe current-limit corners are not covered.

The motor remains linear isotropic/averaged-voltage: no absolute shaft angle,
actual PWM gates/deadtime/saturation/skin/core/acoustic validation. Current1.35A
is an alpha-beta research criterion, not phase RMS/IPM/nameplate/hardware approval.
No new law, novelty, hardware test, selector superiority or statistical gain.

## Next Test

First preregister a CURRENT-only nuisance-bias observer ablation against the
frozen joint10 observer: same initial estimates, voltage prior, samples, delays
and PI/filter, no access to hypothetical voltage bias. Verify Jacobians and
no-oracle behavior before interpreting control performance. This targets the
identified disturbance rather than tuning frequencies on reused outcomes.

Then register a causal branch-aware finite-belief selector with explicit failure
and current-risk rejection. Fixed80 is a fallback ONLY if it passes the same
criterion; when all candidates fail, reject the preview rather than declare a
safe fallback. First audit posterior calibration
and observer-error coverage on training trajectories, include actual command ramp
and full timestamp replay, compute host cost. Then freeze it BEFORE fresh common-
seed full-loop comparisons versus equally budgeted fixed80. Final holdout remains
closed until a selection rule and primary control/cost/regret gates are frozen.

## Reproducibility

Raw coupled SHA256: `2dc4d7b5c6e29ab3604c67b779a6063e1cb820e409bd033c61446bd1fbe24d64`.
Raw finite-belief SHA256: `766f6489e879f9e5b33db9ac3674ae57d25c2206d47ca7eddf041adcb0a3537e`.
Source dependencies recorded and rechecked; manifests do not freeze this derived
report/plot tool. Runtime is host-only, not MCU execution timing.
Protocols: docs/current_only_coupled_preview_protocol.md and
docs/coupled_finite_belief_protocol.md. Final tests documented in checkpoint.
