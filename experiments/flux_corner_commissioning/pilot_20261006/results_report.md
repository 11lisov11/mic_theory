# Current-loop corner frequency follow-up

MIXED / NO PRESPECIFIED CONTROL PASS

80 full trajectories, 2 paired seeds; exploratory TRAINING only.
Same 5% flux-reference amplitude/mean/RMS; physical costs and strong no-slow comparisons retained.

| Case | Selected slow / strong no-slow | Dense MAE change % | Peak change % | Copper change % | Torque SD change % | Flux peak change % |
|---|---|---:|---:|---:|---:|---:|
| nominal | none_f10_q00001 / none_f0_q00001 | -22.13 | 2.31 | 0.10 | 2.40 | 1.93 |
| parameter_drift | ramp_100ms_f80_q00001 / none_f0_q00001 | -48.88 | 4.33 | 0.16 | -0.10 | 0.46 |
| composite | none_f10_q00001 / none_f0_q00001 | -19.00 | 1.77 | 0.08 | -2.51 | 2.55 |
| slow_composite | ramp_100ms_f20_q00001 / ramp_100ms_f0_q00001 | -7.30 | 2.68 | 0.06 | -0.30 | 0.24 |

Allcells/parameters/censoring/late sampled speed/actual reference and electrical budgets remain in JSON/CSV.
No historical trial or threshold changed. Per-case best FIXED choices do not constitute a deployed adaptive law.
No untouched holdout, statistical, novelty, absolute shaft-angle or hardware claim.
