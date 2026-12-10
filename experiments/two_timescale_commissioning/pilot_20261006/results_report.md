# Two-timescale commissioning factorial

MIXED / NO PRESPECIFIED CONTROL PASS

128 trajectories, 2 paired seeds: TRAINING, not confirmed.
Equal 5% reference amplitude/RMS/mean for nonzero frequencies; this is not equality of actual electrical energy.

| Case | Selected slow / strong no-slow | Dense MAE change % | Peak change % | Copper change % | Torque SD change % | Flux peak change % |
|---|---|---:|---:|---:|---:|---:|
| nominal | none_f10_q00001 / none_f0_q00001 | -6.53 | 1.04 | 0.10 | -1.80 | 1.22 |
| parameter_drift | none_f10_q00001 / none_f0_q00001 | -11.60 | 0.70 | 0.09 | 2.54 | 2.86 |
| composite | none_f10_q00001 / none_f0_q00001 | -19.90 | 0.79 | 0.09 | 7.40 | 2.94 |
| slow_composite | ramp_100ms_f10_q00001 / ramp_100ms_f0_q00001 | -4.86 | -0.07 | 0.12 | -2.18 | 0.38 |

All fast/slow/Q cells, common-grid contrasts, final parameter errors, late sampled MAE, budgets and censoring are retained in JSON/CSV.
Per-case training winners do NOT form an operational adaptive policy. No holdout or novelty claim.
No true angle/speed/physical flux enters the controller; actual flux is measured only in the evaluation closure.
Local four-target information is a separate audit, not a control-gain or posterior-calibration theorem.
