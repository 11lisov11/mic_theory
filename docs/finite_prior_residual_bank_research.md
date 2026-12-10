# Finite-prior diagnostic evidence under uncertain current noise

## Status and scope

New isolated track for issue #1, 2026-10-04. This is a residual-cause classifier
for a future measured-current sensorless observer, not a new drive controller.
It does not recover absolute mechanical angle, tune PWM, or validate hardware.
The prior ideal-cage angle-unobservability result remains unchanged.

The previous projected residual classifier discarded common terms that depend
on noise covariance. Its class posteriors therefore could not simply be
averaged across different noise models. This implementation instead uses
normalized absolute window likelihoods and finite initial-state uncertainty.

## Algorithm

Let r = measured current history minus nominal predicted history. For noise
component k and diagnostic class c, the locally linear Gaussian model is

    r = U_c z + e_k,   z ~ N(0,I),   e_k ~ N(0,C_k)
    Sigma_kc = C_k + U_c U_c^T
    log p(r|k,c) = -0.5 [d log(2 pi) + log det(Sigma_kc)
                         + r^T Sigma_kc^-1 r]
    p(c|r) = sum_k p(r|k,c) p(k) p(c)
             / sum_{k,j} p(r|k,j) p(k) p(j).

All classes retain five finite-prior initial-state directions. Class-specific
directions represent load, Rs, both, one two-axis sample impulse, or Rr/Lm bias.
Impulse position is integrated uniformly over all window samples. Rr/Lm
directions use nominal finite differences with fixed leakage inductances.
Woodbury/determinant-lemma calculations avoid dense window covariance solves;
tests compare every component/class likelihood to independent dense matrices.

Noise components are stationary AR(1) rho = 0/0.6 crossed with noise SD scale
1/1.5; spatial covariance is anisotropic and cross-correlated. The full noise
determinant and residual norm are retained before joint normalization. There
is no plug-in noise fit using the same residual as separate fresh evidence.

Class/noise priors are uniform. Wrong accepted class costs 1, rejection costs
0.4, correct class costs 0. Accept only if maximum posterior exceeds 0.6.
This is optimal only under those declared costs and a correct probability
model; nonlinear/mismatched real data need independent calibration.

## Frozen experiment

Protocol: `docs/finite_prior_residual_bank_protocol.md`, recorded before runs.
Training seeds 82200--82219: 2880 windows. Select strongest fixed covariance
from four candidates, keeping the same six class priors as the full bank.
Selection: rho=0, noise SD scale=1.5 (`fixed_r0_s15`), training risk 0.22465.

Untouched confirmation seeds 83200--83299: 14400 windows, 115200 decisions,
100 independent seed clusters. All methods share each seed's initial-state
errors, physical deviations, innovations and impulse position/amplitude.
24 cases cross speed 3/150 rad/s, window 1.6/12.8 ms, true rho 0/0.3/0.6 and
noise SD scale 1/1.5. True rho=0.3 lies between the frozen bank components.

Two prespecified comparisons use 10000 paired seed-bootstrap resamples,
analysis seed 97313, two-sided 97.5% percentile intervals. There are no failed
windows; source, motor bundle and frozen training hashes all match.

## Confirmation results

| Quantity | Selected fixed | Noise bank |
|---|---:|---:|
| Mean diagnostic risk | 0.2334028 | 0.2282778 |
| Accepted fraction | 55.764% | 55.639% |
| Error among accepted decisions | 10.125% | 9.136% |
| Brier score (six classes) | 0.39166 | 0.38219 |
| Wrong maximum-posterior label at confidence >=0.95 | 0.2778% | 0.0625% |
| False load/Rs/joint on Rr/Lm-bias windows | 2.625% | 2.208% |
| Rr/Lm-bias class accepted on those windows | 51.875% | 51.375% |

Primary full-grid difference bank minus fixed: -0.005125, CI97.5
[-0.008056, -0.002389]. Relative mean risk reduction is 2.196%, not a motor
efficiency or speed-tracking improvement. Accepted-error reduction is 9.761%
descriptive; it was not a separate prespecified inferential endpoint.

The same selected reference is also the best fixed model on confirmation.
Exploratory CI95 comparisons favor the bank against every fixed candidate;
that does not give simultaneous all-method/per-regime superiority.

One of 24 cases regresses: speed 3 rad/s, 12.8 ms window, true rho=0.3,
SD scale=1, risk increase +0.007. The short 1.6 ms windows often reject about
80% of cases. They do not provide reliable physical adaptation decisions.
See the complete per-scenario CSV rather than relying on the average.

Second primary screen, Rr/Lm-bias windows only: bank risk 0.218 versus 0.669
without a bias class, difference -0.451, CI97.5 [-0.491750,-0.409666]. False
load/Rs/joint actions fall from 42.042% to 2.208%. This ablation intentionally
removes the correct diagnostic hypothesis and is NOT the strong fair baseline:
adding a representable cause makes a large gain unsurprising. The fair evidence
for noise marginalization is the modest 2.196% gain against the full fixed model.

## Fresh-seed stress confirmation

Separate protocol recorded after the original confirmation, before generating
stress results: `docs/finite_prior_residual_stress_protocol.md`. New seeds
85200--85299, unchanged classifier and unchanged original training selection.
Four separate mismatch regimes, 57600 windows, 172800 decisions, 100 common
seed clusters. No failures. Duplicate nominal-rho rows in the rho=0.8 regime
are not counted as independent evidence. Five prespecified screens use paired
bootstrap CI99 (10000 resamples, seed 97314); all upper endpoints are negative.

| Generator-only mismatch | Fixed risk | Bank risk | Relative reduction | Difference CI99 |
|---|---:|---:|---:|---|
| Initial-state errors x2 | 0.294653 | 0.289347 | 1.801% | [-0.008875,-0.001708] |
| Load/Rs/impulse amplitudes x2 | 0.249292 | 0.242542 | 2.708% | [-0.011000,-0.002806] |
| Rr/Lm deviations x2 | 0.247000 | 0.241181 | 2.356% | [-0.008445,-0.003236] |
| Unknown rho=0.8, noise SD x1.5 | 0.389167 | 0.327875 | 15.749% | [-0.076083,-0.047083] |
| Whole balanced stress grid | 0.295028 | 0.275236 | 6.708% | [-0.024000,-0.015729] |

These are improvements against the original training-selected fixed reference,
not a stress-specific best fixed model. 22 of 96 individual scenario rows
regress descriptively; their list is retained in the separate stress report.
The largest increase is +0.020333 under doubled initial-state errors, speed
3 rad/s, 12.8 ms window, IID noise and SD scale 1. Individual cases were not
separate inferential endpoints; do not claim every operating point improves.

Unknown-noise accepted fraction falls from 60.521% to 51.833%, and accepted
error falls from 38.210% to 26.085%. Part of the risk improvement comes from
more rejection; the remaining accepted error is too high for unrestricted
parameter adaptation. The four stresses are not concurrent-fault tests.

Artifacts: `experiments/finite_prior_residual_bank/stress_20261004/`, including
raw results, statistics, CSV, report and visually checked PNG/SVG.
`tools/build_finite_prior_residual_stress_report.py` verifies source/input,
training and raw-result hashes, then recomputes statistics from raw trials
before accepting the saved analysis. No refitting is performed.

## Evidence and reproducibility

- Core: `control/finite_prior_residual_bank.py`.
- Training/test: `tools/study_finite_prior_residual_bank.py`.
- Analysis: `tools/analyze_finite_prior_residual_bank.py`.
- Raw training: `experiments/finite_prior_residual_bank/training_20261004/results.json`.
- Raw confirmation, hashes, reports, CSV and visually inspected PNG/SVG:
  `experiments/finite_prior_residual_bank/confirmation_20261004/`.
- Separate frozen stress protocol: `docs/finite_prior_residual_stress_protocol.md`.

```powershell
python tools/study_finite_prior_residual_bank.py --stage train --out experiments/finite_prior_residual_bank/training_20261004
python tools/study_finite_prior_residual_bank.py --stage test --selection experiments/finite_prior_residual_bank/training_20261004/results.json --out experiments/finite_prior_residual_bank/confirmation_20261004
python tools/analyze_finite_prior_residual_bank.py experiments/finite_prior_residual_bank/confirmation_20261004 --selection experiments/finite_prior_residual_bank/training_20261004/results.json
python tools/study_finite_prior_residual_stress.py --selection experiments/finite_prior_residual_bank/training_20261004/results.json --out experiments/finite_prior_residual_bank/stress_20261004
python tools/build_finite_prior_residual_stress_report.py experiments/finite_prior_residual_bank/stress_20261004 --selection experiments/finite_prior_residual_bank/training_20261004/results.json
```

External inputs (hashed): `C:/mic_practice/artifacts/air56b2_fidelity_bundle.json`
and independent RK4 plant at `C:/mic_practice/research/mic_ai_theory/snh_pwm/source/models/induction_motor_current_flux_rk4.py`.
F2 sample 128 is a fitted motor prior, not hardware-identified AIR56 parameters.
Nameplate data alone cannot uniquely fix all equivalent-circuit parameters.

## Scientific boundary and related work

Bayesian likelihoods, multiple-model diagnosis and parameter estimation are
established tools, not a novelty claim. Primary related work includes
[multiple-model motor diagnosis](https://pmc.ncbi.nlm.nih.gov/articles/PMC9888723/)
(switched reluctance, not induction; search-index abstract accessible, full
page blocked in this audit), and
[Benninger, Wang and Inoue, ICEM 2026](https://www.merl.com/publications/TR2026-122),
which uses nameplate initialization and measurement-assisted refinement for
MWFT induction-motor fault models. That paper addresses a different modeling
task, but makes clear that nameplate-plus-data identification is not new.
No exhaustive novelty clearance has been established for our combination.

Current limits: synthetic anchor errors instead of errors from an actual EKF;
finite prior scales match confirmation generation; fixed DC voltage histories;
six exclusive causes rather than concurrent faults; linearized evidence against
a nonlinear but ideal constant-inductance plant. Rr/Lm bias is not a universal
unknown-cause class. No saturation, switching deadtime, calibration drift,
real-power tests or embedded execution deadline has been checked in this track.

No true angle or actual parameter/state deviation enters a classifier. Truth
is exclusive to the generator and scoring. A model-bias label must not directly
authorize control adaptation. Future closed-loop work must test a causal,
bounded update against frozen strong controllers on a new untouched cohort.

Focused regression: 87 tests across current-only estimation, observer timing,
residual sensitivity/evidence, finite-prior inference, benchmark completeness,
stress accounting and report provenance. This is not the full repository suite.
