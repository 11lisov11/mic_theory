# Frozen timestamp/current-observer stress protocol

Frozen before examining seeds 78200 through 78211. Pilot seeds 77200 and
77201 may inform candidate design; they are not confirmation evidence.

## Scope

Eight fixed observer/controller combinations, six scenarios, twelve independent
seed clusters: 576 closed-loop trials of 2.5 s at 100 us. All combinations
receive identical exogenous noise, load, parameter and dropout realizations
within a seed/scenario pair. Command voltages and currents differ endogenously.
Rotor speed/flux/load truth is only used by the plant and score computation.
This is an averaged-voltage machine simulation, not switching-level or hardware
validation. Motor parameters come from a simulation prior, not measured identification.

## Candidates and references

The fixed load process-noise density is 0.01; the energy-gated alternative uses
0.0001/0.01, threshold 10 and the existing fixed gate window. Speed bandwidth
is 80. The timestamped observer replays three elapsed predictions at a 0.3 ms
measurement delay. Robust variants use raw NIS > 25 to inflate measurement
covariance. Persistence variants stop downweighting after four consecutive
above-threshold samples; gaps interrupt the sequence. No candidate is tuned on
confirmation seeds. All eight arms are retained, including unfavorable ones.

## Scenarios

- Nominal: +/-5% Rs, Rr, inertia and friction; anisotropic correlated current noise.
- Delay: nominal disturbances and a known three-sample ADC delay.
- Impulses: nominal disturbances plus independent 0.001-probability, 0.5 A SD impulses.
- Parameter drift: Lm reduced 15%, leakage raised 20%, Rs rises another 30%.
- Composite: drift, delay, impulses, 0.5% dropouts and 2 mA quantization.
- Slow composite: composite disturbances with a 3 rad/s target instead of 150 rad/s.

Lm changes are static mismatch, not a nonlinear saturation law. Rs drift occurs
between 0.8 and 2.0 s. This protocol does not cover reversals, field weakening,
regen, loss of phase, zero-speed loaded operation or arbitrary packet reordering.

## Statistics and acceptance

Two prespecified primary comparisons:

1. Aligned fixed vs naive fixed in the delay scenario: speed-tracking MAE after 0.8 s.
2. Robust aligned fixed vs aligned fixed in the impulses scenario: the same metric.

Use paired seed-cluster bootstrap, 10000 resamples, fixed analysis seed 97311.
For these two comparisons report 97.5% two-sided percentile ratio intervals
(a Bonferroni-style screen, not a finite-sample coverage guarantee). A candidate
passes the tracking screen only if its upper bound is below one. Also report
peak-current cost, estimation MAE, steady torque/current SD, and per-scenario
regressions. Do not use the mean across scenarios to hide a failed low-speed case.
All other comparisons are exploratory, pointwise 95% intervals, not claims of
familywise superiority. Failure counts and missing/nonfinite scores must be shown;
failed trials must never be silently removed. The same plant remains in use:
independent implementation is not independent physical validation.

## Reproduction

```powershell
python tools/study_current_observer_stress.py --seeds 12 --seed-offset 78200 --jobs 12 --out experiments/current_observer_stress/confirmation_20261004
```

The run saves source/input SHA256 and checks that they stayed unchanged. Analyzer
and report generation do not alter frozen controller/study sources. The next
protocol must use new seeds rather than reuse this confirmation set for tuning.
