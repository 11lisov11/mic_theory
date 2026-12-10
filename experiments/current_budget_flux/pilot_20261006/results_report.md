# Common current-reference budget and flux commissioning

MIXED / NO PRESPECIFIED CONTROL PASS

64 trajectories, 2 paired seeds: training only.
Every baseline/candidate uses1.25A reference limit; actual1.35A is explicitly measured, not assumed enforced.

| Case | Selected slow / strong no-slow | Dense MAE change % | Peak change % | Copper change % | Torque SD change % | Flux peak change % |
|---|---|---:|---:|---:|---:|---:|
| nominal | ramp_100ms_f10_q00001 / ramp_100ms_f0_q00001 | -21.70 | 1.00 | 0.06 | 2.54 | 2.00 |
| parameter_drift | ramp_100ms_f10_q00001 / ramp_100ms_f0_q00001 | -8.92 | 0.64 | 0.05 | 1.65 | 2.73 |
| composite | ramp_100ms_f10_q00001 / ramp_100ms_f0_q00001 | -9.08 | 0.44 | 0.05 | -2.09 | 2.50 |
| slow_composite | ramp_100ms_f40_q00001 / ramp_100ms_f0_q00001 | -3.76 | 1.47 | 0.10 | 1.71 | 0.95 |

Actual1.35A violations across allcells:2; selected-candidate pass:True.
All fixed cells/budgets/censoring/parameter errors are retained. No thresholds weakened, no historical files changed.
Per-case training selections are not a deployed adaptive law. No holdout, statistical, novelty, angle or hardware claim.
