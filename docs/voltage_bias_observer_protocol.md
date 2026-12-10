# Registered stationary voltage-bias observer ablation

2026-10-06 BEFORE outcome runs. Follow up on the previous OLD-grid finding:
127finite current-criterion breaches came only from pure voltage-bias directions.
Hypothesis: separate current-only estimation of additive voltagebias avoids
misattribution to motor logs, and including that estimate in the final-current
projection improves the finite-grid risk/criterion without ideal-state feedback.
This is NOT a novelty claim or a real inverter error model identified from data.

Freeze three arms before comparison: joint10 strongest projected fixed80,
joint12 bias_observer (unchanged projection) and joint12 bias_projected. New
states are constant alpha/beta voltagebias2 with mean0, assumed prior1V^2 each,
independent of captured P10; bias Q=0, unbounded finite estimate, logs clipped
at identical+/-.7. Same joint10 captured x/P/Q/R and PI, sample timing,80Hz5%
complete-cycle100ms reference budget. No hyperparameter search or prior shrinking.
Bias is added internally to predicted voltage; current projection offset gains
the estimated gain*bias term ONLY in bias_projected. Physical bias remains an
unknown hypothetical perturbation; policy receives currents only.

First validate12-state RK4 tangent against finite differences AND independently
implemented physical motor at all16anchors, twelve directions,200steps with
held known zero voltage; bias anchors [0.7,-0.4]V, FDstep1e-5*STD12. Scale rows
bySTD12, derivative tolerance5e-5*(1+max normalizedanalytic derivative), state
match toleranceabs1e-8/rel1e-9. This is a known-input EKF transition prerequisite,
NOT a closed-loop policy derivative proof. No true angle in observer/policy.
Check Joseph PSD, covariance propagation, zero-bias zero-prior reduction, delayed
replay and missing-current anti-oracle behavior. Scoped adapters only in isolated
processes; never threaded/live control. Preserve all original frozen sources.

Then all16 OLD estimated anchors x3arms x(28previous cubature points+center)
=1392previews. Same Cholesky prior and latent perturbations from parent, fixed80
only; no best-frequency selection. Full100ms and held reference. Zero future
noise/dropout as parent finite audit. Delayed pre-horizon samples unavailable.
Reproduce baseline risk/current/budget against frozen parent80cells with
relative1e-9/absolute1e-10; stop comparison on mismatch. All failures retained,
no survivor renormalization. Criterion1.35A remains an alpha-beta research
threshold, not hardware protection certification.

Report weighted estimation risk, center(bias0) regret, current breaches/worst
peak, solver/infeasibility, reference budget, command-voltage norm integral and
hypothetical stator copper energy. Reuse all prior points, not just the bad ones.
Diagnostic advancement gate (NOT confirmatory statistics): risk ratio<=.8 in
both parameter_drift/composite, no case risk ratio>1.1, breach count<=half baseline,
no larger worst peak or new failed trajectory/solverfailure, copper<=1.05baseline
in every case, reference budget equality. Center risk is near zero so use
absolute meanincrease<=1e-6 instead of unstable percentage. Host timing recorded,
not MCU timing. Observer_only ablation distinguishes estimator from projection.

These old seedclusters are ALREADY consumed, not independent confirmation.
No final holdout/new motor seed. Do not call passing a diagnostic gate statistical
superiority, energy efficiency, new law, or successful shaft-position control.
Before any fresh full-loop trial: include actual speed ramp, prior delayed ring,
measurement-noise/drift/offset cases, nuisance posterior calibration and runtime.
Model-correct bias estimation alone cannot certify actual-current safety.
