# Research checkpoint: current-only closed speed loop

## Completed

- Added a six-state current/voltage-only induction EKF with analytic RK4
  transition Jacobian and Joseph covariance update.
- Added an averaged-voltage FOC driven entirely by estimated state.
- Tested estimated-load feedforward, fixed-Q grid, coherence and energy
  innovation gates, plus a bounded energy gate.
- First frozen test: 960 trials, seeds 74200--74219, six scenarios.
- Joint training: 504 trials, seeds 75200--75203, Q and speed-bandwidth grid.
- Independent confirmation: 480 trials, seeds 76200--76219, four settings.
- 33 focused regression/unit tests pass across old and new research tracks.
- Source/input/selection hashes and complete paired results are saved.
- Generated and visually reviewed monochrome aggregate/trace figures.
- No hardware commands, firmware changes or mains-power operations.

## Result

Bounded energy adaptation versus the trained fixed Q=0.01 / 80 rad/s
baseline: tracking error -4.21%, speed estimation error -6.27%, steady
torque SD -76.44%, steady current SD -70.47%, mean trial peak current +10.83%.
Tracking ratio CI95 0.9273--0.9893; per-comparison five-metric CI99
0.9175--0.9989. These are seed-cluster bootstrap results, not a universal
stability, efficiency or novelty proof. Temporal coherence did not win.

Read `docs/current_only_speed_loop_research.md` and
`experiments/current_only_speed_loop/bandwidth_confirmation/results_report.md`
before further work. Preserve both held-out sets; do not tune on them.

## Next isolated hypothesis

Distinguish physical load transients from current-sensor impulses and
parameter bias before increasing load covariance. Test a causal gate using
the *predicted sensitivity directions* of load torque versus stator
resistance, conditioned on an excitation/identifiability statistic.
Do not use actual load, true flux/angle/speed, or oracle anomaly labels.
Compare against the trained fixed arm and energy gate from this checkpoint,
plus established adaptive/fading observer implementations. Tune on new
training motors and test on an entirely new cohort.

Required extensions: inductance mismatch, within-run resistance drift,
saturation, ADC delay/quantization/outliers, longer signed-load profiles,
and inverter gate-level physics. Validate plant and current/voltage
normalization before drawing hardware or efficiency conclusions.

The motor model remains a fitted AIR56B2 simulation prior, not identified
motor hardware. Absolute shaft angle is not observable in this symmetric
linear plant and must not be claimed recovered.
