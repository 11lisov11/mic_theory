# Stationary voltage-bias observer: fixed80 diagnostic ablation

## Scope

Added a current-only joint12 EKF: physical/current/flux/speed/load6, motor logs4,
stationary alpha/beta additive-voltage nuisance2. Measurement is current2 ONLY.
Unknown physical bias is not passed to observer/controller. Initial bias mean0,
variance1V^2, Qbias0; captured joint10 state/P/Q/R and PI retained. Third arm
also adds estimated gain*bias to current-projection offset. Same voltage/current
disks, excitation and antiwindup; no new law or deployed firmware.

## Preserved Failed Run And Repair

V1 failed all448 delayed latent-point previews in the new arms: replay's time0
prior remained10D while EKF correction was12D. Failure was recorded, never
discarded or interpreted as safe current limiting. V2 promotes the captured
posterior before constructing the replay ring. No algorithm hyperparameters,
prior, latent points, gates or seeds changed. Regression tests cover ACTUAL
delayed corrections/dropouts; previously all-masked anti-oracle tests missed it.
V1 raw evidence/sources remain frozen. Branch-change fields were unused legacy
placeholders in V1; they do NOT measure stability and are REMOVED in V2.

## Numerical And Baseline Prerequisites

16 old estimated anchors x12directions=192 known-input transition derivatives
checked against the independently implemented motor,200steps peranchor. All
state/derivative checks passed; this is not a feedback-policy derivative proof.
Zero-bias/zero-prior reduction to joint10, Joseph PSD, replay dimensions and
missing-current anti-oracle tests passed. Code and bundle checksums retained.
Baseline fixed80 latent risks/peaks/reference budgets reproduce frozen parent
within relative1e-9/absolute1e-10. No new independent motor seed or holdout opened.

## All Outcomes

16anchors x3arms x(28cubature points+center)=1392 full100ms forecasts. Each arm
has448 latent points plus16zero-bias centers. Below are 4oldanchors percase;
two times perseed are correlated, not independent replications. Risk is squared
speed-estimation error plus squared flux-norm error/.02Wb, not command tracking.

| Case | Arm | Mean assumed-prior risk | Breaches /112 | Worst current A | Mean stator copper J | Failed points |
|---|---|---:|---:|---:|---:|---:|
| nominal | joint10 | 117.5224 | 11 | 1.754999328 | 0.746385 | 0 |
| nominal | bias_observer | 0.3163835 | 0 | 1.310656971 | 0.654014 | 0 |
| nominal | bias_projected | 0.31638306 | 0 | 1.257746548 | 0.653945 | 0 |
| parameter_drift | joint10 | 125.3467 | 15 | 1.853403687 | 0.992293 | 0 |
| parameter_drift | bias_observer | 0.34363514 | 0 | 1.303134951 | 0.903436 | 0 |
| parameter_drift | bias_projected | 0.34363358 | 0 | 1.258510167 | 0.903309 | 0 |
| composite | joint10 | 125.59493 | 15 | 1.826178418 | 0.995047 | 0 |
| composite | bias_observer | 0.32942405 | 0 | 1.308048568 | 0.902986 | 0 |
| composite | bias_projected | 0.32942332 | 0 | 1.261958100 | 0.902897 | 0 |
| slow_composite | joint10 | 38.840291 | 5 | 1.408970189 | 0.952702 | 0 |
| slow_composite | bias_observer | 2.5875908 | 0 | 1.304075464 | 0.885177 | 0 |
| slow_composite | bias_projected | 2.5875758 | 0 | 1.259406512 | 0.885078 | 0 |

## Registered Diagnostic Gates

bias_observer: {'complete': True, 'degraded_risk': True, 'worst_case_risk': True, 'center_regret': True, 'copper': True, 'breaches': True, 'peak': True, 'failures': True, 'reference_budget_equal': True}; diagnostic pass=True.

- nominal: finite risk ratio=0.0026921123286695863; copper ratio=0.8762414823500817; zero-bias center-risk increase=0.0.
- parameter_drift: finite risk ratio=0.0027414772514780467; copper ratio=0.9104529491703872; zero-bias center-risk increase=0.0.
- composite: finite risk ratio=0.0026229088284580905; copper ratio=0.9074812237246501; zero-bias center-risk increase=0.0.
- slow_composite: finite risk ratio=0.06662130271712863; copper ratio=0.9291224472197838; zero-bias center-risk increase=0.0.

bias_projected: {'complete': True, 'degraded_risk': True, 'worst_case_risk': True, 'center_regret': True, 'copper': True, 'breaches': True, 'peak': True, 'failures': True, 'reference_budget_equal': True}; diagnostic pass=True.

- nominal: finite risk ratio=0.00269210863701891; copper ratio=0.8761495129670667; zero-bias center-risk increase=0.0.
- parameter_drift: finite risk ratio=0.002741464843210703; copper ratio=0.9103242996723533; zero-bias center-risk increase=0.0.
- composite: finite risk ratio=0.002622902989484121; copper ratio=0.9073921249564106; zero-bias center-risk increase=0.0.
- slow_composite: finite risk ratio=0.06662091619499452; copper ratio=0.9290185098433256; zero-bias center-risk increase=0.0.


## Interpretation

The observer-only arm isolates removal of bias/parameter confounding; the
bias-aware filter arm isolates accounting for bias in predicted next current.
Do not present the difference as a newly invented control law: adding nuisance
states is the ablation. Future information-seeking policies must beat the
STRONGER bias-aware fixed80 reference, not just an unmodeled-disturbance baseline.

Any large ratio improvement is conditional on a matched CONSTANT-bias model,
assumed covariance, old estimated anchors and zero future random noise. It is
NOT a percentage reduction of actual speed tracking error, motor losses or
hardware efficiency. Stator copper here excludes rotor/core/switching losses.
Centers have exact estimated-model initial truth and zero noise, so their
near-zero regret is a numerical sanity check, not unbiased commissioning proof.

The14D spherical-radial rule uses +/-sqrt14 times covariance-factor columns;
pure voltage supports are +/-3.741657V. Prior1V does NOT mean every trial has
1V error or that an actual inverter has this disturbance. Offset and parameter
directions retained. Cubature is not worst-case or probabilistic safety.1.35A
criterion is alpha-beta research current, not phase RMS/IPM hardware acceptance.
Held reference, omitted pending pre-horizon samples, no future quantization/
noise/drift/processdraws, linear unsaturated averaged-voltage physics. No
mechanical absolute shaft angle is observed. No confirmed novelty/statistical
superiority/MCU timing/hardware authorization.

## Next

Freeze a full-loop implementation with complete12D timestamp priors and current-
only correction. BEFORE fresh common-seed trials register bias0/noisy penalties,
constant and current-dependent voltage distortions, parameter drift, measurement
offset and prior misspecification. Include actual speed ramp and current limits
from startup, not only short futures. Audit nuisance covariance/coverage and
runtime. Compare against strong bias-aware fixed80 and appropriate disturbance
observer baselines. Final holdout stays closed until primary metrics/gates and
selection are frozen; old-grid diagnostic pass is not independent confirmation.

## Reproduce

`python -m tools.study_voltage_bias_observer_v2 --out <FRESH_DIRECTORY> --jobs 8`
`python -m tools.report_voltage_bias_observer <DIRECTORY>`

Raw v2 SHA256: `d7da8bde47ad84fc4fdb4750600cfeee4502fc9f1b8d0a2950122f8804b2d1c9`.
Raw v1 SHA256: `2c71abd7ade1c6ed0a4f1b8f5ca44213e48344e7c52795d3da9da38eba894bcf`.
Host runtime 174.68s; not MCU timing. Final tests in checkpoint.
Protocols: voltage_bias_observer_protocol.md / voltage_bias_observer_v2_protocol.md.
