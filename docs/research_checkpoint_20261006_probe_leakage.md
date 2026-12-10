# Research checkpoint: equal-budget probing and missing leakage direction

Read `control_relevant_probe_research.md` and the two new frozen protocols.
This supersedes `research_checkpoint_20261006_information_coupling.md`.

This turn:80complete2.5s trials,2million live100us steps, no numerical failures,
2.8A breaches or voltage clipping;187focused tests passed. Both PNGs viewed clean,
all experiment source/input hashes matched. No hardware/firmware/git/automation
mutations; preserve all unrelated dirty configuration/scalar/ident files.

New control/control_relevant_probe_selector.py selects four4V zero-mean/equal-
energy four-chip words via estimated flux phase and nuisance-projected local
FOC command uncertainty,20ms forecast/decision. No truth inputs or absolute
shaft angle. Every probed trajectory actually36V2s, not electrical energyJ.
48pilot trials100200--100201 CONSUMED:adaptive mostly cyclic, worse than best
fixed d-axis under drift/composite53.70%/56.96%; worse than strong unprobed
direct joint9 speed325.26%/297.83%; torqueSD+220%/+179%. No practical screen pass.
Evidence experiments/control_relevant_probe/pilot_20261006,
rawSHA94ef9d94aa3c7d4221f48b7798a64c305fa020f4d417b523367338548ec57670.

NEW subsequent hypothesis: stress plant20%leakage mismatch was absent from
observer. Added control/leakage_adaptive_induction_ekf.py with one common positive
leakage scale, state10, analytic continuous/RK4 Jacobians, finite-difference and
inactive-state equivalence tests. New estimated-motor proxy preserves that
leakage in frozen fixed-probe forecasts. No actual parameter passed to policy.

32factorial trials101200--101201 CONSUMED:joint9/joint10 x no_probe/fixed_d_axis.
Final joint10 leakage error unprobed->probed drift11.137%->.346%,composite10.127%
->.229% (TWO-SEED means, not significance proof). Correcting model reduces old
probed speed MAE47.63%/48.33%, but new probed controller is still+.61%/+5.78%
worse than strong joint10 UNPROBED. No useful new input law established.
All slow recoveries censored. Single-common-leakage stress family limitation.
Evidence experiments/leakage_probe_ablation/pilot_20261006,
rawSHA44052bc088be6123d92ae1bbd312b11befe414a54d6af3273a1c386ae3d1bd47.

Next: separate protocol/track for short commissioning-only leakage-identifying
burst, then no persistent probe. Strong joint10 no_probe and continuous fixed
probe references; equal-total-energy fixed burst; identification time and late
speed/ripple/loss metrics. NO artificial covariance collapse/frozen false certainty.
Alternatively a four-target information selector including leakage AND actual
disturbance cost/no-excitation option, not the failed three-target score.
Neither next algorithm is implemented yet. Reserve new seeds before running.
Unused100202--100209,101202--101209;110200--110219 confirmation untouched/locked.
97200 holdout consumed long ago;99200 still reserved, not to rescue pilot failures.
