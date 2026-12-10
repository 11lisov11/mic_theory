# Frozen finite-prior stress protocol

Written after the original 83200--83299 confirmation, before any stress data.
No tuning or bank extension is allowed. New seeds 85200--85299 are independent
of training 82200--82219 and the original confirmation. The original training
selection fixed_r0_s15 remains the strong reference; it is not reselected.

Four generator-only changes, applied separately to the original 24 scenarios:

- anchor_sd_x2: double five initial-state nuisance deviations.
- class_sd_x2: double load, Rs and impulse amplitudes.
- bias_sd_x2: double relative Rr/Lm deviations on model-bias windows.
- noise_r08_sx15: true temporal correlation 0.8 for all windows; original
  noise SD scales 1/1.5 multiplied by 1.5. Duplicate nominal rho scenarios are
  retained for balanced accounting, not independent evidence.

Each method sees exactly the same measured window and nominal anchor. Prior
scales, reject cost 0.4, hypotheses and bank noise components remain frozen.
Methods: training-selected fixed, noise_bank, always_reject. Six mutually
exclusive causes remain equally frequent; simultaneous model bias plus load
is not represented and is not tested here.

57600 windows, 172800 decisions, 100 independent seed clusters. Five primary
screens compare bank vs selected fixed: whole grid and each stress regime.
Paired bootstrap seed 97314, 10000 resamples, two-sided 99% difference intervals
(Bonferroni five-screen nominal family level 95%, percentile approximation).
Positive screen requires upper endpoint < 0. No failures may be excluded.
Risk, accepted coverage/error and confident errors must accompany every result.
An overall result does not establish benefit under each mismatch individually.

This remains ideal-model, constant-voltage diagnostic simulation with synthetic
anchors. No new control law, motor-efficiency claim, firmware or hardware test.
