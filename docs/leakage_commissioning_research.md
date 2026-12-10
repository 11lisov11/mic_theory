# Brief commissioning, Rs-density fairness and parameter-band inclusion

2026-10-06. This continues `control_relevant_probe_research.md`; earlier evidence
is unchanged.112NEW full2.5s trajectories/2,800,000live100us plant steps. No
numerical failures,2.8A breaches or voltage clipping in these two pilots.
Expanded focused regression217passed in13.80s; JUnit in the density pilot.
No hardware/firmware/git/automation mutations. Unrelated dirty files preserved.

## 1. Finite100ms commissioning instead of continuous excitation

Frozen protocol `leakage_commissioning_protocol.md`; controller
`control/leakage_commissioning_burst.py` and runner
`tools/study_leakage_commissioning.py`. Direct joint10 EKF/FOC is unchanged.
The controller schedules exactly250zero-sum four-chip4V words, then returns to
ordinary FOC. No parameter mean/covariance/Q/gain is frozen. Preflux probes do
NOT move the torque-enable time from250ms. Posterior timing is explicitly a
heuristic, not calibrated data-only observability.

48trajectories/6profiles/4cases/2fresh seeds102200--102201;77.94s/12hostworkers.
Evidence `experiments/leakage_commissioning/pilot_20261006/`;
rawSHA3a826a6c5054dca143cb37736a52383d45c10c63d92e63ce0f290f4c84cd7fbe.
Every finite profile realized1.6V2s versus36V2s continuous:95.56% lower INPUT
NORM BUDGET, not95.56% lower electrical energyJ or drive loss. No clipping/admission
loss was hidden. All profiles, failed screens and censoring remain in JSON/CSV.

| Case | Profile | Final leakage error | Unprobed error | Late sampled speed MAE change vs unprobed |
|---|---|---:|---:|---:|
| Nominal | Ramp100ms | 1.121% | 14.661% | -1.97% |
| Drift | Preflux100ms | .617% | 13.337% | +21.28% |
| Drift | Ramp100ms | 1.271% | 13.337% | +25.63% |
| Composite | Ramp100ms | .972% | 14.015% | -8.49% |
| Composite | Preflux100ms | 6.937% | 14.015% | -.30% |
| Slow3rad/s | Late100ms | .690% | 6.361% | +1.60% |

These are TWO-SEED DESCRIPTIVE MEANS. In the composite case ramp100ms passes
the local identification/cost screen, but no single profile passes BOTH drift
and composite. Accurate leakage does not guarantee improved speed control.
The short-burst benefit is regime dependent, not a confirmed new scheduling law.
The posterior profile started at60ms in every case/seed, not at a learned
regime-specific optimum; it fails the global screen too. All slow speed recoveries
are censored. Identification-time scoring requires a full100ms sustained band
(21five-ms samples, not20samples spanning95ms); early success can be lost later.
Late speed MAE is from five-ms samples; dense original MAE is kept separately.

## 2. Equal Rs-density grid for strong references

Hypothesis registered AFTER the previous pilot, in
`commissioning_rs_density_protocol.md`. Four logRs variance rates1e-5,1e-3,1e-2,
1e-1 are applied to BOTH unprobed and100ms ramp-burst observers. All other process
densities/priors and physical inputs stay fixed. Neither actual thermal drift
nor true speed/parameters enters the policy. Calibration alone is NOT novelty.

64trajectories/8cells/4cases/2fresh seeds103200--103201;113.81s/12workers.
Evidence `experiments/commissioning_rs_density/pilot_20261006/`;
rawSHA63ba708674b4dd80400045574d06782e1422b2341a11b19b5a4ed03b5544cb56.
Per-case best no-probe AND burst choices have equal tuning-grid access and are
selected subject to the registered peak/completion/current criteria. This is
retrospective TRAINING selection, not scenario knowledge in the operating policy.

| Case | Best eligible no-probe density | Best burst vs that strong no-probe: dense speed MAE change | Late sampled MAE change |
|---|---:|---:|---:|
| Nominal | 1e-5 | +.33% | +.17% |
| Drift | 1e-1 | +3.28% | +6.87% |
| Composite | 1e-5 | +9.19% | +19.74% |
| Slow3rad/s | 1e-5 | -.04% | -2.12% |

The speed-optimal RsQ is not the parameter-fit-optimal RsQ. In the drift case,
unprobed1e-3 reduces final Rs relative error20.97%->1.34%, yet worsens dense speed
MAE1.5881->2.3632rad/s. At1e-1, speed MAE1.2635is better but Rs error5.58%is
larger. Low-speed unprobed MAE rises1.7578->5.6171as density rises1e-5->1e-1.
One attractive parameter-fit cell therefore cannot be promoted as a universal
control improvement. Strong calibration references eliminate a weak-baseline win;
no independent confirmation set was opened and no useful new input law passed.

## 3. A necessary uncertainty diagnostic

`tools/audit_commissioning_parameter_coverage.py` reads actual parameter targets
ONLY in offline evaluation. It checks inclusion in nominal untruncated marginal
Gaussian mean+/-1.96SD bands, per parameter/window/SEED. Correlated time samples
are NOT hundreds of independent trials, and these two-seed inclusion fractions
are not statistically established coverage probabilities.

Late common-leakage-band inclusion under composite conditions:unprobed0%,
preflux100ms4.38%,posterior100ms50%,ramp100ms100%. The posterior-timed profile's
two paths have inclusion0%and100%. Thus an apparently small EKF variance is
not reliable evidence of a correctly identified parameter in every trajectory.
The results do not prove95%calibration for the successful cases either.
Detailed four-parameter/per-window/per-seed audit is next to the commissioning
evidence as `parameter_coverage_audit.json/.csv/.md`.

## Verdict and next hypothesis

MIXED / NO GLOBAL IDENTIFICATION-COST PASS. Short bursts can buy substantial
leakage identification with much less persistent excitation in selected model
regimes, but the effect is not universally useful for speed, and no statistical
or novelty claim is supported by these pilots. Strong-reference results and
uncertainty diagnostics are retained rather than picking only winning cells.

Next isolated hypothesis: two-timescale excitation, not more high-frequency
leakage probing alone. Keep the bounded short fast burst, and test a small slow
flux-reference variation against strong fixed modulation/no-modulation baselines
on equal declared flux/current/loss budgets. Rotor-flux dynamics in the existing
model depend on Rr/Lr and Lm; a short leakage-dominated voltage word need not
separate those slow directions from speed/load. That statement motivates an
experiment, not a claim that modulation solves low-speed observability.
First compare local four-parameter/nuisance rank and ACTUAL closed-loop effects;
then train/freeze/confirm if useful. Account for modulation-induced ripple and
do not choose an oracle angle, true speed or unrealizable future measurement.

This next algorithm is NOT implemented. Reserve a new protocol/seeds before
running it.102202--102209/103202--103209 remain unused;110200--110219 confirmation
is untouched/locked. The older100202/101202 training ranges remain unused too.
No confirmation should be burned merely to rescue these failed global screens.

## Reproduction and limits

`python -m tools.study_leakage_commissioning --out <new-directory> --jobs 12`
plus `python -m tools.analyze_leakage_commissioning <directory>` reproduces the
explicitly consumed timing pilot, not a fresh confirmation.
`python -m tools.study_commissioning_rs_density --out <new-directory> --jobs 12`
plus `python -m tools.analyze_commissioning_rs_density <directory>` reproduces
the explicitly consumed common-density factorial.
`python -m tools.audit_commissioning_parameter_coverage <commissioning-directory>`
reproduces the separate descriptive band audit. Do not overwrite raw evidence.
Source/input hashes match. Density analysis records analysis-helper hashes too.
Both black/gray Times New Roman PNG/SVG figures were opened and visually checked;
axes, legends and text do not overlap. All actual traces and parameter variances
are retained. The registered scheduling times assume100us host sampling; other
rates/hardware export are NOT validated by the profile labels.

Linear averaged-voltage F2 sample128/common-leakage family only. Accelerated Rs
change is a stress input, not a validated motor thermal model. No nonlinear
saturation/separate leakage-ratio/multimotor/absolute shaft-angle/gate-level
switching/ADC/dead-time/MCU deadline or hardware readiness claim.
