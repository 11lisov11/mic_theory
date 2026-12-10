# Timestamped current-observer confirmation

Trials: 576; independent seed clusters: 12; failures: 0.
Verdict: SCENARIO_SPECIFIC_NOT_UNIVERSAL

## Prespecified Tracking Comparisons

| Scenario | Candidate / baseline | Change | Ratio CI97.5 | Tracking screen | Peak-current change |
|---|---|---:|---|---|---:|
| delay | aligned_fixed / naive_fixed | -41.15% | 0.4115, 0.7628 | True | 5.98% |
| impulses | robust_aligned_fixed / aligned_fixed | -1.83% | 0.9491, 0.9996 | True | 0.01% |

## All Arms

| Scenario | Method | Speed MAE rad/s | Estimation MAE rad/s | Mean trial peak A | Torque SD Nm | Current SD A | Downweighted % | Prediction multiplier |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| nominal | naive_fixed | 1.03272 | 0.95792 | 1.32915 | 0.007156 | 0.013571 | 0.00 | 1.00 |
| nominal | naive_capped | 1.07279 | 0.97552 | 1.56490 | 0.000955 | 0.003064 | 0.00 | 1.00 |
| nominal | aligned_fixed | 1.03272 | 0.95792 | 1.32915 | 0.007156 | 0.013571 | 0.00 | 1.00 |
| nominal | aligned_capped | 1.07279 | 0.97552 | 1.56490 | 0.000955 | 0.003064 | 0.00 | 1.00 |
| nominal | robust_aligned_fixed | 1.03876 | 0.96138 | 1.32092 | 0.007153 | 0.013563 | 0.11 | 1.00 |
| nominal | robust_aligned_capped | 1.15771 | 1.04827 | 1.66803 | 0.000955 | 0.003064 | 0.50 | 1.00 |
| nominal | persistent_aligned_fixed | 1.03424 | 0.95881 | 1.33247 | 0.007153 | 0.013564 | 0.06 | 1.00 |
| nominal | persistent_aligned_capped | 1.07528 | 0.97744 | 1.57166 | 0.000955 | 0.003064 | 0.06 | 1.00 |
| delay | naive_fixed | 1.76847 | 1.71855 | 1.27646 | 0.028966 | 0.062765 | 0.00 | 1.00 |
| delay | naive_capped | 2.01260 | 1.93551 | 1.42585 | 0.023567 | 0.052764 | 0.00 | 1.00 |
| delay | aligned_fixed | 1.04066 | 0.96222 | 1.35285 | 0.007483 | 0.014082 | 0.00 | 4.00 |
| delay | aligned_capped | 1.07924 | 0.97733 | 1.57595 | 0.001055 | 0.002831 | 0.00 | 4.00 |
| delay | robust_aligned_fixed | 1.04470 | 0.96469 | 1.34310 | 0.007481 | 0.014079 | 0.11 | 4.00 |
| delay | robust_aligned_capped | 1.17188 | 1.05818 | 1.63399 | 0.001052 | 0.002821 | 0.52 | 4.00 |
| delay | persistent_aligned_fixed | 1.04239 | 0.96330 | 1.35229 | 0.007482 | 0.014081 | 0.07 | 4.00 |
| delay | persistent_aligned_capped | 1.08205 | 0.97935 | 1.57992 | 0.001055 | 0.002830 | 0.06 | 4.00 |
| impulses | naive_fixed | 1.05806 | 0.98190 | 1.32068 | 0.011465 | 0.021487 | 0.00 | 1.00 |
| impulses | naive_capped | 1.07090 | 0.97963 | 1.51633 | 0.004121 | 0.008495 | 0.00 | 1.00 |
| impulses | aligned_fixed | 1.05806 | 0.98190 | 1.32068 | 0.011465 | 0.021487 | 0.00 | 1.00 |
| impulses | aligned_capped | 1.07090 | 0.97963 | 1.51633 | 0.004121 | 0.008495 | 0.00 | 1.00 |
| impulses | robust_aligned_fixed | 1.03873 | 0.96134 | 1.32086 | 0.007160 | 0.013582 | 0.21 | 1.00 |
| impulses | robust_aligned_capped | 1.15747 | 1.04805 | 1.66753 | 0.000955 | 0.003064 | 0.60 | 1.00 |
| impulses | persistent_aligned_fixed | 1.03422 | 0.95877 | 1.33233 | 0.007160 | 0.013583 | 0.15 | 1.00 |
| impulses | persistent_aligned_capped | 1.07517 | 0.97735 | 1.57189 | 0.000955 | 0.003064 | 0.16 | 1.00 |
| parameter_drift | naive_fixed | 6.26272 | 6.28015 | 1.48384 | 0.066937 | 0.135894 | 0.00 | 1.00 |
| parameter_drift | naive_capped | 6.28466 | 6.25927 | 1.49801 | 0.066647 | 0.135240 | 0.00 | 1.00 |
| parameter_drift | aligned_fixed | 6.26272 | 6.28015 | 1.48384 | 0.066937 | 0.135894 | 0.00 | 1.00 |
| parameter_drift | aligned_capped | 6.28466 | 6.25927 | 1.49801 | 0.066647 | 0.135240 | 0.00 | 1.00 |
| parameter_drift | robust_aligned_fixed | 5.66305 | 5.63580 | 1.48473 | 0.066626 | 0.130913 | 42.55 | 1.00 |
| parameter_drift | robust_aligned_capped | 5.66089 | 5.60337 | 1.50315 | 0.066593 | 0.130641 | 44.33 | 1.00 |
| parameter_drift | persistent_aligned_fixed | 6.19103 | 6.20788 | 1.48574 | 0.066403 | 0.134933 | 12.74 | 1.00 |
| parameter_drift | persistent_aligned_capped | 6.21029 | 6.18439 | 1.49998 | 0.066276 | 0.134631 | 12.79 | 1.00 |
| composite | naive_fixed | 5.02273 | 5.06729 | 1.51277 | 0.081436 | 0.186072 | 0.00 | 1.00 |
| composite | naive_capped | 5.01802 | 5.02849 | 1.51163 | 0.081388 | 0.186292 | 0.00 | 1.00 |
| composite | aligned_fixed | 6.47904 | 6.48583 | 1.48871 | 0.071393 | 0.141368 | 0.00 | 3.98 |
| composite | aligned_capped | 6.50420 | 6.47713 | 1.51300 | 0.071655 | 0.141804 | 0.00 | 3.98 |
| composite | robust_aligned_fixed | 5.79478 | 5.76990 | 1.48587 | 0.070891 | 0.139257 | 43.11 | 3.98 |
| composite | robust_aligned_capped | 5.79549 | 5.73556 | 1.50770 | 0.070797 | 0.139186 | 44.82 | 3.98 |
| composite | persistent_aligned_fixed | 6.40610 | 6.41210 | 1.49280 | 0.070522 | 0.139791 | 13.03 | 3.98 |
| composite | persistent_aligned_capped | 6.41867 | 6.39049 | 1.51386 | 0.070625 | 0.140219 | 12.97 | 3.98 |
| slow_composite | naive_fixed | 5.70315 | 5.60576 | 1.43543 | 0.016214 | 0.030196 | 0.00 | 1.00 |
| slow_composite | naive_capped | 5.03914 | 4.90452 | 1.49156 | 0.011113 | 0.021929 | 0.00 | 1.00 |
| slow_composite | aligned_fixed | 5.79074 | 5.66595 | 1.52549 | 0.023529 | 0.045093 | 0.00 | 3.98 |
| slow_composite | aligned_capped | 5.00747 | 4.91154 | 1.60641 | 0.016742 | 0.032672 | 0.00 | 3.98 |
| slow_composite | robust_aligned_fixed | 5.52963 | 5.37234 | 1.49044 | 0.021740 | 0.041310 | 4.94 | 3.98 |
| slow_composite | robust_aligned_capped | 4.66837 | 4.53534 | 1.74734 | 0.014022 | 0.027788 | 3.58 | 3.98 |
| slow_composite | persistent_aligned_fixed | 5.77628 | 5.65059 | 1.51880 | 0.021711 | 0.041268 | 2.18 | 3.98 |
| slow_composite | persistent_aligned_capped | 4.81869 | 4.71530 | 1.61630 | 0.014137 | 0.027960 | 1.69 | 3.98 |

12 seed clusters, not 576 independent observations; two prespecified tracking comparisons with 97.5% percentile intervals; other comparisons exploratory pointwise 95%; bootstrap intervals are approximate, no universal-control or novelty certificate

Mean trial peak is not a current guarantee. Torque/current SD are not THD or switching losses.
Prediction multiplier counts extra EKF predictions, not MCU latency or exact FLOPs.
Slow-composite target is 3 rad/s; other cases target 150 rad/s. No aggregate hides this difference.
Scientific novelty and hardware readiness are not established.

## Provenance

{
  "results_sha256": "8457ec34d43454b5fb0e60739363c3ea80ab9e135852cf634468505ecae3dffb",
  "frozen_source_and_input_match": true,
  "changed_paths": []
}
