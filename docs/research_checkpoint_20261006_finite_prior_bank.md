# Research checkpoint: finite-prior bank and stress confirmation

Saved 2026-10-06 after a resumed turn. Original experiments are dated 20261004;
do not relabel their dates or rerun as though their test seeds were untouched.
No hardware commands, firmware changes, commit, push or automation changes.
Unrelated tracked dirty files and deleted .tmp_pytest links remain untouched.

## Completed

- Read repository status and previous residual-evidence checkpoint.
- Added normalized finite-prior current residual bank, separate runner and
  frozen training/confirmation protocol. Six causes, four noise components.
- Checked absolute likelihoods against dense covariance calculations and
  verified joint noise/class normalization instead of averaging posteriors.
- Training 82200--82219 selected fixed_r0_s15 from four equally capable fixed
  models. Original untouched confirmation 83200--83299 has 14400 windows,
  115200 decisions and 100 independent seed clusters; no failures.
- Primary risk 0.2334028 -> 0.2282778 (-2.196%); paired difference CI97.5
  [-0.008056,-0.002389]. Accepted fraction 55.764% -> 55.639%, accepted error
  10.125% -> 9.136%. One of 24 cases regresses. Not efficiency/tracking gain.
- Fresh frozen stress 85200--85299: 57600 windows, 172800 decisions, zero
  failures; unchanged original training reference and unchanged algorithm.
  Whole-grid risk 0.2950278 -> 0.2752361 (-6.708%); difference CI99
  [-0.024000,-0.015729]. Separate aggregate reductions: anchor error x2
  1.801%, class amplitudes x2 2.708%, Rr/Lm bias x2 2.356%, unknown strong
  rho=0.8 noise 15.749%. All five prespecified CI99 screens passed.
- Keep limits: 22/96 descriptive scenario regressions; unknown-noise accepted
  error still 26.085%, accepted coverage only 51.833%. This is not permission
  for unrestricted adaptation or power testing.
- Raw/source/input/training hashes match. Stress report builder independently
  recomputes saved statistics from raw results. PNG figures visually checked.

## Read first on continuation

`docs/finite_prior_residual_bank_research.md`
`experiments/finite_prior_residual_bank/confirmation_20261004/analysis.json`
`experiments/finite_prior_residual_bank/stress_20261004/analysis.json`
`experiments/finite_prior_residual_bank/stress_20261004/results_report.md`

Core: `control/finite_prior_residual_bank.py`.
Frozen runners: `tools/study_finite_prior_residual_bank.py` and
`tools/study_finite_prior_residual_stress.py`.
Protocols are separate files in docs; never edit and reuse old holdouts.
Report-only builder may change without relabelling core experiment provenance.
Reproduction commands are in the main report.

## Important scientific limits

The anchors are synthetic, NOT estimates produced by a causal EKF. Confirmation
prior scales match generator scales; stress varies them separately. Six causes
are exclusive, model bias only spans Rr/Lm, voltages stay [30,10] V. Independent
RK4 code still shares ideal constant-inductance physics with the predictor.
No absolute-angle information was invented. Bayesian/multiple-model methods
are established; the current gain does NOT establish scientific novelty.
Report contains verified primary related literature, including ICEM 2026 MERL
work on nameplate-plus-measurement identification. Not an exhaustive search.

Do not compare absolute six-class risks directly to the prior five-class data.
The giant no-bias ablation gain is not the fair strong-baseline improvement.
Do not infer deadline readiness from host experiment runtime.

## Next defensible experiment

1. Collect anchors and voltage/current histories causally from the working
   current-only EKF/FOC trajectory, never from plant truth. Replay timestamps
   consistently; overlapping windows require trajectory-level statistics.
2. Check posterior calibration and rejection for actual observer errors,
   simultaneous load + model bias and converter/model discrepancies.
3. Compare a bounded evidence-conditioned load adaptation to the frozen
   energy gate AND strongest tuned fixed controller. Include a best fixed
   diagnostic covariance selected on separate stress training, not on test.
4. Primary closed-loop metrics must include speed error, current peaks,
   instability/failure counts, control effort and rejection coverage. Any
   accepted diagnostic decision is not automatically a safe control action.
5. Proposed fresh cohorts 86200--86219 training and 87200--87299 confirmation:
   check all experiment registries for prior use before reserving them. They
   were not consumed by this turn. 82200/83200/85200 ranges are consumed.

External motor/plant inputs under C:/mic_practice are hashed dependencies.
Passport alone does not uniquely identify motor parameters. Preserve all
unrelated changes; no hardware interaction in this research track.
