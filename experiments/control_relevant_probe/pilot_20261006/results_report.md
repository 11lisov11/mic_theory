# Control-relevant probe selection pilot

NO PRACTICAL GAIN UNDER PRESPECIFIED SCREEN

48 trajectories, 2 paired seeds: exploratory, NOT confirmed.
Direct joint parameter EKF/FOC and training-selected fixed probes are the strong references.

| Case | Adaptive reference | Speed MAE change % | Peak change % | Copper change % | Torque SD change % |
|---|---|---:|---:|---:|---:|
| nominal | no_probe | -22.95 | 4.28 | 0.30 | 218.23 |
| parameter_drift | no_probe | 325.26 | 5.30 | 0.30 | 220.02 |
| composite | no_probe | 297.83 | 4.23 | 0.30 | 179.31 |
| slow_composite | no_probe | 155.44 | 8.78 | 0.34 | 135.43 |
| nominal | paired | -3.50 | 1.01 | 0.07 | 12.98 |
| parameter_drift | d_axis | 53.70 | 1.81 | 0.13 | 168.98 |
| composite | d_axis | 56.96 | 1.46 | 0.13 | 145.67 |
| slow_composite | d_axis | 27.20 | 5.72 | 0.13 | 114.73 |

Realized probe-budget admissibility (per-seed energy within1%, no clipping):
```json
[
  {
    "case": "nominal",
    "reference": "paired",
    "positive_reference_energy": true,
    "unclipped": true,
    "paired_energy_ratios": [
      1.0,
      1.0
    ],
    "equal_budget_admissible": true
  },
  {
    "case": "parameter_drift",
    "reference": "d_axis",
    "positive_reference_energy": true,
    "unclipped": true,
    "paired_energy_ratios": [
      1.0,
      1.0
    ],
    "equal_budget_admissible": true
  },
  {
    "case": "composite",
    "reference": "d_axis",
    "positive_reference_energy": true,
    "unclipped": true,
    "paired_energy_ratios": [
      1.0,
      1.0
    ],
    "equal_budget_admissible": true
  },
  {
    "case": "slow_composite",
    "reference": "d_axis",
    "positive_reference_energy": true,
    "unclipped": true,
    "paired_energy_ratios": [
      1.0,
      1.0
    ],
    "equal_budget_admissible": true
  }
]
```

All arms, failures/current breaches, recovery censoring, physical costs, word counts and runtimes are in JSON/CSV.
Voltage norm-squared timeV2s is NOT electrical energyJ. Forecast constraints are not actual safety proof.
Best fixed selection is on these training seeds; no held-out seeds opened and no significance assertion.
Averaged-voltage study: NOT gate-level coded PWM, absolute shaft-angle proof or hardware readiness.
