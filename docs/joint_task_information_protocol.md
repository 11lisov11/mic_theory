# Registered prerequisite: joint state/parameter task sensitivity

2026-10-06, BEFORE replay audit. This is a derivative/methodology prerequisite,
NOT a new control law, live selector, seed validation, or gain experiment.

Hypothesis: projecting all state/load/bias directions away and scoring only
four parameters can rank inputs differently from a finite-prior joint future
speed/flux task. First check fourteen known-input RK4 tangents by direct central
finite differences, against the frozen current derivative helper and independent
constant-parameter plant. Keep initial i/flux/speed/load, logRs/Rr/Lm/leak,
constant two-axis voltage bias and current offset (14 dimensions). No angle.
Current offset affects measurements, not open-loop physical dynamics.

Use frozen first spectral pilot108200--108201 ONLY; no new seeds/holdout.
Compare recorded fixed10/40/80 inputs at ALL five40ms windows and ALL four cases
on the SAME estimated anchor, covariance and received-sample mask from fixed80.
Replaying commands from other controller trajectories is a counterfactual
KNOWN-INPUT diagnostic, not the commands that live feedback would produce
at this anchor. Record currents, failures and discrepancies; do not interpret
ranking differences as physical drive improvement or a legal equal-cost action.

Finite diagonal prior standard deviations in physical coordinates:
[.05,.05,.02,.02,5,.1,.2,.2,.2,.2,1,1,.01,.01]. Evaluate global prior multipliers
.5/1/2, NO tuning, keeping the exact same prior for all compared input histories.
They are assumed priors, not captured live EKF covariance or calibrated bounds.
Gaussian batch proxy assumes independent temporal current errors with recorded
2x2 covariance; delay/replay correlations and process drift are NOT represented.
Only received/accepted flags add measurement information.

Use one COMMON task mapping from the80 input at the reference anchor followed
by20ms of held last voltage. Speed normalization1rad/s, flux normalization.02Wb.
Both initial-state and parameter/bias sensitivities enter its variance.
This known-input future ignores policy/PI/observer corrections and costs. Report
peak replay currents; no threshold here is a safety or hardware certificate.
Old parameter-trace criterion is a diagnostic ablation, not a calibrated target.

Total audit grid:2seeds x4cases x5windows x3input histories x3prior scales=360
scores on40reference anchors. Ranking ties within1e-10 relative prefer80 then40.
All failed cells retained; no best-prior/case selection, no significance or
control-gain claim. Compare joint ranking to parameter-only trace ranking and
report prior sensitivity. Next step remains true CURRENT-ONLY closed-loop
controller/observer sensitivity, not perfect-state feedback.
