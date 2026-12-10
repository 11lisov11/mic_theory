# Preregistered full-startup voltage-bias comparison

2026-10-06 BEFORE any full-loop outcome on new seeds. No algorithm tuning.
The old matched100ms diagnostic is not confirmation. This track tests whether
the same fixed80 bias-aware observer/filter transfers to the ENTIRE noisy run.
No information selector/AI/novel-law/hardware/absolute shaft-angle claim.

Arms: frozen joint10 projectedFIXED80 versus joint12 bias_projectedFIXED80.
Same initial physical state0, nominal prior/config, torque.6Nm, current-reference/
prediction1.25A, bus325V,80Hz5% reference interval.3--1.3s, speed-bandwidth80,
load feedforward, parameterQ1e-5/loadQ.01, logbounds+/-.7. Candidate adds stationary
biasmean0/priorvariance1V^2/Q0 and estimatedbias in projection. No prior retuning.
Start timestamp replay at true time0 with appropriate10/12D initial priors; full
3sample delay, current Gaussiananisotropicnoise, impulses/quantization/dropouts
and physical drift from existing prepare(). No pending-history approximation.

All SIX fresh EXPLORATORY seeds108204--108209,4cases (nominal,parameter_drift,
composite,slow_composite),3distortions x2arms=144paired-common-seed2.5s runs.
These seeds had no results.json/manifest row when checked. All are consumed when
this study runs. Final110200--110219 and older99200--99219 remain UNOPENED.
Case load/physicalparameters/noise/dropout from original prepare(seed). Equal
seed/case data across arms AND distortion comparisons; never independent time
samples or latent-point pseudoreplication. No motor parameters fabricated from
nameplate; same frozen AIR56B2 F2sample128 prior (not a uniquely identified motor).

Extra voltage distortions, EVALUATION MODEL ONLY, added after original converter
drop: none0; constant independent normal(0,1V) alpha/beta drawn with NumPy
RNGseed=seed+430000, vector same across cases/arms; current_sign =1V*tanh(true
current/.05A) on each alpha/beta component. No controller knows distortion label,
true vector/physical parameters/current/state; it gets measured currents ONLY.
current_sign is an ASSUMED mismatched distortion model, not an identified real
inverter. Candidate is not told when/how to adapt to different labels.

Record every partial/failed run, command and estimated/true trajectories for
evaluation only, current breaches/peak, actual Cuenergy, command norm integral,
reference budget, voltage correction cost, parameter bounds, robust-NIS/replay
counts, nuisance posterior/current-prediction residual and hosttiming.20A is only
a numerical plant guard;1.35A alpha-beta criterion is NOT hardware validation.
Tracking/estimation MAE on[.8,2.5)s (unchanged baseline definition); do not replace
actual tracking with posterior proxy. Track per-seed noninferiority diagnostics.

Prerequisites before fresh runs: reproduce OLD joint10/no-distortion baseline
for108200nominal and108201composite within relative1e-9/absolute1e-10 in tracking/
estimation/peak/Cu/steadytorqueripple/referencebudget. Preserve failure if mismatch.
Unit checks bias0projection reduction, biasshift map, complete current-only replay,
distortionseed equality, strict job validation and no truth interface to controller.

PRIMARY family: actual tracking-MAE paired improvement under CONSTANT distortion
in parameter_drift and composite. Test one-sided paired sign test on SIX SEED
differences (null improvement probability<=.5, under the prescribed independent
simulated seed distribution). Zero differences are removed; tied counts retained.
Holm correction for these TWO tests, alpha.05. This tests direction/median-type
improvement, not magnitude or universal behavior; report six differences and
effect sizes too. No extrapolation outside this plant/noise/distortion model.
No interval derived from time samples. No optional stopping/seed additions after
viewing outcomes. If ANY paired primary run fails/incomplete, no significance
claim on survivors and primary gate fails. Missing/failure cannot mean safe.

Practical gate: >=20%mean trackingMAE reduction in BOTH primary cells plus both
Holmadjustedp<=.05; no case/distortion trackingmeanregret>10%, meanCu or command
normcost increase>5%; no increased breachcount or worst peak in any of12cells;
no new failed/unsuccessful-solver runs; full equal referencebudget for healthy
trials. Cost and no-bias/mismatch gates are finite-sample diagnostics, NOT separate
confidence-certified noninferiority tests. ALL outcomes/metrics shown even if
primary or generalization gates fail. Never label a partial success a full pass.

This is an exploratory fresh-seed comparison, not final untouched-holdout
confirmation. Even a pass does not establish novelty: nuisance augmentation is
the comparator improvement. Subsequent information-seeking algorithms must beat
strong bias-aware fixed80 and appropriate disturbance-observer baselines. Final
holdout only after a selection rule/primary gates and model scope are frozen.

Prerequisite repair BEFORE fresh seed opening: first shadow nominal matched,
but composite108201 differed because the initial port used a global sinusoid
phase rather than the frozen baseline's100ms block-local reset. These are
mathematically equivalent whole cycles but floating-point differences can change
quantized samples. Reuse the frozen ConditionalSpectralCommissioningFOC fixed80
block implementation for BOTH arms. No tolerance relaxation/parameter change.
Initial abort retained in fresh_training_20261006/prerequisite.json; no fresh
seed was opened. Full-run evidence must go to a new directory.
