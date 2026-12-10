# Residual-cause classifier: confirmation

DIAGNOSTIC_ONLY_NOT_CLOSED_LOOP

8000 windows, 48000 decisions, 100 independent seed clusters. No failed windows.

## Primary Risk Checks

| Scope | Candidate / baseline | Risks | Difference CI97.5 | Pass |
|---|---|---|---|---|
| matched motor, correlated noise, 12.8 ms, two anchor speeds | ar1_bayes / ar1_bic_glrt | 0.3084 / 0.4206 | -0.1324, -0.0922 | True |
| full balanced grid | ar1_bayes_guard / ar1_bayes | 0.3974 / 0.3974 | 0.0000, 0.0000 | False |

## Full Grid

| Method | Risk | Accepted % | Accepted error % | Brier | Confident wrong % | Guarded % |
|---|---:|---:|---:|---:|---:|---:|
| iid_bayes | 0.3499 | 45.98 | 29.09 | 0.6070 | 1.41 | 0.00 |
| ar1_bayes | 0.3974 | 40.40 | 39.36 | 0.7220 | 6.45 | 0.00 |
| ar1_bic_glrt | 0.5506 | 77.55 | 59.41 | 0.9741 | 17.40 | 0.00 |
| ar1_bayes_guard | 0.3974 | 40.40 | 39.36 | 0.7220 | 6.45 | 0.00 |
| always_reject | 0.4000 | 0.00 | undefined | not applicable | not applicable | 0.00 |
| always_nominal | 0.8000 | 100.00 | 80.00 | not applicable | not applicable | 0.00 |

## Exploratory Risk Differences

| Scope | Candidate / baseline | Risks | Difference CI95 |
|---|---|---|---|
| Full grid | ar1_bayes / iid_bayes | 0.3974 / 0.3499 | 0.0339, 0.0609 |
| Full grid | iid_bayes / always_reject | 0.3499 / 0.4000 | -0.0615, -0.0386 |
| Full grid | ar1_bayes / always_reject | 0.3974 / 0.4000 | -0.0169, 0.0114 |
| exploratory matched motor, correlated noise, 12.8 ms | ar1_bayes / iid_bayes | 0.3084 / 0.3776 | -0.0938, -0.0450 |

## Every Scenario

| Scenario | Method | Risk | Accepted % | Accepted error % |
|---|---|---:|---:|---:|
| w3_n16_rho0_mismatch0 | iid_bayes | 0.3216 | 19.60 | 0.00 |
| w3_n16_rho0_mismatch1 | iid_bayes | 0.3216 | 19.60 | 0.00 |
| w3_n16_rho0.6_mismatch0 | iid_bayes | 0.3216 | 19.60 | 0.00 |
| w3_n16_rho0.6_mismatch1 | iid_bayes | 0.3216 | 19.60 | 0.00 |
| w3_n128_rho0_mismatch0 | iid_bayes | 0.2832 | 65.20 | 22.09 |
| w3_n128_rho0_mismatch1 | iid_bayes | 0.5088 | 77.80 | 53.98 |
| w3_n128_rho0.6_mismatch0 | iid_bayes | 0.3740 | 68.00 | 36.18 |
| w3_n128_rho0.6_mismatch1 | iid_bayes | 0.5044 | 77.40 | 53.49 |
| w150_n16_rho0_mismatch0 | iid_bayes | 0.3208 | 19.80 | 0.00 |
| w150_n16_rho0_mismatch1 | iid_bayes | 0.3216 | 19.60 | 0.00 |
| w150_n16_rho0.6_mismatch0 | iid_bayes | 0.3208 | 19.80 | 0.00 |
| w150_n16_rho0.6_mismatch1 | iid_bayes | 0.3208 | 19.80 | 0.00 |
| w150_n128_rho0_mismatch0 | iid_bayes | 0.2620 | 76.00 | 21.84 |
| w150_n128_rho0_mismatch1 | iid_bayes | 0.3256 | 69.60 | 29.31 |
| w150_n128_rho0.6_mismatch0 | iid_bayes | 0.3812 | 71.20 | 37.36 |
| w150_n128_rho0.6_mismatch1 | iid_bayes | 0.3880 | 73.00 | 38.36 |
| w3_n16_rho0_mismatch0 | ar1_bayes | 0.3836 | 30.60 | 34.64 |
| w3_n16_rho0_mismatch1 | ar1_bayes | 0.3860 | 31.00 | 35.48 |
| w3_n16_rho0.6_mismatch0 | ar1_bayes | 0.3200 | 20.00 | 0.00 |
| w3_n16_rho0.6_mismatch1 | ar1_bayes | 0.3200 | 20.00 | 0.00 |
| w3_n128_rho0_mismatch0 | ar1_bayes | 0.5664 | 72.40 | 62.98 |
| w3_n128_rho0_mismatch1 | ar1_bayes | 0.5400 | 67.00 | 60.90 |
| w3_n128_rho0.6_mismatch0 | ar1_bayes | 0.3028 | 32.80 | 10.37 |
| w3_n128_rho0.6_mismatch1 | ar1_bayes | 0.3504 | 37.40 | 26.74 |
| w150_n16_rho0_mismatch0 | ar1_bayes | 0.3872 | 31.20 | 35.90 |
| w150_n16_rho0_mismatch1 | ar1_bayes | 0.3872 | 31.20 | 35.90 |
| w150_n16_rho0.6_mismatch0 | ar1_bayes | 0.3200 | 20.00 | 0.00 |
| w150_n16_rho0.6_mismatch1 | ar1_bayes | 0.3200 | 20.00 | 0.00 |
| w150_n128_rho0_mismatch0 | ar1_bayes | 0.5692 | 75.20 | 62.50 |
| w150_n128_rho0_mismatch1 | ar1_bayes | 0.5712 | 75.20 | 62.77 |
| w150_n128_rho0.6_mismatch0 | ar1_bayes | 0.3140 | 40.00 | 18.50 |
| w150_n128_rho0.6_mismatch1 | ar1_bayes | 0.3204 | 42.40 | 21.23 |
| w3_n16_rho0_mismatch0 | ar1_bic_glrt | 0.6232 | 71.20 | 71.35 |
| w3_n16_rho0_mismatch1 | ar1_bic_glrt | 0.6240 | 73.00 | 70.68 |
| w3_n16_rho0.6_mismatch0 | ar1_bic_glrt | 0.4204 | 53.40 | 43.82 |
| w3_n16_rho0.6_mismatch1 | ar1_bic_glrt | 0.4444 | 57.40 | 47.74 |
| w3_n128_rho0_mismatch0 | ar1_bic_glrt | 0.7004 | 95.40 | 71.49 |
| w3_n128_rho0_mismatch1 | ar1_bic_glrt | 0.6756 | 92.60 | 69.76 |
| w3_n128_rho0.6_mismatch0 | ar1_bic_glrt | 0.4340 | 93.00 | 43.66 |
| w3_n128_rho0.6_mismatch1 | ar1_bic_glrt | 0.4980 | 81.00 | 52.10 |
| w150_n16_rho0_mismatch0 | ar1_bic_glrt | 0.6484 | 76.40 | 72.51 |
| w150_n16_rho0_mismatch1 | ar1_bic_glrt | 0.6104 | 70.40 | 69.89 |
| w150_n16_rho0.6_mismatch0 | ar1_bic_glrt | 0.4484 | 59.40 | 48.15 |
| w150_n16_rho0.6_mismatch1 | ar1_bic_glrt | 0.4532 | 58.20 | 49.14 |
| w150_n128_rho0_mismatch0 | ar1_bic_glrt | 0.7024 | 93.40 | 72.38 |
| w150_n128_rho0_mismatch1 | ar1_bic_glrt | 0.6908 | 92.80 | 71.34 |
| w150_n128_rho0.6_mismatch0 | ar1_bic_glrt | 0.4072 | 86.20 | 40.84 |
| w150_n128_rho0.6_mismatch1 | ar1_bic_glrt | 0.4280 | 87.00 | 43.22 |
| w3_n16_rho0_mismatch0 | ar1_bayes_guard | 0.3836 | 30.60 | 34.64 |
| w3_n16_rho0_mismatch1 | ar1_bayes_guard | 0.3860 | 31.00 | 35.48 |
| w3_n16_rho0.6_mismatch0 | ar1_bayes_guard | 0.3200 | 20.00 | 0.00 |
| w3_n16_rho0.6_mismatch1 | ar1_bayes_guard | 0.3200 | 20.00 | 0.00 |
| w3_n128_rho0_mismatch0 | ar1_bayes_guard | 0.5664 | 72.40 | 62.98 |
| w3_n128_rho0_mismatch1 | ar1_bayes_guard | 0.5400 | 67.00 | 60.90 |
| w3_n128_rho0.6_mismatch0 | ar1_bayes_guard | 0.3028 | 32.80 | 10.37 |
| w3_n128_rho0.6_mismatch1 | ar1_bayes_guard | 0.3504 | 37.40 | 26.74 |
| w150_n16_rho0_mismatch0 | ar1_bayes_guard | 0.3872 | 31.20 | 35.90 |
| w150_n16_rho0_mismatch1 | ar1_bayes_guard | 0.3872 | 31.20 | 35.90 |
| w150_n16_rho0.6_mismatch0 | ar1_bayes_guard | 0.3200 | 20.00 | 0.00 |
| w150_n16_rho0.6_mismatch1 | ar1_bayes_guard | 0.3200 | 20.00 | 0.00 |
| w150_n128_rho0_mismatch0 | ar1_bayes_guard | 0.5692 | 75.20 | 62.50 |
| w150_n128_rho0_mismatch1 | ar1_bayes_guard | 0.5712 | 75.20 | 62.77 |
| w150_n128_rho0.6_mismatch0 | ar1_bayes_guard | 0.3140 | 40.00 | 18.50 |
| w150_n128_rho0.6_mismatch1 | ar1_bayes_guard | 0.3204 | 42.40 | 21.23 |
| w3_n16_rho0_mismatch0 | always_reject | 0.4000 | 0.00 | undefined |
| w3_n16_rho0_mismatch1 | always_reject | 0.4000 | 0.00 | undefined |
| w3_n16_rho0.6_mismatch0 | always_reject | 0.4000 | 0.00 | undefined |
| w3_n16_rho0.6_mismatch1 | always_reject | 0.4000 | 0.00 | undefined |
| w3_n128_rho0_mismatch0 | always_reject | 0.4000 | 0.00 | undefined |
| w3_n128_rho0_mismatch1 | always_reject | 0.4000 | 0.00 | undefined |
| w3_n128_rho0.6_mismatch0 | always_reject | 0.4000 | 0.00 | undefined |
| w3_n128_rho0.6_mismatch1 | always_reject | 0.4000 | 0.00 | undefined |
| w150_n16_rho0_mismatch0 | always_reject | 0.4000 | 0.00 | undefined |
| w150_n16_rho0_mismatch1 | always_reject | 0.4000 | 0.00 | undefined |
| w150_n16_rho0.6_mismatch0 | always_reject | 0.4000 | 0.00 | undefined |
| w150_n16_rho0.6_mismatch1 | always_reject | 0.4000 | 0.00 | undefined |
| w150_n128_rho0_mismatch0 | always_reject | 0.4000 | 0.00 | undefined |
| w150_n128_rho0_mismatch1 | always_reject | 0.4000 | 0.00 | undefined |
| w150_n128_rho0.6_mismatch0 | always_reject | 0.4000 | 0.00 | undefined |
| w150_n128_rho0.6_mismatch1 | always_reject | 0.4000 | 0.00 | undefined |
| w3_n16_rho0_mismatch0 | always_nominal | 0.8000 | 100.00 | 80.00 |
| w3_n16_rho0_mismatch1 | always_nominal | 0.8000 | 100.00 | 80.00 |
| w3_n16_rho0.6_mismatch0 | always_nominal | 0.8000 | 100.00 | 80.00 |
| w3_n16_rho0.6_mismatch1 | always_nominal | 0.8000 | 100.00 | 80.00 |
| w3_n128_rho0_mismatch0 | always_nominal | 0.8000 | 100.00 | 80.00 |
| w3_n128_rho0_mismatch1 | always_nominal | 0.8000 | 100.00 | 80.00 |
| w3_n128_rho0.6_mismatch0 | always_nominal | 0.8000 | 100.00 | 80.00 |
| w3_n128_rho0.6_mismatch1 | always_nominal | 0.8000 | 100.00 | 80.00 |
| w150_n16_rho0_mismatch0 | always_nominal | 0.8000 | 100.00 | 80.00 |
| w150_n16_rho0_mismatch1 | always_nominal | 0.8000 | 100.00 | 80.00 |
| w150_n16_rho0.6_mismatch0 | always_nominal | 0.8000 | 100.00 | 80.00 |
| w150_n16_rho0.6_mismatch1 | always_nominal | 0.8000 | 100.00 | 80.00 |
| w150_n128_rho0_mismatch0 | always_nominal | 0.8000 | 100.00 | 80.00 |
| w150_n128_rho0_mismatch1 | always_nominal | 0.8000 | 100.00 | 80.00 |
| w150_n128_rho0.6_mismatch0 | always_nominal | 0.8000 | 100.00 | 80.00 |
| w150_n128_rho0.6_mismatch1 | always_nominal | 0.8000 | 100.00 | 80.00 |

two prespecified risk screens CI97.5; other comparisons exploratory; cluster bootstrap approximate

Wrong decisions cost 1, rejection 0.4; this is not physical damage or efficiency. Always rejecting is a strong fixed safety reference, not successful classification.
Matched priors do not establish calibration under nonlinear model mismatch. BIC posterior-like scores are not Bayesian probabilities.
Known constant voltage windows and synthetic anchor estimates are used, not a running closed-loop drive. No novelty, speed-tracking or hardware claim follows.

## Provenance

{
  "results_sha256": "fcb74cd54209c50d96df787c4ebdb216010140c3f0cadb69fc628c2b0effaf12",
  "source_input_match": true,
  "changed_paths": []
}
