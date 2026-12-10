# Frozen exploratory protocol: causal information-projected parameter coupling

Date: 2026-10-06. Isolated research, no hardware commands or firmware changes.
Read `control_relevant_information_research.md` and the prior adaptive confirmation.
Those results are consumed; seeds97200--97219 are NOT used for tuning here.
Seed98200--98201 reserved for this pilot;98202--98209 may later be training.
Seed99200--99219 reserved, NOT run until a selection manifest is frozen.
A JSON seed-field search found no preexisting trials in these ranges.

## Hypothesis and causal rule

H: local data-only information after eliminating initial-state and sensor/voltage
nuisances can prevent unsupported EKF parameter changes entering the FOC, and
improve actual speed control versus direct adaptive coupling, not merely a fixed
model. This is a falsifiable exploratory hypothesis, not a novelty assertion.

Unchanged joint9 EKF; logsRs,Rr,Lm; nominal leakage assumptions unchanged.
On nonoverlapping40ms windows, propagate initial estimated state9 and historical
reconstructed voltage at100us; eliminate six initial states, optionally two
constant voltage biases and two current offsets. Parameter scale.2 and data-only
informationF are as in the previous foundation. Compute
K = U diag(lambda/(1+lambda)) U^T; FOC logs = K * current EKF logs, clipped+/- .7.
Equal scales make this the normalized-coordinate contraction. K follows its
window target with a10ms exponential smoother. Until one valid window, K=I:
the declared direct-adaptive warm-up reference. Insufficient samples hold target.
This is parameter coupling only; no probing voltage or new modulation yet.

Use only sample indices actually corrected by the live timestamped observer
with rawNIS<=25 (or all if robust gating is disabled). Dropouts and downweighted
samples add no information. Delayed samples at the previous-window tail arriving
after a window is closed are omitted. Post-step tangents index samples at
start+1,...,end. Current sample at window start is not counted. Live wrapper
predict collects each physical interval once; internal delayed EKF predictions
do NOT add evidence. The anchor is an estimated snapshot available at window
start; later correction replay does not retroactively replace that anchor.

## Common experiment and baselines

Frozen `study_parameter_adaptive_speed.run_trial` physics, noise, speed commands,
seeded loads, dropouts, delays, quantization and metrics. All arms have torque
limit.6Nm, current limit2.8A, vdc325V, duration2.5s,Ts100us, speed bandwidth80.
Process-local scoped factory injections do not edit the frozen harness.
Five arms: direct coupling, joint-estimator/nominalFOC, diagonal confidence,
projected unknown biases, projected known biases (state-nuisance-only ablation).
Four common cases: nominal, parameter drift, composite, slow composite.
2seeds x4cases x5arms =40 pilot trials, NOT independent confirmation.
Truth states only generate plant observations and score metrics, never policies.

Primary comparator is direct coupling. Report speed MAE, peak/current breaches,
copper energy, torque/current SD, recovery censoring and host runtime, including
extra tangent propagations. Prespecified practical screen: >=20% lower speed MAE
in BOTH drift/composite, peak no more than+5%, zero numerical/current breaches,
and no more than+10% nominal speed MAE. A pilot cannot establish significance.
If screen fails, record rejection/limitations, don't search the reserved holdout.
If it passes, extend training, freeze selection and independently confirm with
paired seed-cluster uncertainty and multiplicity control before claiming gain.

## Limitations

Fisher information is local, conditional on estimated trajectory. Actual closed
loop has endogenous voltage, correlated errors, drift and mismatch; R is sensor
noise only and F ignores process uncertainty. Excluding highNIS may remove useful
excitation; nuisance projection may remove controller-useful directions. Constant
biases are nuisances in the proxy but the unchanged EKF does not estimate them.
No absolute shaft angle, global error bound, perfectly identified AIR56B2,
switching-level losses/dead-time/ADC aperture or MCU realtime proof is asserted.
No novelty claim: application-oriented identification and EKF adaptation exist;
the specific coupling must still beat strong references and be literature-audited.
