# Nominal Gaussian parameter-band inclusion audit

nominal untruncated Gaussian marginal bands; descriptive inclusion per seed, correlated times are NOT independent trials

This is NOT a calibrated posterior or a confidence proof; two seed paths, not hundreds of independent time samples.

| Case | Profile | Late leakage inclusion % | Mean absolute log error | Mean log SD | Mean error / SD |
|---|---|---:|---:|---:|---:|
| nominal | none | 50.00 | 0.14311 | 0.05806 | 2.40 |
| nominal | continuous | 90.31 | 0.00355 | 0.00376 | 0.95 |
| nominal | preflux_100ms | 100.00 | 0.01700 | 0.02153 | 0.90 |
| nominal | ramp_100ms | 100.00 | 0.01108 | 0.01498 | 0.79 |
| nominal | late_100ms | 50.00 | 0.02402 | 0.01309 | 1.83 |
| nominal | posterior_100ms | 100.00 | 0.02269 | 0.02149 | 1.16 |
| parameter_drift | none | 50.00 | 0.15754 | 0.04249 | 3.04 |
| parameter_drift | continuous | 100.00 | 0.00403 | 0.00403 | 1.00 |
| parameter_drift | preflux_100ms | 100.00 | 0.00761 | 0.01518 | 0.47 |
| parameter_drift | ramp_100ms | 100.00 | 0.01426 | 0.01494 | 0.82 |
| parameter_drift | late_100ms | 50.00 | 0.01906 | 0.01377 | 1.43 |
| parameter_drift | posterior_100ms | 100.00 | 0.00752 | 0.01526 | 0.50 |
| composite | none | 0.00 | 0.16338 | 0.05175 | 3.21 |
| composite | continuous | 100.00 | 0.00263 | 0.00405 | 0.66 |
| composite | preflux_100ms | 4.38 | 0.07233 | 0.02819 | 2.60 |
| composite | ramp_100ms | 100.00 | 0.01081 | 0.01633 | 0.67 |
| composite | late_100ms | 50.00 | 0.02514 | 0.01401 | 1.79 |
| composite | posterior_100ms | 50.00 | 0.06655 | 0.02862 | 2.36 |
| slow_composite | none | 92.50 | 0.08225 | 0.05133 | 1.60 |
| slow_composite | continuous | 100.00 | 0.00295 | 0.00417 | 0.71 |
| slow_composite | preflux_100ms | 58.75 | 0.04292 | 0.02884 | 1.52 |
| slow_composite | ramp_100ms | 50.00 | 0.04632 | 0.03003 | 1.58 |
| slow_composite | late_100ms | 100.00 | 0.00725 | 0.01201 | 0.59 |
| slow_composite | posterior_100ms | 100.00 | 0.03373 | 0.02935 | 1.18 |

All four parameter/window/per-seed diagnostics in JSON/CSV. Actual parameters enter this audit ONLY.
A small EKF variance need not represent actual data-only identification under mismatch, clipping and correlated residuals.
