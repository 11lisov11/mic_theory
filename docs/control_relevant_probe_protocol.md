# Frozen exploratory protocol: control-relevant selection of equal-energy probes

Date2026-10-06. No hardware or firmware actions. Prior directional-coupling
pilot98200--98201 failed its practical screen; preserve its frozen evidence.
New isolated input selection keeps the strong direct joint-EKF/FOC reference.
No absolute shaft angle is observable in this ideal symmetric motor model.
This track targets current-derived parameter/flux/speed control, not shaft angle.

## Hypothesis

H: at a common additional voltage-probe budget, choosing a four-chip word by
nuisance-projected, controller-weighted parameter information improves ACTUAL
speed control versus a strong training-selected fixed word. Local covariance
reduction alone is not success. Neither novelty nor improvement is assumed.

Library: d-axis alternating,+q/-q alternating,paired-axis,+d/+q/-d/-q cyclic.
Four4V vectors at100us, exactly zero alpha-beta sum and equal vector energy per
complete block. Basis is ESTIMATED rotor-flux phase, frozen within each400us
word and refreshed between words, not the unobservable mechanical shaft angle.
Start after the common250ms preflux. Re-select every20ms (200 live intervals).

At selection, forecast the nominal useful voltage with a plain FOC clone and
estimated state9, same direct estimated parameters, constant present speed
reference/load over20ms and estimated converter drop. No future measurements
or truth. Add each candidate word to this baseline-voltage forecast, propagate
full estimated states and exact RK4 current tangents at100us. Conditional
information removes six initial states/two current offsets/two constant input
biases; target parameter scale.2, prior applied only AFTER nuisance projection.
Score tr[G(I+F)^-1 G^T], where G is a cloned plain FOC voltage sensitivity.
Choose the lowest score among feasible candidates, deterministic insertion-order
tie break. If none feasible, use no probe for that epoch. Estimator/direct
parameter coupling, loadQ and all prior process settings are unchanged.

Predicted feasibility: peak current<=2.6A; absolute mean incremental torque
<=.005Nm; RMS incremental torque<=.03Nm; reconstructed voltage norm<=.95Vdc/sqrt3.
These constraints are LOCAL FORECASTS, NOT physical guarantees. Ordinary FOC
feedback is not reoptimized for each future candidate; conditional tangents
treat forecast voltage as a known input. Actual FOC may cancel part of a probe.
Runtime voltage clipping is retained and explicitly recorded. It can destroy
zero-mean/equal-budget properties; never silently discard clipped trials.

## Pilot, seeds, references and decision criteria

JSON seed-field search found100200--100209/110200--110219 unconsumed.
Reserve pilot100200--100201, future training100202--100209, untouched holdout
110200--110219. This runner forbids opening holdout. Old97200/99200 stay locked.
48full2.5s trials:2seeds x4common cases x6arms: no_probe,d_axis,q_axis,paired,
cyclic,adaptive. Same frozen plant/loads/noise/delay/dropouts/quantization, common
torque.6Nm/current2.8A/Vdc325V/Ts100us/bandwidth80. Strong no-probe baseline is
joint current-only parameter EKF directly coupled to FOC, NOT a fixed model.
Fixed probes obey the SAME forecast feasibility thresholds; their forecast
needs only full-state propagation, not information tangents. Report CPU cost.

For each declared case the pilot best fixed word is selected by lowest mean
speed MAE among fully completed/no-current-breach fixed arms, with mean peak
<=+5% no_probe. This deliberately strong per-case reference is exploratory
training selection, not online knowledge of the scenario or held-out evidence.
If no fixed word is eligible, no equal-budget comparison is admissible there.
Different feedback trajectories may have different forecast rejections; report
REALIZED probe energies. An equal-budget gain claim requires energy difference
<=1% versus its fixed reference and zero clipped steps. Report costs even for
inadmissible comparisons; voltage energyV2s is NOT electrical energyJ.

Practical pilot screen: >=20% MAE reduction versus best fixed in BOTH drift and
composite; nominal<=+10% no_probe; actual mean peak<=+5% no_probe; torqueSD<=+10%
no_probe; copper energy<=+1% no_probe; all adaptive trials complete/no2.8A breaches;
equal-realized-budget contract passes. This is a screen, not significance proof.
Also report slow3rad/s errors and recovery censoring, every arm and failure tail.
If successful, extend training/freeze manifest before independent confirmation.
Do not tune on holdout, tune amplitudes retrospectively or select only winning
seeds. Pilot source/input hashes are frozen before runs; no historic overwrites.

## Scope limitations

Averaged voltage injection, NOT gate-level coded PWM: no switching/no-shoot-
through, ADC aperture/deadtime/THD/bearing-current or real MCU timing evidence.
Ideal linear induction family and fitted F2 sample128; not unique AIR56B2 passport
parameters. Information assumes sensor R only; endogenous voltage, process
noise, drift and model mismatch may invalidate its calibration. Forecasts do
not include a distribution of latent load/flux states. Future biases are nuisance
columns, not new physical measured channels. No neural network or angle oracle.
No new-law or publication novelty claim; investigate literature only if actual
control benefit against the strong adaptive/fixed references survives confirmation.
