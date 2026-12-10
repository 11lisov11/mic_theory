# Frozen residual-cause evidence protocol

## Hypothesis and scope

Conditional physical residual directions, after removing five initial-state
nuisance directions, may distinguish load torque, Rs and one sensor impulse.
An AR(1) whitening model may improve decisions on correlated noise, but may
regress when the assumed correlation or motor model is wrong. No angle or
speed truth is supplied to the classifier. This is a causal diagnostic window,
not a new closed-loop controller or a novelty certificate.

Pilot seeds 79200--79201 check code. Confirmation reserves 81200--81299.
No fitting/hyperparameter selection is performed on confirmation seeds.
Two estimated anchor speeds (3/150 rad/s), two horizons (16/128 at 100 us),
two true noise correlations (0/0.6), two motor regimes and five equally frequent
causes give 8000 windows and 48000 method decisions. Independent sample size
is 100 seed clusters. Common disturbances/perturbations are shared by all methods.

## Fixed methods and physical generation

- Independent-sample Bayesian evidence.
- AR(1)=0.6 Bayesian evidence (fixed even if actual correlation is zero).
- AR(1)=0.6 BIC-penalized GLRT, including a scan penalty for impulse position.
- The same AR(1) Bayesian method, rejecting physical causes if weakest scaled
  conditional sensitivity is below one.
- Always reject and always nominal fixed action references.

Known stationary current covariance is the existing correlated anisotropic
prior. Nominal/load/Rs/joint/impulse hypotheses have equal priors. Load amplitude
prior SD is 0.05 Nm; Rs prior SD 1 ohm; one impulse has independent 0.5 A SD
axis amplitudes and uniformly unknown sample position. Reject cost is 0.4;
correct decision costs zero and wrong non-rejected decision costs one. Always
reject therefore achieves risk 0.4. This cost is diagnostic, not physical damage.
BIC softmax outputs are heuristic scores, not calibrated Bayesian probabilities.

Plant generation uses the independent nonlinear RK4 implementation. The
anchor initial estimate is synthetic, not copied from plant truth. Unknown
initial current/flux/speed perturbations are shared across methods. Motor mismatch
adds Rr +8%, Lm -5%, preserving each leakage inductance. Nominal window
predictions do not receive these actual values. Window load/Rs changes are
constant from its start; one impulse is added after noise. The command is
constant [30,10] V, not a claimed torque-equivalent probing sequence. No
calibration data, real motor identification or hardware operations are included.

## Frozen primary checks

1. AR(1) Bayes vs AR(1) BIC GLRT, correlated noise and matched motor, long
   (128-sample) windows, equally weighting two anchor speeds and all five causes.
2. Information-guarded Bayes vs unguarded AR(1) Bayes on the full scenario grid.

Report paired cluster-bootstrap mean-risk differences, 10000 resamples with
analysis seed 97312. Two-sided 97.5% percentile intervals are a conservative
two-comparison screen, not guaranteed finite-sample coverage. Improvement
requires the upper difference bound below zero. Show comparisons to always
reject, accepted coverage, conditional error, calibration of Bayesian outputs,
and every scenario/cause, including mismatch regressions. Other intervals are
exploratory. Do not remove failed windows; suppress superiority if any fail.

Accepted coverage and error must be reported together; an always-reject
classifier is not accurate classification. Window durations are 1.6 and
12.8 ms of historical data; runtime is host Python and cannot certify a
microcontroller deadline. No control or efficiency gains can be inferred.

```powershell
python tools/study_current_residual_evidence.py --seeds 2 --seed-offset 79200 --out experiments/current_residual_evidence/pilot_20261004
python tools/study_current_residual_evidence.py --seeds 100 --seed-offset 81200 --out experiments/current_residual_evidence/confirmation_20261004
```
