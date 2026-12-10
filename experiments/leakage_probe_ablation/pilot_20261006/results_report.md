# Leakage/probe factorial pilot

MIXED / DIAGNOSTIC ONLY

32 trajectories, 2 paired seeds, no statistical confirmation.

| Case | Candidate / reference | MAE change % | Peak change % | Copper change % | Torque SD change % |
|---|---|---:|---:|---:|---:|
| nominal | joint10_none / joint9_none | 10.13 | -0.75 | 0.16 | -0.25 |
| nominal | joint9_d_axis / joint9_none | -3.13 | 1.99 | 0.14 | 1.87 |
| nominal | joint10_d_axis / joint10_none | 0.63 | 2.10 | 0.07 | 1.78 |
| nominal | joint10_d_axis / joint9_d_axis | 14.41 | -0.64 | 0.09 | -0.33 |
| parameter_drift | joint10_none / joint9_none | 4.36 | -0.83 | 0.20 | 2.72 |
| parameter_drift | joint9_d_axis / joint9_none | 100.48 | 3.72 | 0.16 | 15.16 |
| parameter_drift | joint10_d_axis / joint10_none | 0.61 | 2.33 | 0.05 | 0.79 |
| parameter_drift | joint10_d_axis / joint9_d_axis | -47.63 | -2.16 | 0.09 | -10.09 |
| composite | joint10_none / joint9_none | -18.71 | 3.58 | 0.32 | 2.43 |
| composite | joint9_d_axis / joint9_none | 66.42 | 3.26 | 0.15 | 6.94 |
| composite | joint10_d_axis / joint10_none | 5.78 | 1.96 | 0.04 | -1.16 |
| composite | joint10_d_axis / joint9_d_axis | -48.33 | 2.27 | 0.21 | -5.33 |
| slow_composite | joint10_none / joint9_none | 23.52 | -1.09 | 0.31 | -0.56 |
| slow_composite | joint9_d_axis / joint9_none | 57.44 | 1.89 | 0.17 | 10.83 |
| slow_composite | joint10_d_axis / joint10_none | -2.09 | 1.66 | 0.06 | 2.44 |
| slow_composite | joint10_d_axis / joint9_d_axis | -23.19 | -1.32 | 0.20 | -8.09 |

Primary reference for probe usefulness: joint10_none, not the misspecified joint9 probe.
All arms and costs, final parameter-error diagnostics, failures/current breaches and recovery censoring in JSON/CSV.
Extra state is one common leakage scale; true leakage parameters NEVER enter the algorithm.
This stress family fits that leakage representation; generalization to different leakage ratios/nonlinear motors untested.
No holdout, absolute shaft-angle, switching-level, new-law or hardware claim.
