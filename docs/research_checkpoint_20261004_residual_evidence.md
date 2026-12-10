# Checkpoint: causal residual-cause diagnostic

Read `docs/current_residual_evidence_research.md` and its protocol first.
This follows the observer-stress checkpoint; old outputs stay frozen.

## Completed

- Added `control/current_residual_evidence.py`: nuisance-projected Bayesian
  evidence, IID/AR(1) whitening, load/Rs/joint/impulse hypotheses, reject option.
- Added frozen runner and strict paired-analysis/report/figure tools.
- Pilot 79200--79201: 160 windows, no failures.
- Confirmation 81200--81299: 8000 windows, 48000 decisions, 100 independent
  seed clusters, no failed/missing decisions, source/input hashes unchanged.
- Added thirteen tests including dense algebra comparisons and ideal linear
  generative Bayes-risk calibration; no controller truth arguments supplied.
- Final combined current-only research regression run: 68 tests passed.
- Generated and visually reviewed monochrome PNG/SVG and complete tables.
- No hardware/firmware operations, mains power, unrelated edits or Git push.

## Result: MIXED / NICHE diagnostic, not new closed-loop control

Matched motor + rho=0.6 + 12.8 ms: AR(1) Bayes risk 0.3084 vs BIC GLRT
0.4206 (-26.68%, prespecified paired CI97.5 difference -0.1324..-0.0922).
Versus IID Bayes 0.3776: -18.33%, exploratory CI95 difference -0.0938..-0.0450.
Price: only 36.4% accepted, 14.84% error among accepted; 63.6% rejected.

Full grid: IID risk 0.34985 beats AR(1) 0.39740. Fixed rho is harmful when
actual noise is IID. The information guard changes no decisions; no added
benefit. Model mismatch causes false physical diagnoses and overconfidence.
These error rates cannot authorize automatic physical adaptation.

Files: `experiments/current_residual_evidence/confirmation_20261004` contains
raw/analysis JSON, report, CSV and figures. Generator run: 17.21 s host Python;
no MCU deadline proof. This uses synthetic anchors and constant voltage windows,
not anchors from a running sensorless loop. Motor is still a simulation prior.
No improved speed/efficiency, new control law or absolute-angle result is claimed.

## Next isolated experiment

Test noise-model uncertainty + unexplained parameter residuals before physical
adaptation. Use finite anchor-state priors and correctly normalized absolute
likelihoods; simply averaging present rho-conditioned posteriors is invalid.
Verify against dense covariance first. Add an unknown-cause option and reserve
separate earlier calibration windows rather than fitting the evaluated window.
Compare against strong fixed IID/AR(1), BIC and constant-reject policies under
equal calibration/tuning budgets, declared risk and accepted-coverage metrics.

All 81200--81299 seeds are consumed. Do not retune or replace those results.
Suggested fresh training 82200+ and validation 83200+ are not yet consumed;
freeze ranges/settings before inspecting them. Test correlation mismatch,
Rr/Lm/Rs errors and actual estimated anchors before a closed-loop adaptation
experiment. Existing short-window information threshold is not promoted.

The broad Bayesian/multiple-model idea has prior art; novelty would require
a specific validated algorithmic distinction. Issue #1 angle-observability
discipline and all previous hardware prohibitions still apply.
