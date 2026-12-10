# Residual-cause evidence for a current-only induction drive

## Verdict: MIXED / NICHE diagnostic, not a deployed control improvement

Implemented and tested a causal window classifier that distinguishes nominal
operation, constant load perturbation, constant stator-resistance perturbation,
both perturbations and one current-sensor impulse. Bayesian evidence is computed
after whitening noise and removing five initial-state nuisance directions.
Unknown cause/amplitude/impulse location are not given to the classifier.

This completes the classifier experiment proposed in the observer-stress
checkpoint, not its integration into the speed-control loop. Sensorless
mechanical-angle limitations from issue #1 remain unchanged: this ideal
symmetric machine model does not provide absolute shaft-angle information.

## Algorithm and causal contract

Use the sensitivity model already verified by finite differences. A window
contains historical currents, known command history and an anchor state
estimate available at its start. In this benchmark anchor estimates are
synthetic, with independent initial-state error added only inside the plant.
No measured encoder angle/speed, actual load or actual motor parameters enter
the classifier. This contract is suitable for offline diagnostics; it is not
yet tested with anchor errors produced by a running EKF/controller.

Stationary AR(1) noise with covariance R is whitened as:

```text
w_0 = R^(-1/2) e_0
w_k = R^(-1/2) (e_k-rho e_(k-1)) / sqrt(1-rho^2), k>0
```

Let P remove the whitened initial current/flux/speed nuisance columns and
r=P w. A physical hypothesis uses projected current sensitivity columns G,
scaled by declared load/Rs prior standard deviations. Gaussian latent
amplitudes give the low-rank log Bayes factor relative to nominal:

```text
log BF = 0.5 b' (I+G'G)^(-1) b - 0.5 log det(I+G'G), b=G'r.
```

The impulse hypothesis averages likelihoods across all possible sample
positions, with two Gaussian axis amplitudes per position. Five class priors
are equal. A wrong accepted label costs 1, correct label 0, rejection 0.4.
The Bayes action accepts its most probable label only when its probability
exceeds 0.6. Those costs are declared diagnostic costs, not physical damage.

The fixed BIC/GLRT reference replaces the Gaussian amplitude integration by
a least-squares maximum-likelihood fit with dimension and impulse-scan
penalties. Its softmax scores are not claimed calibrated probabilities.
The information-guarded variant additionally rejects physical labels when
the weakest scaled conditional sensitivity is below one.

## Frozen experiment

Pilot seeds: 79200--79201, 160 windows. Independent confirmation:
81200--81299, 100 seed clusters, 8000 windows and 48000 method decisions.
All methods receive identical exogenous noise, initial error, fault amplitudes
and impulse positions. There are no failed windows or excluded decisions.
Controller/source/input hashes match. Runtime was 17.21 s on this host;
that includes generation and all classifiers and is not an MCU timing result.

Six fixed methods: IID Bayes, fixed-rho AR(1) Bayes, fixed-rho BIC GLRT,
information-guarded Bayes, always reject and always nominal. Two anchor
speeds (3/150 rad/s), two historical windows (1.6/12.8 ms), true noise rho
0/0.6 and matched/mismatched motor give sixteen scenarios. The AR(1) method
always assumes rho=0.6, including actual IID cases; no true rho is passed
to it by the generator. Noise covariance is a declared prior, not an
estimated hardware calibration. Mismatch is Rr +8% and Lm -5%, holding
leakage inductances fixed. Base voltage [30,10] V is not an optimized or
torque-equivalent probe. Plant states evolve nonlinearly in the independent RK4
implementation, but both plant and prediction use the same ideal-model family.

Load/Rs priors match the generator's amplitude scales; this is an advantageous
declared condition, not proof of broad generalization. Five initial nuisance
directions are projected out, while actual initial error SD is smaller than
their declared scales. Changes are constant from window start, not mid-window
steps or drifting parameters. Simulated model bias has no explicit unknown
class and can be mistaken for a physical cause.

## Results

The prespecified matched-motor/correlated-noise/12.8-ms comparison gives:

| Quantity | AR(1) Bayes | AR(1) BIC GLRT | IID Bayes |
|---|---:|---:|---:|
| Diagnostic risk | 0.3084 | 0.4206 | 0.3776 |
| Accepted windows | 36.4% | 89.6% | 69.6% |
| Error among accepted windows | 14.84% | 42.30% | 36.78% |

Bayes reduces risk 26.68% against BIC GLRT; paired difference CI97.5
[-0.1324,-0.0922], 100 seed clusters. Against the stronger IID Bayes
reference in the same region the reduction is 18.33%; paired difference
CI95 [-0.0938,-0.0450]. The latter comparison is exploratory, not a newly
promoted primary endpoint. Always rejecting has risk 0.4. The gain is bought
with rejection of 63.6% of windows, not universal accurate classification.

Across the full balanced grid:

| Method | Risk | Accepted | Accepted error | Wrong with confidence >=95% |
|---|---:|---:|---:|---:|
| IID Bayes | 0.34985 | 45.98% | 29.09% | 1.41% |
| AR(1) Bayes | 0.39740 | 40.40% | 39.36% | 6.45% |
| AR(1) BIC GLRT | 0.55055 | 77.55% | 59.41% | 17.40% |
| Information-guarded AR(1) Bayes | 0.39740 | 40.40% | 39.36% | 6.45% |
| Always reject | 0.4 | 0% | undefined | not applicable |

AR(1) Bayes is worse than IID Bayes on the full grid by 0.04755 risk;
exploratory CI95 [0.03390,0.06090]. Its tiny full-grid gain against constant
rejection is not significant (difference CI95 [-0.01688,0.01143]). IID Bayes
beats constant rejection on the pooled grid by 0.05015 (CI95
[-0.06148,-0.03860]), but has important mismatch regressions.

The information guard changes **zero** decisions and gives exactly the same
risk: it adds no demonstrated value here. On very short windows the correctly
specified Bayes rule already rejects ambiguous physical causes and mostly
accepts the imposed large sensor impulses. On longer windows the additional
threshold does not activate. Do not call this an improved information-aware
controller. Fixed-rho whitening is harmful when the true noise is IID.

These are diagnostic outcomes, not motor-speed, torque, loss or efficiency
gains. Accepted error rates remain too high to authorize direct parameter
adaptation or hardware operation. Brier, log loss, confidence errors, every
scenario and every cause are retained in the machine-readable analysis.

## Checks and evidence

Thirteen new focused tests validate whitening against a dense stationary
covariance, low-rank evidence against dense covariance likelihoods, all
impulse-position factors, posterior normalization, nuisance invariance,
rejection costs, reproducibility, caller contracts and analysis completeness.
A 1000-window correctly specified linear-generative test checks predicted
Bayes risk against empirical risk; it is numerical-fidelity testing, not
physical calibration. This distinguishes algebra bugs from the substantial
calibration errors observed under nonlinear/misspecified conditions.

Evidence is under `experiments/current_residual_evidence/confirmation_20261004`:
raw JSON, analysis JSON, CSV, full Markdown report and monochrome PNG/SVG.
Figure labels were visually checked. Historical observer/stress results and
all consumed cohorts remain unchanged. There were no hardware commands,
firmware changes, mains-power tests or Git push.

## Prior art and novelty

Bayesian diagnosis and multiple-model motor observers are established:

- [Bayesian Gaussian Mixture Model Classifier for Fault Detection in Induction Motors Using Start-Up Current Analysis](https://www.mdpi.com/1996-1073/19/5/1328)
  treats rotor-bar diagnostics from current spectra. It is related prior art,
  not the same load/Rs window method or a benchmark reproduced here.
- [A Speed and Flux Observer of Induction Motor Based on Extended Kalman Filter and Markov Chain](https://doi.org/10.1109/TPEL.2016.2623806)
  uses multiple-model estimation. Thus mixing observer models alone cannot
  establish a new control principle.
- [On Line Diagnosis of Induction Motors for Additive and Short-Circuit Windings with Extended Kalman Filter](https://doi.org/10.1016/S1474-6670(17)36595-3)
  already combines parameter estimation and additive fault diagnosis.

This bounded primary-source search prevents broad novelty claims; it is
not an exhaustive priority search. The tested classifier is a mathematical
reference for the next hypothesis, not an asserted previously unknown law.

## Next hypothesis, with fresh seeds

Marginalize **noise-model uncertainty and unexplained motor-model residuals**
before deciding which physical adaptation is justified. Include an unknown
cause option and a causal estimate of noise statistics from a calibration
segment or disjoint earlier window. Avoid learning noise and testing on the
same residual window. Freeze any selection/training on new seeds, then reserve
a new validation cohort. Compare with the best fixed IID and AR(1) references
under equally budgeted calibration, rejection cost and coverage.

Do not simply average the current class posteriors across rho models: their
Bayes factors omit the common base likelihood within each fixed noise model,
and nuisance projection changes with whitening. Model mixing needs compatible
absolute likelihood normalizations and preferably a finite initial-state prior.
Check those likelihoods against dense covariance calculations first.

Only after reliable classification on fresh nonlinear holdouts should it
select bounded EKF adaptation in a closed speed loop. That integration must
be tested with actual estimated anchor errors, current constraints, latency,
Rs/Rr/Lm drift, saturation and new motor priors. No shaft-angle claim can
follow from this symmetric model.

## Reproduce

```powershell
python -m pytest tests/test_current_residual_evidence.py tests/test_study_current_residual_evidence.py tests/test_analyze_current_residual_evidence.py -q
python tools/study_current_residual_evidence.py --seeds 100 --seed-offset 81200 --out experiments/current_residual_evidence/confirmation_20261004
python tools/analyze_current_residual_evidence.py experiments/current_residual_evidence/confirmation_20261004
```

Reproduction depends on the external `mic_practice` motor bundle and plant;
SHA256 establishes file provenance, not a self-contained release. Bootstrap
intervals are approximate; prespecified CI97.5 screens and exploratory CI95
comparisons must not be presented as simultaneous bounds over all methods.
