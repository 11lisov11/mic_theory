# Frozen training factorial: Rs drift density and commissioning

Date2026-10-06. Sequential hypothesis AFTER the commissioning pilot102200--1:
short bursts identify leakage, but final error/ripple/control tradeoffs differ
by regime; no global identification/cost screen passed. Preserve that evidence.

H: a common small parameter process density1e-5 treats drifting logRs as nearly
static and can misattribute late voltage/current residuals. Test whether Rs
process-density calibration changes the usefulness of a fixed100ms ramp burst,
without confusing better observer tuning with a new input/control law.
Rs density is a variance-rate modeling hyperparameter, not an actual measured
temperature, physical thermal model, oracle drift input or scientific innovation.

Grid logRs process spectral densities1e-5,1e-3,1e-2,1e-1 per second, all applied
to BOTH strong unprobed joint10 and fixed4V100ms ramp-burst joint10. Other parameter
densities stay1e-5, same initial priors/clipping/loadQ/replay/controller/plant.
No covariance/mean/gain freeze or additional hidden measurements. Current/command
voltage only; actual speed/parameters are solely for offline evaluation.

64full2.5s trials:4densities x2profiles x4cases x2FRESH seeds103200--103201.
Seed-field search found range103200--103209 unconsumed; reserve103202--103209 for
later training, not a confirmation.110200--110219 remains LOCKED/UNOPENED.
Use frozen benchmark/prepared F2 prior,2.8A current/.6Nm torque/325V/100us/bw80,
identical loads/noise/delay/dropout/quantization and all trace/endpoint definitions
from leakage_commissioning_protocol.md. Save every trial and failure tail.

Compare burst vs unprobed at EACH common RsQ before training selection. Also
compare each calibrated no-probe arm with the original low-Q no-probe reference.
Strong per-case baseline is the lowest dense speed-MAE unprobed density among
complete/no-current-breach arms with mean peak<=+5% original low-Q unprobed.
Best burst uses the SAME density-grid/peak criterion. This is retrospective
training selection, not scenario knowledge in an operating algorithm. Retain
all cells; no amplitude/duration/density grid expansion after looking at results.

Distinct screens in both drift/composite: selected burst vs strong selected
no-probe: CONTROL needs>=20% dense speed-MAE reduction; IDENTIFICATION/COST needs
final leakage error<=2% and>=80% reduction. Both require late sampled speedMAE
<=+5%,peak<=+5%,torqueSD<=+10%,copper<=+1%,candidate complete/no2.8A breach/no clip,
input budget<=1.6V2s. Report nominal and slow cases explicitly, including censored
identification/recovery. Pilot means are NOT statistical confirmation; selecting
different winners in different regimes is NOT a deployable switching policy.

If useful, extend training/freeze manifest then independently confirm. No new-law,
calibrated posterior, absolute angle, gate-level PWM or hardware claim. Accelerated
Rs change in this stress test is not a validated physical motor thermal trajectory.
