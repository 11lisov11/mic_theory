# No-extra-switching current sampling and joint uncertainty hypotheses

2026-10-06. Follow-up to the energy-based probe program. User asked for unusual
combinations with measurable benefit, not simply adding AI to FOC. This report
distinguishes tested effects from prospective ideas and novelty claims.

## Physical idea

The voltage waveform is not modified. Use ordinary holding SVM as the source
of current evolution, and optimize when its current is measured. Samples have
finite acquisition windows and may be contaminated by correlated noise,
settling transients and timestamp error. Initial state and resistance/saturation
uncertainty are nuisance variables, not hidden true-state inputs.

Core `control/svm_sample_timing.py` predicts current averages using two-point
Gauss quadrature over a 2 us aperture. It includes exact averaged exponential
noise covariance, additional white ADC noise, bounded-jitter covariance and
two unknown settling-amplitude directions. The 5 us candidate grid excludes
an 8 us switching guard plus aperture/jitter margins and imposes 4 us separation.
All timings have the same end-of-window deadline and sample count.

Budget clarification: raw field `adc_conversions` counts seven TWO-AXIS sample
events, one initial and six later pairs, i.e. fourteen scalar current values.
It is not seven scalar converter transactions. Simultaneous channels are an
assumption; hardware scheduling/ADC bandwidth was not verified. The frozen
protocol's conversion wording must be interpreted with this unit clarification.

## Inference and two design objectives

For selected timestamps, let S be scaled estimated-state/parameter/sensor
sensitivity and R the full sample covariance. Unit-normal finite priors give

    P = (I + S^T R^-1 S)^-1
    z_hat = P S^T R^-1 (measured_current - predicted_current).

State-only greedy minimizes worst trace(P_target) over assumed noise correlation
times 6/24 us. The hybrid adds 0.15 times mean posterior variance of normalized
Rs/Rr/kappa and two sensor-settling amplitudes. That explicitly trades immediate
state sensing against physical/sensor calibration, at the same acquisition cost.
The coefficient is frozen, not tuned on test seeds.

Finite nuisance priors can supply apparent information missing from data-only
nuisance projection; neither objective establishes global observability or
absolute mechanical shaft angle. The initial-current coordinate change avoids
leaking flux phase through falsely known initial stator current.

## Frozen first experiment

Protocol `docs/svm_sample_timing_protocol.md` was frozen before train
92200--92219 and untouched confirmation 93200--93299. Eight fixed timing rules
include uniform offsets, spread, late and early/late bracket. The strongest
compensated reference selected on training was `spread` in both generator strata.
All methods share the exact same voltage/current trajectory and full continuous
sensor-noise path, then observe only their selected samples. No unacquired
samples can affect the estimator (unit tested).

Confirmation: 7200 paired scenarios, 28800 decisions, 100 independent seed
clusters, no failures. Two prespecified paired CI97.5 screens use 10000 seed
bootstrap resamples, analysis seed100314. Physical current/torque/copper/event
ledgers are checked for bit-identical equality between methods in each trial.

| Method | Energized normalized loss | Flux-phase RMSE rad | Speed RMSE rad/s | Phase coverage95 |
|---|---:|---:|---:|---:|
| Strong compensated fixed | 1.0605194 | 0.0483838 | 1.8067269 | 94.042% |
| State-only timing | 1.0494952 | 0.0471220 | 1.8074850 | 93.542% |
| State + calibration timing | 1.0500099 | 0.0474655 | 1.8054667 | 93.583% |
| Fixed naive ablation | 1.0603118 | 0.0484039 | 1.8064307 | 94.167% |

State-only primary gain 1.0395%, difference CI97.5
[-0.0214459,-0.0006321]. Hybrid primary observed gain 0.9910%, but CI97.5
[-0.0214915,+0.0004405] includes zero: NOT confirmed. Hybrid-vs-state secondary
difference +0.0005147, CI95 [-0.0018159,+0.0027925]; adding a calibration weight
did not establish extra benefit. Do not advertise this as a successful novel
combination merely because a neighboring arm is significant.

Observed state-only flux-phase RMSE reduction is about 2.61%, but speed is
slightly worse. No separate inferential phase/speed superiority was prespecified.
Under drift, empirical coverage is only 92.25% for state-only vs 92.92% fixed;
nominal 95% intervals are overconfident. This matters more than the small
mean gain when considering a future safe controller.

No additional physical excitation, current, torque or copper cost is incurred
for this one fixed waveform. This equality is NOT a full-drive-efficiency or
closed-loop-cost claim; different future control commands can change costs.

## More unusual follow-up: mixture calibration and timing

The next implemented combination is in `control/svm_mixture_timing.py`:
uncertainty-aware acquisition plus multiple motor-degradation/sensor-decay/noise
hypotheses plus normalized joint likelihood inference. Eight hypotheses combine
nominal/broad motor priors, sensor decay 2/4 us and noise correlation12/24 us.
Broad motor prior adds Lm10% uncertainty at fixed leakage and doubles Rs/Rr/kappa
scales. Lm response is nominal finite-difference sensitivity with initial current
held consistent, never a true parameter supplied by the generator.

For component c, V_c = R_c + S_c S_c^T. Retain log(det V_c), the full quadratic
residual and normalization constants before posterior weighting. Target means
and covariance are marginalized jointly; do not just average component
posteriors. Credible endpoints use exact one-dimensional Gaussian-mixture
quantiles, rather than mean +/-1.96 standard deviations of a non-Gaussian mixture.

Separate frozen protocol `docs/svm_mixture_timing_protocol.md`; fresh training
94200--94219 and confirmation95200--95299. Its primary reference uses the SAME
mixture estimator and its strongest newly trained fixed rule, so the proposed
timing is not compared only to a weaker fixed single-model observer.
Results of this follow-up are recorded separately; never retune after seeing
confirmation or replace the first experiment's outcome.

## Prospective combinations

`docs/measurement_co_design_hypotheses.md` records nuisance-null temporal
contrasts, coded ADC aperture with fixed occupancy and balanced timing codes
against PWM-synchronous bias. These are hypotheses, not completed results.
The ledger also rejects an attractive but invalid shortcut: exact rotational
symmetry copies cannot independently diagnose a shared scalar-parameter error.

## Reproduction

```powershell
python tools/study_svm_sample_timing.py --stage train --out experiments/svm_sample_timing/training_20261006
python tools/study_svm_sample_timing.py --stage test --selection experiments/svm_sample_timing/training_20261006/results.json --out experiments/svm_sample_timing/confirmation_20261006
python tools/analyze_svm_sample_timing.py experiments/svm_sample_timing/confirmation_20261006 --selection experiments/svm_sample_timing/training_20261006/results.json
python tools/study_svm_mixture_timing.py --stage train --out experiments/svm_mixture_timing/training_20261006
python tools/study_svm_mixture_timing.py --stage test --selection experiments/svm_mixture_timing/training_20261006/results.json --out experiments/svm_mixture_timing/confirmation_20261006
python tools/analyze_svm_mixture_timing.py experiments/svm_mixture_timing/confirmation_20261006 --selection experiments/svm_mixture_timing/training_20261006/results.json
```

## Limits and related work

Synthetic equilibrium priors, one 350 us window, ideal SVM switching, one fitted
AIR56 prior and a phenomenological saturation family remain. Actual trajectories
use DOP853 rather than predictor RK4 but share the constitutive model. Sensor
transfer/noise settings are engineering assumptions, not measured IPM/ADC
calibration. No ADC quantization, real gate deadtime, causal EKF anchors,
closed-loop FOC, hardware or MCU deadline validation is performed here.
Design is calculated offline and cached per case; deployment timing is open.

Sampling-time sensitivity is established in
[Jarzebowicz, 2014](https://eejournal.ktu.lt/index.php/elt/article/view/8019),
which examines current-derivative oversampling in PMSM drives. Ordinary PWM
as a virtual-measurement source is established in
[Surroop et al., 2020](https://arxiv.org/abs/2004.07656).
Both are primary sources; neither proves our IM combination is novel. Robust
experimental design and Bayesian mixtures are established statistical tools.
Novelty must be a precise incremental result beyond the closest prior work,
not simply a creative label or simulation improvement.

## Completed mixture follow-up and decision

Fresh training seeds 94200--94219 chose uniform_p15. Untouched 95200--95299:
7200 paired scenarios / 28800 decisions / 100 seed clusters, zero failures.
Mixture-hybrid normalized loss 1.015500087 -> .996234221 (-1.897%), paired
CI95 difference [-.030880948,-.007851797]. However the simpler single-Gaussian
greedy method scored .993856468; mixture-hybrid did NOT beat it (difference
.002377752, CI95 [-.001305694,+.006161612]). Mixture inference alone did not
improve fixed timing. Exact nominal 95% mixture intervals covered only 92.375%
in the hybrid arm, so bounded-error coverage is not established.

All voltage/current/torque/copper cost ledgers match across these arms. The
black-and-white Times New Roman figure was visually inspected. This remains
a synthetic single-window sampling study, not a closed-loop speed-control gain.
Do not promote a 1.9% sampling change as the dissertation's main control result.
The next priority is causal closed-loop degradation control with strong fixed
and adaptive references; preserve all frozen protocols, sources and raw results.

