# Current-innovation symmetry: training-only prerequisite

## Scope

72 unchanged fixed80 joint10 loops on six ALREADY CONSUMED training seeds.
This diagnoses a possible mode-selection signal; it does not test a new
controller. No new seeds, final holdout, true-angle input or hardware.
Both historical fixed80 joint10 and joint12 remain strong controller
references for a future control comparison; only joint10 is instrumented
here. Their trajectories cannot be mixed into a common-input likelihood.

## Algebra Versus Physical Identification

`z(phi)=a0+ac*cos(phi)+as*sin(phi)` implies antipodal sum `2*a0`.
Least squares extracts its constant component using fixed sensor-R
whitening and timestamp-prior ESTIMATED rotor-flux phase. Sensor-R units
are dimensionless current-noise units, NOT volts, calibrated posterior
probability, independent white samples or a mechanical shaft angle.
Adaptive observers may suppress stationary innovations. DC content can
also arise from transient/mismatched dynamics; the algebra alone does
not establish that its magnitude identifies stationary voltage bias.

## Every Case And Coverage

| Case | Extra voltage | Eligible seeds / 6 | Accepted windows per seed / 17 | Score per seed |
|---|---|---:|---|---|
| nominal | none | 6 | [17, 17, 17, 17, 17, 17] | 0.087673, 0.134836, 0.166009, 0.129059, 0.136721, 0.114917 |
| nominal | constant | 5 | [10, 17, 17, 17, 17, 17] | NA, 1.3347, 4.49806, 1.98513, 3.63251, 1.93238 |
| nominal | current_sign | 6 | [17, 17, 17, 17, 17, 17] | 0.100113, 0.15371, 0.168051, 0.131486, 0.141188, 0.13017 |
| parameter_drift | none | 6 | [17, 17, 17, 17, 17, 17] | 0.090563, 0.149674, 0.167862, 0.125665, 0.132364, 0.112793 |
| parameter_drift | constant | 5 | [6, 17, 17, 17, 17, 17] | NA, 1.23539, 3.95099, 1.75787, 3.10047, 1.58985 |
| parameter_drift | current_sign | 6 | [17, 17, 17, 17, 17, 17] | 0.140284, 0.154083, 0.168493, 0.125762, 0.150933, 0.1371 |
| composite | none | 6 | [17, 17, 17, 17, 17, 17] | 0.105222, 0.160754, 0.201622, 0.14025, 0.142148, 0.135503 |
| composite | constant | 6 | [17, 17, 17, 17, 17, 17] | 8.1979, 1.19909, 3.98468, 1.72482, 3.02501, 1.6109 |
| composite | current_sign | 6 | [17, 17, 17, 17, 17, 17] | 0.148713, 0.186392, 0.197414, 0.139224, 0.134306, 0.127545 |
| slow_composite | none | 2 | [14, 8, 12, 12, 14, 0] | 0.0914539, NA, NA, NA, 0.151779, NA |
| slow_composite | constant | 1 | [0, 11, 15, 11, 12, 8] | NA, NA, 3.01426, NA, NA, NA |
| slow_composite | current_sign | 3 | [14, 13, 15, 13, 14, 11] | 0.143174, NA, 0.182305, NA, 0.208883, NA |

NA means abstention/incomplete evidence, NOT zero error. Seed order
108204 through108209. Primary fixed score is the median even norm over
accepted100ms windows in[.8,2.5)s; >=80% coverage of all17 windows.
No substitution of a favorable secondary score after viewing outcomes.

## Exploratory Separation

| Case | All comparisons eligible | AUROC constant vs none | AUROC constant vs current-sign |
|---|---|---:|---:|
| nominal | False | None | None |
| parameter_drift | False | None | None |
| composite | True | 1.0 | 1.0 |
| slow_composite | False | None | None |

parameter_drift: joint paired differences=None;
sign test=None; Holm adjusted p=None.

composite: joint paired differences=[-8.049184277707358, -1.0127012678492553, -3.783059601587974, -1.5845734132786904, -2.8828607347905217, -1.4753944066783853];
sign test={'wins': 6, 'losses': 0, 'ties': 0, 'nontied_seeds': 6, 'p_one_sided': 0.015625}; Holm adjusted p=None.

Differences = max(none,current-sign)-constant for the SAME seed.
Negative means constant is higher than BOTH alternatives. Six seeds
are units, NOT1700windows/time samples. Holm family includes TWO
prespecified degraded cases. These seeds are reused training data;
even small p-values here are not fresh independent confirmation.
AUROC is descriptive and no threshold classifier has been validated.

## Registered Gate

Gates: `{'all_identity_matched': True, 'all_complete': True, 'all_coverage_eligible': False, 'primary_exploratory_separation': False, 'all_case_auc': False}`.
Diagnostic gate passed: **False**.

Ineligible diagnostic runs: 14/72.
All72 physical loops complete and all historical metric identities match.
Abstention means missing reliable phase coverage, not simulation failure.
Do not calculate AUROC/sign tests after removing these runs.

Controller identity must match all historical metric rows at
rtol1e-9/atol1e-10. Both original successes and failures remain.
The diagnostic is not automatically allowed to control mode switches.
Even a diagnostic pass would need causal closed-loop comparison against
fixed joint10/joint12 and a disturbance observer, common voltage histories
for parallel observers, bumpless PI state, and fresh frozen validation.

## Analytic Counterexample To Unqualified Symmetry Interpretation

Let `z(phi)=[cos(3*phi),0]` and phase sampling density be
`w(phi)=(1+0.6*cos(3*phi))/(2*pi)`. This residual is strictly
antipodal-ODD: `z(phi)+z(phi+pi)=0`, and its uniform-phase DC is zero.
Nevertheless `E_w[z]=[0.3,0]`, while cos/sin first harmonics are
orthogonal to this DC under this density. The sampled first-harmonic
regression therefore recovers a nonzero intercept. This is an exact
conditional analytic counterexample, not a stochastic motor result.
100 deterministic samples: fitted intercept norm=0.299999906;
even fraction=0.999999999998;
antipodal defect=2.22e-15;
phase bins=12, condition=1.41421.
The existing coverage gate accepts this window. Accordingly the
variable named even_norm is a fitted-intercept proxy, not a guaranteed
physical even component for general harmonic signals. Preserve frozen
evidence; do not patch the old algorithm or redefine its primary score.
Next isolated variant should explicitly equalize phase-sector weights
and/or compare opposite-phase bins; stress higher odd harmonics and
partial coverage, timestamps and flux-phase errors before motor use.
Any new variant must retain abstention and current-only inputs. No
threshold/classifier retuning on a final holdout.

## Reproduce And Limits

`python -m tools.study_current_innovation_symmetry --out <FRESH_DIRECTORY> --jobs 8`
`python -m tools.report_current_innovation_symmetry <DIRECTORY>`

Raw SHA256 `69f2789718b7fbf5a1c5081f066904affb66bbcfd0a86f5a0e64e1d89435da7e`; 62 frozen sources verified.
Host runtime189.25s, NOT MCU timing.
Model: linear averaged-voltage isotropic motor, fitted AIR56B2 F2 prior.
80Hz is flux-reference modulation, NOT actual PWM carrier; no switching
deadtime/gate-timing/saturation/core-loss/bearing-current validation.
No total-efficiency, novelty, absolute-angle, hardware approval claim.
Final110200--110219 and older99200--99219 remain unopened.
