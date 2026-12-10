# Phase-balanced current innovations: conditional repair and training replay

## What Changed

The previous first-harmonic fit mistook nonuniform phase sampling of an
odd third harmonic for DC. This isolated variant integrates a cyclic
linear interpolant with uniform PHASE weights, and separately evaluates
48-node antipodal even/odd RMS. Original frozen sources unchanged.
Both diagnostics see identical measured currents and timestamp-prior
estimated flux phase on one unchanged fixed80 joint10 controller.
No true angle/speed/bias/distortion enters either diagnostic. No mode
switching is enabled; no drive tracking/efficiency improvement measured.

## Conditional Statement And Proof

For stationary periodic `f(phi)=b+g(phi)`, `g(phi+pi)=-g(phi)`, exact
uniform-phase and antipodal means recover `b` independently of sampling
density. This is NOT exact reconstruction of unresolved sampled harmonics.
Assume known `||f_second_derivative||<=H`, exact phase nodes, and cyclic
gaps `h_i`. On each interval linear interpolation error is bounded by
`H*(phi-left)*(right-phi)/2`. Integrating, summing and dividing by2pi gives
`mean_error <= H*sum(h_i^3)/(24*pi) <= H*h_max^2/12`.
Bounded node contamination `eta` adds at most `eta` because trapezoidal
weights are positive and sum to1. Phase error `epsilon` adds at most
`K*epsilon` for a known Lipschitz constant K. Time dependence requires
another explicit bound. Motor current-noise R does NOT identify these
constants and does not imply calibrated confidence or physical bias.

## Deterministic Counterexample Repair

False DC error: 0.299999994 -> 0.003421129,
reduction **98.8596%**. Conditional error bound=0.005739387.
This is a noise-free synthetic analytic comparison, NOT a stochastic
motor improvement, scientific novelty proof or hardware validation.

All32 registered synthetic cases (no subset selected):

| Odd harmonic | Density strength | Physical toy DC | Old vector error | New vector error | Conditional bound | Pass |
|---:|---:|---|---:|---:|---:|---|
| 1 | 0.0 | [0.0, 0.0] | 6.70325e-15 | 1.58436e-14 | 0.0361899 | True |
| 1 | 0.0 | [0.2, -0.1] | 3.97205e-15 | 3.97205e-15 | 0.0361899 | True |
| 1 | 0.3 | [0.0, 0.0] | 2.05462e-14 | 0.012395 | 0.0416867 | True |
| 1 | 0.3 | [0.2, -0.1] | 1.08052e-14 | 0.012395 | 0.0416867 | True |
| 1 | 0.6 | [0.0, 0.0] | 4.36709e-15 | 0.0419777 | 0.0706227 | True |
| 1 | 0.6 | [0.2, -0.1] | 3.27544e-14 | 0.0419777 | 0.0706227 | True |
| 1 | 0.85 | [0.0, 0.0] | 4.05962e-14 | 0.203371 | 0.242331 | True |
| 1 | 0.85 | [0.2, -0.1] | 3.91202e-14 | 0.203371 | 0.242331 | True |
| 3 | 0.0 | [0.0, 0.0] | 8.28628e-15 | 9.61338e-16 | 0.325709 | True |
| 3 | 0.0 | [0.2, -0.1] | 5.0243e-15 | 3.55271e-15 | 0.325709 | True |
| 3 | 0.3 | [0.0, 0.0] | 16.3586 | 0.111258 | 0.374992 | True |
| 3 | 0.3 | [0.2, -0.1] | 16.3586 | 0.111258 | 0.374992 | True |
| 3 | 0.6 | [0.0, 0.0] | 32.7171 | 0.373098 | 0.631356 | True |
| 3 | 0.6 | [0.2, -0.1] | 32.7171 | 0.373098 | 0.631356 | True |
| 3 | 0.85 | [0.0, 0.0] | 46.3495 | 1.55133 | 1.90536 | True |
| 3 | 0.85 | [0.2, -0.1] | 46.3495 | 1.55133 | 1.90536 | True |
| 5 | 0.0 | [0.0, 0.0] | 1.14572e-14 | 1.04356e-14 | 0.904747 | True |
| 5 | 0.0 | [0.2, -0.1] | 1.28095e-14 | 3.55271e-15 | 0.904747 | True |
| 5 | 0.3 | [0.0, 0.0] | 16.3586 | 0.307417 | 1.04061 | True |
| 5 | 0.3 | [0.2, -0.1] | 16.3586 | 0.307417 | 1.04061 | True |
| 5 | 0.6 | [0.0, 0.0] | 32.7208 | 1.0178 | 1.73556 | True |
| 5 | 0.6 | [0.2, -0.1] | 32.7208 | 1.0178 | 1.73556 | True |
| 5 | 0.85 | [0.0, 0.0] | 46.5922 | 4.18655 | 5.1005 | True |
| 5 | 0.85 | [0.2, -0.1] | 46.5922 | 4.18655 | 5.1005 | True |
| 9 | 0.0 | [0.0, 0.0] | 3.78993e-14 | 1.18875e-14 | 2.93138 | True |
| 9 | 0.0 | [0.2, -0.1] | 4.23727e-14 | 1.58882e-14 | 2.93138 | True |
| 9 | 0.3 | [0.0, 0.0] | 16.3586 | 0.977968 | 3.36013 | True |
| 9 | 0.3 | [0.2, -0.1] | 16.3586 | 0.977968 | 3.36013 | True |
| 9 | 0.6 | [0.0, 0.0] | 32.7171 | 3.04903 | 5.40119 | True |
| 9 | 0.6 | [0.2, -0.1] | 32.7171 | 3.04903 | 5.40119 | True |
| 9 | 0.85 | [0.0, 0.0] | 46.3507 | 8.3143 | 11.4325 | True |
| 9 | 0.85 | [0.2, -0.1] | 46.3507 | 8.3143 | 11.4325 | True |

Harmonic1 lies exactly in the old least-squares basis, so the old
estimator can be more accurate there. The new estimator is not universally
better on this grid; the benefit is reduction of a particular density alias.

## Important Counterexamples Still Present

Odd13 sampled on13equal phases repeated8times gives score=1
despite true phaseDC0; gap gate accepts it. Known curvature bound=3.28987.
Finite phase coverage without bandwidth/smoothness cannot guarantee
separation: these samples are indistinguishable from a constant signal.
The conditional bound is correctly too large to certify this artifact.
More samples repeating the same aliased phases do not add information.
- 4percent_amplitude_ramp: nonzero apparentDC=0.003489552; augmented known bound=0.045739387; pass=True.
- estimated_phase_warp_0.05rad: nonzero apparentDC=0.077565847; augmented known bound=0.154441957; pass=True.

Toy temporal/phase-error constants are known by construction; the
controller cannot obtain them from truth. Do not transfer them to motors.

## All Training Replays

72 consumed training runs,6seed clusters x4cases x3distortions. Same
original2.5s noise/quantization/dropout/delay/startup/load/drift. All
eight historical control metrics and every old diagnostic window/score
must match before a new score is considered eligible. Physical failures
and unavailable phase scores remain recorded, not survivor-filtered.

| Case | Distortion | Old eligible / 6 | New eligible / 6 | Old score per seed | New score per seed |
|---|---|---:|---:|---|---|
| nominal | none | 6 | 6 | 0.087673, 0.134836, 0.166009, 0.129059, 0.136721, 0.114917 | 0.0816284, 0.18308, 0.160525, 0.139239, 0.14891, 0.131384 |
| nominal | constant | 5 | 5 | NA, 1.3347, 4.49806, 1.98513, 3.63251, 1.93238 | NA, 1.31099, 4.46616, 1.96177, 3.61886, 1.94831 |
| nominal | current_sign | 6 | 6 | 0.100113, 0.15371, 0.168051, 0.131486, 0.141188, 0.13017 | 0.0931447, 0.138776, 0.17454, 0.140332, 0.128903, 0.132159 |
| parameter_drift | none | 6 | 6 | 0.090563, 0.149674, 0.167862, 0.125665, 0.132364, 0.112793 | 0.0990514, 0.128344, 0.185101, 0.136447, 0.138929, 0.134152 |
| parameter_drift | constant | 5 | 5 | NA, 1.23539, 3.95099, 1.75787, 3.10047, 1.58985 | NA, 1.21849, 3.96563, 1.77416, 3.15803, 1.55662 |
| parameter_drift | current_sign | 6 | 6 | 0.140284, 0.154083, 0.168493, 0.125762, 0.150933, 0.1371 | 0.166127, 0.173158, 0.175484, 0.147123, 0.17269, 0.129834 |
| composite | none | 6 | 6 | 0.105222, 0.160754, 0.201622, 0.14025, 0.142148, 0.135503 | 0.117691, 0.163418, 0.209958, 0.141732, 0.132193, 0.144968 |
| composite | constant | 6 | 6 | 8.1979, 1.19909, 3.98468, 1.72482, 3.02501, 1.6109 | 8.37282, 1.20484, 3.95649, 1.73177, 3.04436, 1.60232 |
| composite | current_sign | 6 | 6 | 0.148713, 0.186392, 0.197414, 0.139224, 0.134306, 0.127545 | 0.110254, 0.167314, 0.181477, 0.143689, 0.15391, 0.140057 |
| slow_composite | none | 2 | 0 | 0.0914539, NA, NA, NA, 0.151779, NA | NA, NA, NA, NA, NA, NA |
| slow_composite | constant | 1 | 0 | NA, NA, 3.01426, NA, NA, NA | NA, NA, NA, NA, NA, NA |
| slow_composite | current_sign | 3 | 0 | 0.143174, NA, 0.182305, NA, 0.208883, NA | NA, NA, NA, NA, NA, NA |

Rejected-window reasons (whole trajectories): {'insufficient_phase_coverage': 679}.
Ineligible run scores old/new=14/20 out of72.
NA means abstention, NEVER0 or no disturbance. New gate requires >=60
samples and maximum phasegap30degrees; primary median of17 windows
over[.8,2.5)s requires all windows represented and >=80% accepted.
Strictly uniform-phase weighting need not improve coverage/noise.

## Prespecified Exploratory Gate

Gates: `{'all_identity_matched': True, 'all_complete': True, 'all_coverage_eligible': False, 'primary_exploratory_separation': False, 'all_case_auc': False}`.
Gate passed: **False**.

| Case | Eligible | AUROC constant vs none | AUROC constant vs current-sign |
|---|---|---:|---:|
| nominal | False | None | None |
| parameter_drift | False | None | None |
| composite | True | 1.0 | 1.0 |
| slow_composite | False | None | None |

parameter_drift: differences=None;
test=None; Holm p=None.

composite: differences=[-8.255134280352445, -1.03752897565404, -3.7465330656247846, -1.5880857428153874, -2.8904455186972204, -1.4573500701888038];
test={'wins': 6, 'losses': 0, 'ties': 0, 'nontied_seeds': 6, 'p_one_sided': 0.015625}; Holm p=None.

Six SEEDS, not correlated windows, are the units. Two primary tests
jointly require constant score higher than BOTH alternatives for the same
seed. P-values on reused training seeds are exploratory only. Missing
score blocks that case; no Holm family claim from an eligible subset.
AUROC is descriptive, not a tuned threshold or validation accuracy.

## Limits And Next

Phase balancing fixes one mechanism of density bias; it cannot invent
phase excitation in100ms or calibrate an unreliable flux estimate.
Next study can investigate causal adaptive windows using complete phase
cycles, with explicit staleness/temporal error and abstention. Freeze
that new rule BEFORE its outcomes, do not extend these windows posthoc.
Actual mode-switching controllers still require shared-command parallel
observers and bumplessPI against strong fixed joint10/joint12 and an
appropriate disturbance observer. No such new controller tested here.
Final110200--110219 and older99200--99219 remain LOCKED UNOPENED.
Model is averaged-voltage isotropic induction dynamics with fitted F2
prior, not unique parameters derived from passport.80Hz is flux-reference
modulation, not PWMcarrier. No physical switching/transient validation.
No novelty, mechanical-angle, efficiency, deployment or safety claim.

## Reproduce

`python -m tools.study_phase_balanced_innovation --out <FRESH_DIRECTORY> --jobs 8`
`python -m tools.report_phase_balanced_innovation <DIRECTORY>`

Raw SHA256 `738376512043ddeb80fe64bccee4d418eaf3007bedc731bd15337d0082be4816`. 66 sources verified.
Prerequisite SHA256 `f9c72c807b5b9157776181cc6bb3c2f84c2882e604ac58f160400f15eb438523`. Runtime177.90s HOST only.
