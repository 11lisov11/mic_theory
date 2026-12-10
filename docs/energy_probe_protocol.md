# Frozen energy-based probe mechanism protocol

Phase: physical-model and single-window design validation, not closed-loop FOC.
No absolute mechanical angle is estimated. Targets: initial rotor-flux phase
(only when initial flux > 0) and initial mechanical speed, each relative to a
synthetic prior estimate. Proposed sequence uses only the prior estimate and
calibrated measurement covariance; true states/parameters are generator/scorer
inputs only. This does not yet use real causal EKF anchors.

Isolated convex magnetic energy: leakage-difference quadratic, common-flux
quadratic and nonnegative common-flux quartic. Saturation coefficient is an
explicit unvalidated research parameter, not taken from an AIR56 passport.
The extension preserves reciprocity, positive Hessian and power balance,
reduces exactly to the existing linear model at kappa=0, and has no dependence
on absolute mechanical angle. Local observability is not a global guarantee.

Candidate pool: 12 forward/reverse cyclic Gray-ring orders. Each uses all six
active vectors once, 50 us each, plus initial/final zero dwells 25 us each.
350 us total, 24 V DC simulation bus, exactly zero mean voltage, equal integral
of squared voltage and exactly eight leg transitions. These are legal ideal
inverter states, NOT a complete complementary-gate/deadtime implementation.
Equal voltage/transition budget does not imply equal actual torque or losses;
current RMS/peak, torque SD and copper energy are reported separately.

Analytic RK4 prediction/tangents; independent DOP853 time integrator for actual
currents, with four output points per dwell for cost metrics. Both share the
new magnetic constitutive law; this is integrator independence, not independently
validated physics. Predictor integration accuracy must be checked before runs.

Latent unit-normal prior coordinates: rotor-flux phase SD 0.1 rad, speed SD
2 rad/s, initial measured-current SD 0.01 A each, rotor-flux magnitude SD
0.02 Wb, load SD 0.005 Nm, Rs SD 1 ohm, Rr SD 2 ohm, kappa SD 0.1.
Initial stator flux is solved from initial current and rotor flux. Thus phase
perturbations do not leak information through a falsely known initial current.
Finite-prior linear Gaussian posterior is an approximation; positive generator
parameters/magnitude use locally equivalent log perturbations, not unbounded
Gaussian physical resistances. At kappa=0, true saturation stays zero.

36 cases: kappa 0/0.4; rotor flux 0/0.15/0.3 Wb; prior flux direction
0/pi4/pi2; isotropic/anisotropic cross-correlated IID measurement noise.
Each has nominal-scale and drift strata: drift doubles Rs/Rr/kappa perturbation
scale and additionally varies Lm by log-SD 0.1, preserving leakage. All start
from a synthetic zero-speed DC-equilibrium prior; actual speed/load differ.
Not a full speed/load range or a validated saturation family for multiple motors.

Selection criterion: minimize worst prior target covariance trace over assumed
noise rho=0/0.6, no target truth. Estimation uses nominal IID calibrated covariance.
Strong fixed reference: among the same 12 candidates choose minimum empirical
training normalized target error separately for each drift stratum. It stays
fixed across cases within that stratum. A passive all-zero sequence is a
zero-cost ablation, not the matched-cost primary baseline. No stress-specific
or per-case strongest-fixed superiority is asserted.

Training 88200--88219. Untouched confirmation 89200--89299. Freeze code, motor
bundle and selected fixed plans before confirmation. Common prior deviations
and noise arrays across methods/cases; compare at the same elapsed times.
At zero flux the phase is undefined: retain its prior, do not score a physical
phase error. Those cases are excluded from the primary endpoint and are reported
as zero-information checks. The primary normalized loss is the sum of squared
errors of energized rotor-flux phase/0.1 and speed/2 (local phase perturbations).

One primary contrast: adaptive vs training-selected fixed, energized cases,
both strata. 100 independent seed clusters, 10000 paired cluster bootstrap
resamples, seed 99314, CI95; upper endpoint below zero required for gain.
Per-case/stratum/target/cost results are descriptive secondary outputs. Failed
windows must not be excluded; any failure suppresses superiority claims.
Do not retune using confirmation. No novelty or drive-efficiency claim follows
from reduced single-window estimation loss.
