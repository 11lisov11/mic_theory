# Finite leakage commissioning pilot

MIXED / NO PRESPECIFIED IDENTIFICATION-COST PASS

48 trajectories, 2 paired seeds; NOT confirmed.
Identification/cost screening is distinct from a useful new control law.

| Case | Profile | Final leakage error % | Late sampled MAE rad/s | Input norm budget V2s |
|---|---|---:|---:|---:|
| nominal | none | 14.661 | 2.2707 | 0.000 |
| nominal | continuous | 0.287 | 2.2295 | 36.000 |
| nominal | preflux_100ms | 1.734 | 2.2081 | 1.600 |
| nominal | ramp_100ms | 1.121 | 2.2259 | 1.600 |
| nominal | late_100ms | 2.415 | 2.2279 | 1.600 |
| nominal | posterior_100ms | 2.307 | 2.2031 | 1.600 |
| parameter_drift | none | 13.337 | 0.7622 | 0.000 |
| parameter_drift | continuous | 0.374 | 0.9969 | 36.000 |
| parameter_drift | preflux_100ms | 0.617 | 0.9244 | 1.600 |
| parameter_drift | ramp_100ms | 1.271 | 0.9575 | 1.600 |
| parameter_drift | late_100ms | 1.972 | 1.0071 | 1.600 |
| parameter_drift | posterior_100ms | 0.606 | 0.9177 | 1.600 |
| composite | none | 14.015 | 1.0303 | 0.000 |
| composite | continuous | 0.207 | 0.9356 | 36.000 |
| composite | preflux_100ms | 6.937 | 1.0272 | 1.600 |
| composite | ramp_100ms | 0.972 | 0.9428 | 1.600 |
| composite | late_100ms | 2.518 | 0.9657 | 1.600 |
| composite | posterior_100ms | 6.442 | 1.0072 | 1.600 |
| slow_composite | none | 6.361 | 2.5479 | 0.000 |
| slow_composite | continuous | 0.267 | 2.5937 | 36.000 |
| slow_composite | preflux_100ms | 3.903 | 2.6315 | 1.600 |
| slow_composite | ramp_100ms | 4.117 | 2.5514 | 1.600 |
| slow_composite | late_100ms | 0.690 | 2.5887 | 1.600 |
| slow_composite | posterior_100ms | 3.027 | 2.6317 | 1.600 |

Prespecified method screens:
```json
[
  {
    "method": "preflux_100ms",
    "identification_cost_pass": false,
    "control_gain_pass": false
  },
  {
    "method": "ramp_100ms",
    "identification_cost_pass": false,
    "control_gain_pass": false
  },
  {
    "method": "late_100ms",
    "identification_cost_pass": false,
    "control_gain_pass": false
  },
  {
    "method": "posterior_100ms",
    "identification_cost_pass": false,
    "control_gain_pass": false
  }
]
```

Full costs, dense MAE, censoring, sampled identification times and equal-budget fixed comparisons are in JSON/CSV.
No parameter/covariance/Q was frozen. Posterior trigger is a heuristic, not calibrated identifiability.
Input norm budget V2s is not electrical energyJ. All policies remain current/command-voltage only.
Two-seed pilot, no holdout/novelty/absolute-angle/hardware claim.
