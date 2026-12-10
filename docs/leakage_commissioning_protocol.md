# Frozen exploratory protocol: brief leakage-identifying commissioning

Date2026-10-06. Earlier continuous-probe and leakage-factorial artifacts stay
unchanged. Hypothesis motivated by their identification-versus-control split:
a100ms burst can retain useful leakage identification while avoiding continuous
current ripple and most input-norm cost. This is NOT a new-law or angle claim.

## Policy, fixed references and fairness

Same directly coupled joint10 EKF/FOC, priorSD.2/Q1e-5 on ALL four parameters,
loadQ.01, logbound+/-.7 and robust chronological current replay. No freezing of
parameter means, covariance, gains or Q after a burst. No actual parameters,
shaft angle or speed enter the algorithm. Flux phase is estimated from currents.

Six profiles: no probe; continuous4V fixed d-axis after250ms;100ms fixed d-axis
at50ms(preflux),250ms(ramp),800ms(late);100ms posterior-triggered d-axis.
Each finite burst is1000intervals/250four-chip zero-sum words at100us,4V norm;
commanded budget1.6V2s, compared with36V2s continuous (95.56% smaller).
V2s is NOT electrical energyJ. Actual clipping/admission and budgets are recorded.
Ordinary FOC torque remains zero until250ms EVEN for preflux probes; do not move
the torque-enable time merely to inject a burst.

Posterior trigger checks on the global20ms grid from50ms: estimated log-leakage
variance>=.03^2, estimated flux norm>=.2Wb and current norm<=1.4A. If not triggered,
start at800ms deadline. Once started, allocate exactly100ms, no retriggering.
The posterior threshold is a HEURISTIC, not calibrated data-only observability.
All profiles use the same fixed-word forecast admission every20ms (peak<=2.6A,
incremental mean torque<=.005Nm/RMS<=.03Nm/voltage<=.95Vdc/sqrt3), physical voltage
clipping and estimated-motor snapshot, INCLUDING its estimated leakage.

## Pilot registration and endpoints

Seed-field search found102200--102209 and110200--110219 unconsumed. Reserve pilot
102200--102201, later training102202--102209; confirmation110200--110219 stays
UNOPENED until a useful candidate and strong fixed references are frozen.
48trajectories:6profiles x4common cases x2fresh seeds,2.5s each. Same frozen plant,
nominal F2 prior,current2.8A,torque.6Nm,Vdc325V,bw80,load/noise/delay/dropout/
quantization/thermal drift, identical exogenous seeds. No hardware commands.

Record final relative leakage error, first100ms sustained within2% (right-censored
if never attained), dense original tracking MAE/peaks/copper and steady torque/
current SD, recovery censoring and runtime. Record late ACTUAL speed MAE from
the existing5ms trace after1.7s; label this sampled metric, not dense MAE. All
trace logs and truth comparisons are EVALUATION only. Controller additionally
logs estimated parameter variance without receiving plant truth.

This experiment's PRIMARY hypothesis is identification/cost, NOT>=20% speed
improvement. Prespecified identification/cost screen in BOTH drift/composite:
final mean leakage error<=2% AND>=80% lower than equally strong unprobed joint10;
late sampled speed MAE<=+5%,peak<=+5%,torqueSD<=+10%,copper<=+1% versus no_probe;
full candidate completion/no2.8A breaches/no clipping; actual probe budget<=1.6V2s.
Nominal late sampled speedMAE<=+10%. Report slow3rad/s limitations separately.
Also explicitly report a distinct CONTROL screen (>=20% dense speed MAE reduction
in both degraded cases with the same cost safeguards) and don't conflate it with
identification success. Two seeds cannot confirm either hypothesis statistically.

For any adaptive scheduling gain compare posterior profile with the strongest
pilot-selected fixed100ms profile at equal actual budgets (per-seed difference
<=1%). Fixed selection is based on mean leakage error among profiles meeting
the cost/speed screen in each declared regime. This is exploratory training,
not scenario knowledge in the operational policy. If none pass, no admissible
fixed comparator exists. Every fixed profile and cost must remain visible.
If practical screen passes, extend training, freeze selection and run an
untouched confirmation with paired cluster/multiplicity-aware uncertainty.
No amplitude/threshold retuning or selective seed exclusion after results.

## Limitations

One common leakage scale fits this linear stress family; separate leakage ratio
changes/saturation/new motors unvalidated. Input admission is point-predicted,
not a safety theorem. No calibrated posterior coverage, absolute shaft angle,
gate-level PWM/no-shoot-through/ADC/dead-time/THD or hardware timing claim.
An offline commissioning improvement is not automatically scientific novelty
or a new useful closed-loop law. Historical negative results are not overwritten.
