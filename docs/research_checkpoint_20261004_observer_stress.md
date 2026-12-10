# Checkpoint: timestamped currents and residual identifiability

Read this file and `docs/current_observer_stress_research.md` before continuing.
This supersedes the next-step portion of the earlier speed-loop checkpoint;
older evidence and frozen outputs remain unchanged.

## Completed

- Added chronological fixed-lag EKF replay of historical commands and Q.
- Added simple robust NIS weighting and four-sample persistence references.
- Corrected persistence reset on missing measurement index.
- 576 closed-loop trials: eight arms, six cases, seeds 78200--78211.
- No numerical failures, complete balanced paired data and matching SHA256.
- Independent known-delay and impulse comparisons; all other arms retained.
- Built 15-family coverage inventory: nine have repository sources; only the
  current-only averaged-voltage FOC branch has this specific validation.
- Added analytical seven-column RK4 sensitivities, current-noise whitening
  and nuisance-projected load/Rs information. Six tests validate derivatives,
  coordinate invariance, zero excitation and nuisance projection.
- 36 deterministic local diagnostics saved separately from Monte Carlo trials.
- 55 focused regression/unit tests passed in the final combined run.
- Reports, full means/intervals, traces, monochrome PNG/SVG; figure visually checked.
- No hardware commands, firmware changes, mains operation or Git push.

## Results

At 0.3 ms measurement delay: timestamp alignment reduces speed-tracking MAE
41.15% (1.76847 -> 1.04066 rad/s); ratio CI97.5 0.4115--0.7628. Mean trial
peak current +5.98%; three extra EKF predictions per normal interval.

With impulses: simple robust weighting reduces tracking MAE 1.83%
(1.05806 -> 1.03873 rad/s); ratio CI97.5 0.9491--0.9996. Steady torque SD
-37.55%, current SD -36.79%; these are exploratory metrics, not losses/THD.
The tracking interval nearly touches one; do not exaggerate this effect.

Model mismatch remains large; persistence alone does not identify its cause.
At a 3 rad/s target the degraded case has MAE above 5 rad/s. No universal
low-speed, degradation, novelty or hardware-readiness claim is justified.
Robust weighting downweights ~43% of samples in drift/composite cases,
not only the rare injected impulses.

## Files and evidence

- `experiments/current_observer_stress/confirmation_20261004/results.json`
- Same directory: `analysis.json`, `results_report.md`, `summary.csv`,
  `confirmation.png/svg`, first-seed per-case/method CSV traces.
- `docs/current_observer_stress_protocol.md`: local pre-run protocol.
- `experiments/current_residual_identifiability/local_diagnostic_20261004`:
  synthetic-estimate sensitivity study, not physical motor identification.
- `experiments/control_method_coverage/coverage.md` and `inventory.json`.

Pilot seeds 77200--77201 and heldout seeds 78200--78211 are now consumed.
Do not retune on either confirmation set or overwrite historical pilots.
The older 74200/76200 cohorts are also consumed. Its earlier 4.21% gate
gain is a different benchmark contract and must not be pooled with this one.

## Next isolated experiment

Build a causal load-vs-Rs-vs-impulse evidence classifier using the checked
sensitivities, and decline adaptation when conditional information is weak.
Include uncertainty from speed/flux/current initial states, and assess unknown
Rr/Lm and temporal noise correlation rather than assuming them away.
Compare against fixed Q, energy gate and robust references with equal tuning
budgets. Use a new training cohort and reserve fresh validation seeds before
results are examined. Diagnostic rank alone is not statistical detectability.

Separately integrate V/f, DTC, deadbeat and FCS into an estimated-state common
contract. Avoid comparing nearest-vector switching and averaged continuous
voltage under unmatched plant/control physics. Add signed load, reversals,
weakening, nonlinear saturation, degraded sensors, bus variation and deadlines
in explicitly finite protocols. Six inventoried families remain unimplemented
in this current-only track; all worldwide controls cannot be exhaustively listed.

Scientific novelty still requires a concrete algorithmic distinction and prior-art
comparison; the present timestamp/robust references are established techniques.
The motor remains a simulation prior, not hardware-identified AIR56B2.
