# Causal information-projected coupling pilot

REJECTED BY PRESPECIFIED PILOT SCREEN

40 trials, 2 paired seeds; exploratory ONLY.
Direct joint-EKF parameter coupling is the primary reference, not a fixed-model straw man.

| Case | Arm vs direct | MAE change % | Peak change % | Copper change % | Torque SD change % | Runtime ratio |
|---|---|---:|---:|---:|---:|---:|
| nominal | joint_only | -75.98 | 52.82 | 0.34 | 35.78 | 1.00 |
| nominal | diagonal | -25.15 | 2.87 | -0.52 | 4.72 | 1.02 |
| nominal | projected_bias | -7.08 | -0.04 | -0.00 | 9.24 | 1.62 |
| nominal | projected_known | -6.27 | -0.02 | -0.08 | 8.49 | 1.62 |
| parameter_drift | joint_only | -29.86 | 46.69 | -8.61 | 0.59 | 0.98 |
| parameter_drift | diagonal | -0.10 | 0.08 | 0.15 | -0.30 | 0.95 |
| parameter_drift | projected_bias | -8.14 | 0.72 | -1.83 | -7.78 | 1.54 |
| parameter_drift | projected_known | 3.60 | 1.00 | -0.85 | -9.36 | 1.53 |
| composite | joint_only | 0.63 | 52.44 | -8.86 | 11.02 | 0.99 |
| composite | diagonal | -5.93 | 0.44 | -0.09 | -0.69 | 1.01 |
| composite | projected_bias | -6.53 | 3.14 | -2.10 | 10.64 | 1.26 |
| composite | projected_known | -9.70 | 2.80 | -1.13 | 10.36 | 1.22 |
| slow_composite | joint_only | -25.74 | 25.71 | -8.20 | -18.84 | 1.00 |
| slow_composite | diagonal | -2.44 | 0.18 | -0.14 | -1.68 | 0.99 |
| slow_composite | projected_bias | -2.70 | 3.59 | -7.51 | 2.71 | 1.18 |
| slow_composite | projected_known | 1.03 | 1.09 | -3.61 | -0.33 | 1.18 |

Pilot screen: >=20% MAE reduction in BOTH drift/composite, peak<=+5%, no failures/current breaches,
nominal MAE<=+10%. No confirmation seeds opened; two seeds cannot establish significance.

Local information reduction is not control gain or calibrated global uncertainty.
Averaged linear plant, fitted F2 prior, fixed leakage assumptions, no switching-level or hardware validation.
JSON retains individual seed ratios, censoring, failures, information counts and causal-window diagnostics.
Raw/source/analyzer SHA256 provenance is stored in analysis.json.
