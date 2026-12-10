# Registered finite-belief feedback audit

Registered 2026-10-06 BEFORE finite-belief outcomes. This follows the coupled
preview prerequisite, not a replacement of its frozen evidence. No new motor
seeds, holdout, hardware or live controller. All16 OLD estimated snapshots at
.35/.8s retained. Identical held speed command and initial PI/observer posterior
for10/40/80Hz. Full100ms, equal complete-cycle5% flux-reference budgets.

The hypothetical latent prior has14 coordinates: captured joint EKF covariance
P10, independent constant voltage-bias standard deviations1V, and independent
current-offset standard deviations.01A. These nuisance priors are assumptions;
captured P10 is not a demonstrated calibrated physical uncertainty distribution.
Use Cholesky spherical-radial cubature: +/-sqrt(14)*L[:,j], each weight1/28.
No clipping/rejection of latent points after seeing their outcomes, no random
sample selection. Verify zero mean and covariance reconstruction numerically.

For16anchors x3frequencies x(28points+1center)=1392 previews, recompute the
estimated-current voltage filter and CURRENT-only observer every100us. All
points share zero future measurement noise/dropout to isolate latent uncertainty
and fixed sensor offsets. This is not stochastic coverage/calibration and does
not include saturation, actual PWM, online drift or process draws. Delayed
pre-horizon samples remain omitted, as in the parent prerequisite.

Risk is mean over the100ms of (hypothetical speed - estimated speed)^2 plus
((hypothetical flux norm - estimated flux norm)/.02Wb)^2, then weighted across
28points. Physical/hypothetical state is used ONLY for current synthesis and
evaluation, never directly for policy. Retain every failure, partial trajectory,
current>1.35A, solver failure and changed branch. No finite risk if any point
fails; do not renormalize surviving points. Feasible diagnostic candidate means
all28points complete, no unsuccessful solver and maxcurrent<=1.35A. Finite
point feasibility is NOT robust safety, probability bound or hardware approval.

Report risk and currents for ALL frequencies, not just selected minima. A local
minimum-versus80 risk ratio is <=1 by construction and NOT observed performance
improvement. Compare branches at finite points to each frequency's center; this
tests whether infinitesimal smoothness extends to the assumed finite prior.
No hypothesis of positive controller gain is tested in this prerequisite.
Next only after this audit: preregister a causal selector with infeasibility
fallback and compute costs, then compare fresh full motor trajectories with
fixed80 on common seeds and final untouched holdouts.
