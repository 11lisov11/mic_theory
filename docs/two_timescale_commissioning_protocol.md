# Frozen exploratory protocol: fast leakage and slow flux excitation

Date2026-10-06. Previous commissioning/Rs-grid/coverage evidence is unchanged.
H: fast voltage words mainly identify leakage; small slower flux-reference
excitation may separate rotor-time-constant/magnetizing directions from speed/load
and make ACTUAL sensorless control better. This is a hypothesis, NOT a new-law,
observability, novelty or guaranteed improvement assertion.

## Factorial and physical budgets

Direct joint10 current-only EKF/FOC. Fast factor:none or the frozen100ms4V d-axis
burst250--350ms. Slow factor:0,2,5,10Hz sinusoidal flux-reference deviation, amplitude
5% of.35Wb, enabled300--1300ms. Exactly one second/integer cycles gives zero mean
and equal reference norm budget for ALL nonzero frequencies:
(.05*.35)^2/2=.000153125Wb2s. This reference budget is NOT actual flux equality,
electrical energyJ, switching loss or a torque-equivalence proof. Record actual
current/torque/copper/flux peaks, commanded budgets and failure tails. Both inputs
are turned off by1.3s; no parameter means/covariance/Q/gains are frozen.

Use two common logRs variance rates1e-5 and1e-1 on EVERY fast/slow combination.
These bracket the previous training-grid winners; middle rates are not claimed
exhausted for modulated operation. Same four-parameter priors/densities otherwise,
loadQ.01, clipped logbounds+/-.7, robust timestamp replay, .6Nm/2.8A/325V/Ts100us.
The ordinary250ms torque-enable schedule is unchanged. All policies know only
current-derived estimates, present command/reference and time, no true angle,
speed, actual motor, future measurement or fault/scenario label.

128full2.5s trajectories:2fast x4slow x2RsQ x4cases x2FRESH seeds104200--104201.
Seed-field search found104200--104209 unconsumed;104202--104209 later training,
NOT confirmation.110200--110219 remains locked/unopened. Same frozen independent
plant, F2 sample128 prior, exogenous loads/noise/delay/dropout/quantization/Rs stress.

## Strong references and screening

Retain EVERY cell, compare fast/slow factorial at common RsQ first. Primary
strong no-slow reference is best TRAINING-selected no-modulation fast/Q cell,
subject to completion/no-current-breach and mean peak<=+5% original unprobedQ1e-5.
Best slow cell gets the same peak/current/completion criterion and RsQ access.
Per-case selection is exploratory training, not scenario knowledge in a deployed
controller. A best fixed modulation is not an adaptive/new policy by itself.

Useful CONTROL screen in BOTH drift/composite:>=20% dense speed-MAE reduction
vs strong no-slow; late sampled speedMAE<=+5%,mean current peak<=+5%,steady
torqueSD<=+10%,copper energy<=+1%,actual rotor-flux peak<=+5%; no numerical/current
breaches/clipping; all selected trajectories complete. Nominal denseMAE<=+10%.
Also report slow3rad/s errors and recovery censoring, final Rs/Rr/Lm/leakage errors,
identification time, actual flux peaks, reference mean/RMS and host CPU time.
Identification or covariance improvement alone is NOT a control win. If useful,
extend training/freeze selection before an untouched statistical confirmation.
No final-test tuning, amplitude expansion or selective seed exclusion.

## Four-parameter information audit

Record LIVE causal reconstructed voltages and estimated state10 anchors at
250,350,800,1300,1700ms,40ms histories each. Internal EKF delay replay must NEVER
add a duplicate live interval. Post-step sample masks include only readings
actually received and rawNIS<=25; dropouts/outliers/unavailable delayed tail add
no optimistic information. Anchor is the estimate available then, not replaced
with future corrected/true state. This audit does NOT steer the fixed policies.

Use analytic currents/tangents for state6/logRs,Rr,Lm,leakage/inputbias2/offset2,
data-only flat-nuisance projection, four log scales.2; identity parameter prior
only AFTER projecting six initial states/two voltage biases/two current offsets.
Compare weakest information eigenvalue, four-target posterior trace and declared
rank tolerance. Extra information about leakage must not be falsely reported as
separation of Rr/Lm/speed. Local noisy-voltage-conditioned information is NOT
calibrated posterior coverage, global identifiability or absolute shaft angle.

## Limitations

Linear averaged-voltage/common-leakage family, single fitted motor prior. Fast
probe admission forecast holds PRESENT flux target over20ms, not the upcoming
sinusoidal variation; slow excitation is small but point forecasts aren't a
safety proof. Exogenous voltage/current errors and correlated reconstructed
inputs can miscalibrate local information. No validated thermal model, nonlinear
saturation/separate leakage ratio/multimotor/gate-level PWM/ADC/dead-time/MCU
realtime/hardware or novelty claim. Power hardware must not be operated.
