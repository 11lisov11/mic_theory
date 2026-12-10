# Finite-prior noise/class bank

DIAGNOSTIC_ONLY_NOT_CLOSED_LOOP

14400 windows; 115200 decisions; 100 independent seed clusters; no failures.
Training-selected reference: fixed_r0_s15.

## Prespecified Comparisons

| Scope | Candidate / baseline | Risks | Difference CI97.5 | Screen |
|---|---|---|---|---|
| full balanced grid; training-selected fixed model | noise_bank / fixed_r0_s15 | 0.22828 / 0.23340 | -0.00806, -0.00239 | True |
| model-bias windows only | noise_bank / bank_no_bias | 0.21800 / 0.66900 | -0.49175, -0.40967 | True |

## All Methods

| Method | Risk | Accepted % | Accepted error % | False load/Rs/joint on bias % | Bias detected % | Confident wrong % |
|---|---:|---:|---:|---:|---:|---:|
| fixed_r0_s1 | 0.27140 | 59.11 | 18.24 | 4.12 | 58.00 | 1.80 |
| fixed_r0_s15 | 0.23340 | 55.76 | 10.12 | 2.62 | 51.88 | 0.28 |
| fixed_r6_s1 | 0.33714 | 63.46 | 30.09 | 2.17 | 48.42 | 11.88 |
| fixed_r6_s15 | 0.26540 | 55.09 | 15.57 | 1.54 | 43.50 | 2.15 |
| noise_bank | 0.22828 | 55.64 | 9.14 | 2.21 | 51.38 | 0.06 |
| bank_no_bias | 0.29990 | 54.94 | 21.78 | 42.04 | 0.00 | 3.67 |
| projected_iid | 0.39611 | 44.06 | 39.12 | 26.21 | 0.00 | 2.88 |
| always_reject | 0.40000 | 0.00 | undefined | 0.00 | 0.00 | not applicable |

## Every Scenario

| Scenario | Method | Risk | Accepted % | Accepted error % |
|---|---|---:|---:|---:|
| w3_n16_rho0_scale1 | fixed_r0_s1 | 0.31867 | 21.17 | 1.57 |
| w3_n16_rho0_scale1.5 | fixed_r0_s1 | 0.35767 | 28.50 | 25.15 |
| w3_n16_rho0.3_scale1 | fixed_r0_s1 | 0.32233 | 22.33 | 5.22 |
| w3_n16_rho0.3_scale1.5 | fixed_r0_s1 | 0.35900 | 33.17 | 27.64 |
| w3_n16_rho0.6_scale1 | fixed_r0_s1 | 0.33100 | 26.00 | 13.46 |
| w3_n16_rho0.6_scale1.5 | fixed_r0_s1 | 0.37900 | 44.00 | 35.23 |
| w3_n128_rho0_scale1 | fixed_r0_s1 | 0.09433 | 95.17 | 7.88 |
| w3_n128_rho0_scale1.5 | fixed_r0_s1 | 0.20900 | 87.33 | 18.13 |
| w3_n128_rho0.3_scale1 | fixed_r0_s1 | 0.11733 | 92.33 | 9.39 |
| w3_n128_rho0.3_scale1.5 | fixed_r0_s1 | 0.24100 | 86.83 | 21.69 |
| w3_n128_rho0.6_scale1 | fixed_r0_s1 | 0.17000 | 89.17 | 14.21 |
| w3_n128_rho0.6_scale1.5 | fixed_r0_s1 | 0.31067 | 87.33 | 29.77 |
| w150_n16_rho0_scale1 | fixed_r0_s1 | 0.32067 | 22.33 | 4.48 |
| w150_n16_rho0_scale1.5 | fixed_r0_s1 | 0.35600 | 30.17 | 25.41 |
| w150_n16_rho0.3_scale1 | fixed_r0_s1 | 0.32200 | 23.67 | 7.04 |
| w150_n16_rho0.3_scale1.5 | fixed_r0_s1 | 0.36133 | 32.17 | 27.98 |
| w150_n16_rho0.6_scale1 | fixed_r0_s1 | 0.32500 | 25.83 | 10.97 |
| w150_n16_rho0.6_scale1.5 | fixed_r0_s1 | 0.38167 | 40.00 | 35.42 |
| w150_n128_rho0_scale1 | fixed_r0_s1 | 0.11700 | 92.00 | 9.24 |
| w150_n128_rho0_scale1.5 | fixed_r0_s1 | 0.22667 | 87.50 | 20.19 |
| w150_n128_rho0.3_scale1 | fixed_r0_s1 | 0.13100 | 90.17 | 10.17 |
| w150_n128_rho0.3_scale1.5 | fixed_r0_s1 | 0.25900 | 85.67 | 23.54 |
| w150_n128_rho0.6_scale1 | fixed_r0_s1 | 0.17167 | 89.17 | 14.39 |
| w150_n128_rho0.6_scale1.5 | fixed_r0_s1 | 0.33167 | 86.67 | 32.12 |
| w3_n16_rho0_scale1 | fixed_r0_s15 | 0.32200 | 19.50 | 0.00 |
| w3_n16_rho0_scale1.5 | fixed_r0_s15 | 0.32133 | 20.50 | 1.63 |
| w3_n16_rho0.3_scale1 | fixed_r0_s15 | 0.32133 | 19.67 | 0.00 |
| w3_n16_rho0.3_scale1.5 | fixed_r0_s15 | 0.32133 | 20.50 | 1.63 |
| w3_n16_rho0.6_scale1 | fixed_r0_s15 | 0.32133 | 19.67 | 0.00 |
| w3_n16_rho0.6_scale1.5 | fixed_r0_s15 | 0.32500 | 20.83 | 4.00 |
| w3_n128_rho0_scale1 | fixed_r0_s15 | 0.10400 | 94.83 | 8.79 |
| w3_n128_rho0_scale1.5 | fixed_r0_s15 | 0.11667 | 91.67 | 9.09 |
| w3_n128_rho0.3_scale1 | fixed_r0_s15 | 0.11100 | 92.67 | 8.81 |
| w3_n128_rho0.3_scale1.5 | fixed_r0_s15 | 0.14633 | 90.50 | 11.97 |
| w3_n128_rho0.6_scale1 | fixed_r0_s15 | 0.14600 | 90.17 | 11.83 |
| w3_n128_rho0.6_scale1.5 | fixed_r0_s15 | 0.22267 | 88.50 | 19.96 |
| w150_n16_rho0_scale1 | fixed_r0_s15 | 0.32200 | 20.33 | 1.64 |
| w150_n16_rho0_scale1.5 | fixed_r0_s15 | 0.32400 | 21.50 | 4.65 |
| w150_n16_rho0.3_scale1 | fixed_r0_s15 | 0.32233 | 21.50 | 3.88 |
| w150_n16_rho0.3_scale1.5 | fixed_r0_s15 | 0.32200 | 22.00 | 4.55 |
| w150_n16_rho0.6_scale1 | fixed_r0_s15 | 0.32267 | 21.83 | 4.58 |
| w150_n16_rho0.6_scale1.5 | fixed_r0_s15 | 0.32433 | 23.50 | 7.80 |
| w150_n128_rho0_scale1 | fixed_r0_s15 | 0.12300 | 92.17 | 9.95 |
| w150_n128_rho0_scale1.5 | fixed_r0_s15 | 0.13567 | 90.67 | 10.85 |
| w150_n128_rho0.3_scale1 | fixed_r0_s15 | 0.13433 | 91.00 | 10.81 |
| w150_n128_rho0.3_scale1.5 | fixed_r0_s15 | 0.14633 | 88.83 | 11.44 |
| w150_n128_rho0.6_scale1 | fixed_r0_s15 | 0.14667 | 89.17 | 11.59 |
| w150_n128_rho0.6_scale1.5 | fixed_r0_s15 | 0.19933 | 86.83 | 16.89 |
| w3_n16_rho0_scale1 | fixed_r6_s1 | 0.39733 | 32.33 | 39.18 |
| w3_n16_rho0_scale1.5 | fixed_r6_s1 | 0.60867 | 67.83 | 70.76 |
| w3_n16_rho0.3_scale1 | fixed_r6_s1 | 0.33367 | 22.00 | 9.85 |
| w3_n16_rho0.3_scale1.5 | fixed_r6_s1 | 0.49833 | 50.00 | 59.67 |
| w3_n16_rho0.6_scale1 | fixed_r6_s1 | 0.32067 | 19.83 | 0.00 |
| w3_n16_rho0.6_scale1.5 | fixed_r6_s1 | 0.34700 | 24.50 | 18.37 |
| w3_n128_rho0_scale1 | fixed_r6_s1 | 0.27933 | 92.67 | 26.98 |
| w3_n128_rho0_scale1.5 | fixed_r6_s1 | 0.38667 | 97.50 | 38.63 |
| w3_n128_rho0.3_scale1 | fixed_r6_s1 | 0.14200 | 89.50 | 11.17 |
| w3_n128_rho0.3_scale1.5 | fixed_r6_s1 | 0.35333 | 95.83 | 35.13 |
| w3_n128_rho0.6_scale1 | fixed_r6_s1 | 0.13267 | 91.83 | 10.89 |
| w3_n128_rho0.6_scale1.5 | fixed_r6_s1 | 0.22667 | 80.00 | 18.33 |
| w150_n16_rho0_scale1 | fixed_r6_s1 | 0.39533 | 32.83 | 38.58 |
| w150_n16_rho0_scale1.5 | fixed_r6_s1 | 0.61833 | 70.00 | 71.19 |
| w150_n16_rho0.3_scale1 | fixed_r6_s1 | 0.33233 | 22.33 | 9.70 |
| w150_n16_rho0.3_scale1.5 | fixed_r6_s1 | 0.50500 | 51.67 | 60.32 |
| w150_n16_rho0.6_scale1 | fixed_r6_s1 | 0.32133 | 21.33 | 3.12 |
| w150_n16_rho0.6_scale1.5 | fixed_r6_s1 | 0.35233 | 27.33 | 22.56 |
| w150_n128_rho0_scale1 | fixed_r6_s1 | 0.28600 | 88.50 | 27.12 |
| w150_n128_rho0_scale1.5 | fixed_r6_s1 | 0.36867 | 94.50 | 36.68 |
| w150_n128_rho0.3_scale1 | fixed_r6_s1 | 0.15567 | 87.33 | 12.02 |
| w150_n128_rho0.3_scale1.5 | fixed_r6_s1 | 0.35433 | 94.33 | 35.16 |
| w150_n128_rho0.6_scale1 | fixed_r6_s1 | 0.14567 | 88.17 | 11.15 |
| w150_n128_rho0.6_scale1.5 | fixed_r6_s1 | 0.23000 | 80.83 | 18.97 |
| w3_n16_rho0_scale1 | fixed_r6_s15 | 0.32533 | 19.50 | 1.71 |
| w3_n16_rho0_scale1.5 | fixed_r6_s15 | 0.41933 | 35.17 | 45.50 |
| w3_n16_rho0.3_scale1 | fixed_r6_s15 | 0.32333 | 19.17 | 0.00 |
| w3_n16_rho0.3_scale1.5 | fixed_r6_s15 | 0.33533 | 21.17 | 9.45 |
| w3_n16_rho0.6_scale1 | fixed_r6_s15 | 0.32333 | 19.17 | 0.00 |
| w3_n16_rho0.6_scale1.5 | fixed_r6_s15 | 0.32333 | 19.17 | 0.00 |
| w3_n128_rho0_scale1 | fixed_r6_s15 | 0.13900 | 90.67 | 11.21 |
| w3_n128_rho0_scale1.5 | fixed_r6_s15 | 0.33167 | 90.83 | 32.48 |
| w3_n128_rho0.3_scale1 | fixed_r6_s15 | 0.14300 | 91.33 | 11.86 |
| w3_n128_rho0.3_scale1.5 | fixed_r6_s15 | 0.17900 | 82.33 | 13.16 |
| w3_n128_rho0.6_scale1 | fixed_r6_s15 | 0.14567 | 89.00 | 11.42 |
| w3_n128_rho0.6_scale1.5 | fixed_r6_s15 | 0.17467 | 87.17 | 14.15 |
| w150_n16_rho0_scale1 | fixed_r6_s15 | 0.32333 | 20.00 | 1.67 |
| w150_n16_rho0_scale1.5 | fixed_r6_s15 | 0.41533 | 35.33 | 44.34 |
| w150_n16_rho0.3_scale1 | fixed_r6_s15 | 0.32133 | 19.67 | 0.00 |
| w150_n16_rho0.3_scale1.5 | fixed_r6_s15 | 0.33367 | 22.00 | 9.85 |
| w150_n16_rho0.6_scale1 | fixed_r6_s15 | 0.32333 | 20.00 | 1.67 |
| w150_n16_rho0.6_scale1.5 | fixed_r6_s15 | 0.32267 | 20.17 | 1.65 |
| w150_n128_rho0_scale1 | fixed_r6_s15 | 0.15267 | 87.67 | 11.79 |
| w150_n128_rho0_scale1.5 | fixed_r6_s15 | 0.33867 | 89.50 | 33.15 |
| w150_n128_rho0.3_scale1 | fixed_r6_s15 | 0.15300 | 87.17 | 11.66 |
| w150_n128_rho0.3_scale1.5 | fixed_r6_s15 | 0.19300 | 82.17 | 14.81 |
| w150_n128_rho0.6_scale1 | fixed_r6_s15 | 0.15533 | 87.00 | 11.88 |
| w150_n128_rho0.6_scale1.5 | fixed_r6_s15 | 0.17433 | 86.83 | 14.01 |
| w3_n16_rho0_scale1 | noise_bank | 0.31867 | 21.17 | 1.57 |
| w3_n16_rho0_scale1.5 | noise_bank | 0.32067 | 20.67 | 1.61 |
| w3_n16_rho0.3_scale1 | noise_bank | 0.31933 | 20.17 | 0.00 |
| w3_n16_rho0.3_scale1.5 | noise_bank | 0.32067 | 20.67 | 1.61 |
| w3_n16_rho0.6_scale1 | noise_bank | 0.32067 | 19.83 | 0.00 |
| w3_n16_rho0.6_scale1.5 | noise_bank | 0.32133 | 19.67 | 0.00 |
| w3_n128_rho0_scale1 | noise_bank | 0.09433 | 95.17 | 7.88 |
| w3_n128_rho0_scale1.5 | noise_bank | 0.11667 | 91.67 | 9.09 |
| w3_n128_rho0.3_scale1 | noise_bank | 0.11800 | 93.00 | 9.68 |
| w3_n128_rho0.3_scale1.5 | noise_bank | 0.14300 | 90.50 | 11.60 |
| w3_n128_rho0.6_scale1 | noise_bank | 0.13267 | 91.83 | 10.89 |
| w3_n128_rho0.6_scale1.5 | noise_bank | 0.17467 | 87.17 | 14.15 |
| w150_n16_rho0_scale1 | noise_bank | 0.32000 | 21.67 | 3.08 |
| w150_n16_rho0_scale1.5 | noise_bank | 0.32267 | 21.83 | 4.58 |
| w150_n16_rho0.3_scale1 | noise_bank | 0.32133 | 21.33 | 3.12 |
| w150_n16_rho0.3_scale1.5 | noise_bank | 0.32133 | 21.33 | 3.12 |
| w150_n16_rho0.6_scale1 | noise_bank | 0.32067 | 21.50 | 3.10 |
| w150_n16_rho0.6_scale1.5 | noise_bank | 0.32333 | 20.83 | 3.20 |
| w150_n128_rho0_scale1 | noise_bank | 0.11700 | 92.00 | 9.24 |
| w150_n128_rho0_scale1.5 | noise_bank | 0.13567 | 90.67 | 10.85 |
| w150_n128_rho0.3_scale1 | noise_bank | 0.13133 | 88.83 | 9.76 |
| w150_n128_rho0.3_scale1.5 | noise_bank | 0.14467 | 88.83 | 11.26 |
| w150_n128_rho0.6_scale1 | noise_bank | 0.14567 | 88.17 | 11.15 |
| w150_n128_rho0.6_scale1.5 | noise_bank | 0.17433 | 86.83 | 14.01 |
| w3_n16_rho0_scale1 | bank_no_bias | 0.33267 | 16.83 | 0.00 |
| w3_n16_rho0_scale1.5 | bank_no_bias | 0.33633 | 17.17 | 2.91 |
| w3_n16_rho0.3_scale1 | bank_no_bias | 0.33333 | 16.67 | 0.00 |
| w3_n16_rho0.3_scale1.5 | bank_no_bias | 0.33400 | 17.33 | 1.92 |
| w3_n16_rho0.6_scale1 | bank_no_bias | 0.33367 | 17.00 | 0.98 |
| w3_n16_rho0.6_scale1.5 | bank_no_bias | 0.33700 | 17.83 | 4.67 |
| w3_n128_rho0_scale1 | bank_no_bias | 0.23300 | 96.33 | 22.66 |
| w3_n128_rho0_scale1.5 | bank_no_bias | 0.25200 | 95.33 | 24.48 |
| w3_n128_rho0.3_scale1 | bank_no_bias | 0.24333 | 93.33 | 23.21 |
| w3_n128_rho0.3_scale1.5 | bank_no_bias | 0.26300 | 93.00 | 25.27 |
| w3_n128_rho0.6_scale1 | bank_no_bias | 0.25933 | 94.33 | 25.09 |
| w3_n128_rho0.6_scale1.5 | bank_no_bias | 0.27500 | 92.50 | 26.49 |
| w150_n16_rho0_scale1 | bank_no_bias | 0.33333 | 16.67 | 0.00 |
| w150_n16_rho0_scale1.5 | bank_no_bias | 0.33333 | 16.67 | 0.00 |
| w150_n16_rho0.3_scale1 | bank_no_bias | 0.33333 | 16.67 | 0.00 |
| w150_n16_rho0.3_scale1.5 | bank_no_bias | 0.33333 | 16.67 | 0.00 |
| w150_n16_rho0.6_scale1 | bank_no_bias | 0.33367 | 17.00 | 0.98 |
| w150_n16_rho0.6_scale1.5 | bank_no_bias | 0.33533 | 17.00 | 1.96 |
| w150_n128_rho0_scale1 | bank_no_bias | 0.26267 | 93.50 | 25.31 |
| w150_n128_rho0_scale1.5 | bank_no_bias | 0.27067 | 92.33 | 25.99 |
| w150_n128_rho0.3_scale1 | bank_no_bias | 0.27300 | 91.33 | 26.09 |
| w150_n128_rho0.3_scale1.5 | bank_no_bias | 0.28300 | 90.50 | 27.07 |
| w150_n128_rho0.6_scale1 | bank_no_bias | 0.27800 | 91.33 | 26.64 |
| w150_n128_rho0.6_scale1.5 | bank_no_bias | 0.29533 | 91.17 | 28.52 |
| w3_n16_rho0_scale1 | projected_iid | 0.33333 | 16.67 | 0.00 |
| w3_n16_rho0_scale1.5 | projected_iid | 0.38433 | 25.17 | 33.77 |
| w3_n16_rho0.3_scale1 | projected_iid | 0.33333 | 16.67 | 0.00 |
| w3_n16_rho0.3_scale1.5 | projected_iid | 0.34533 | 18.67 | 10.71 |
| w3_n16_rho0.6_scale1 | projected_iid | 0.33333 | 16.67 | 0.00 |
| w3_n16_rho0.6_scale1.5 | projected_iid | 0.33467 | 18.00 | 3.70 |
| w3_n128_rho0_scale1 | projected_iid | 0.35400 | 63.17 | 32.72 |
| w3_n128_rho0_scale1.5 | projected_iid | 0.45067 | 64.83 | 47.81 |
| w3_n128_rho0.3_scale1 | projected_iid | 0.38800 | 62.17 | 38.07 |
| w3_n128_rho0.3_scale1.5 | projected_iid | 0.48767 | 70.17 | 52.49 |
| w3_n128_rho0.6_scale1 | projected_iid | 0.44400 | 67.33 | 46.53 |
| w3_n128_rho0.6_scale1.5 | projected_iid | 0.52400 | 74.00 | 56.76 |
| w150_n16_rho0_scale1 | projected_iid | 0.33333 | 16.67 | 0.00 |
| w150_n16_rho0_scale1.5 | projected_iid | 0.39533 | 27.00 | 38.27 |
| w150_n16_rho0.3_scale1 | projected_iid | 0.33333 | 16.67 | 0.00 |
| w150_n16_rho0.3_scale1.5 | projected_iid | 0.35833 | 20.83 | 20.00 |
| w150_n16_rho0.6_scale1 | projected_iid | 0.33333 | 16.67 | 0.00 |
| w150_n16_rho0.6_scale1.5 | projected_iid | 0.34533 | 18.67 | 10.71 |
| w150_n128_rho0_scale1 | projected_iid | 0.34700 | 71.17 | 32.55 |
| w150_n128_rho0_scale1.5 | projected_iid | 0.45667 | 66.67 | 48.50 |
| w150_n128_rho0.3_scale1 | projected_iid | 0.39133 | 68.83 | 38.74 |
| w150_n128_rho0.3_scale1.5 | projected_iid | 0.50667 | 72.50 | 54.71 |
| w150_n128_rho0.6_scale1 | projected_iid | 0.45733 | 72.33 | 47.93 |
| w150_n128_rho0.6_scale1.5 | projected_iid | 0.53600 | 76.00 | 57.89 |
| w3_n16_rho0_scale1 | always_reject | 0.40000 | 0.00 | undefined |
| w3_n16_rho0_scale1.5 | always_reject | 0.40000 | 0.00 | undefined |
| w3_n16_rho0.3_scale1 | always_reject | 0.40000 | 0.00 | undefined |
| w3_n16_rho0.3_scale1.5 | always_reject | 0.40000 | 0.00 | undefined |
| w3_n16_rho0.6_scale1 | always_reject | 0.40000 | 0.00 | undefined |
| w3_n16_rho0.6_scale1.5 | always_reject | 0.40000 | 0.00 | undefined |
| w3_n128_rho0_scale1 | always_reject | 0.40000 | 0.00 | undefined |
| w3_n128_rho0_scale1.5 | always_reject | 0.40000 | 0.00 | undefined |
| w3_n128_rho0.3_scale1 | always_reject | 0.40000 | 0.00 | undefined |
| w3_n128_rho0.3_scale1.5 | always_reject | 0.40000 | 0.00 | undefined |
| w3_n128_rho0.6_scale1 | always_reject | 0.40000 | 0.00 | undefined |
| w3_n128_rho0.6_scale1.5 | always_reject | 0.40000 | 0.00 | undefined |
| w150_n16_rho0_scale1 | always_reject | 0.40000 | 0.00 | undefined |
| w150_n16_rho0_scale1.5 | always_reject | 0.40000 | 0.00 | undefined |
| w150_n16_rho0.3_scale1 | always_reject | 0.40000 | 0.00 | undefined |
| w150_n16_rho0.3_scale1.5 | always_reject | 0.40000 | 0.00 | undefined |
| w150_n16_rho0.6_scale1 | always_reject | 0.40000 | 0.00 | undefined |
| w150_n16_rho0.6_scale1.5 | always_reject | 0.40000 | 0.00 | undefined |
| w150_n128_rho0_scale1 | always_reject | 0.40000 | 0.00 | undefined |
| w150_n128_rho0_scale1.5 | always_reject | 0.40000 | 0.00 | undefined |
| w150_n128_rho0.3_scale1 | always_reject | 0.40000 | 0.00 | undefined |
| w150_n128_rho0.3_scale1.5 | always_reject | 0.40000 | 0.00 | undefined |
| w150_n128_rho0.6_scale1 | always_reject | 0.40000 | 0.00 | undefined |
| w150_n128_rho0.6_scale1.5 | always_reject | 0.40000 | 0.00 | undefined |

seed-cluster bootstrap; primary CI97.5 for two screens; others exploratory CI95; no all-regime/novelty guarantee

No direct comparison with historical five-class risks: labels, priors and test distributions differ.
The model-bias hypothesis only represents Rr/Lm changes, not arbitrary unseen faults. Priors match generator scales; anchors are synthetic.
Diagnostic risk is not efficiency, tracking accuracy or hardware acceptance. Bias diagnosis is not authorization to adapt.

## Provenance

{
  "results_sha256": "52abf8a5a97321a0a02bcc5470ad274651ccba6f0f81d30853d964626f588874",
  "source_input_match": true,
  "changed_paths": [],
  "training_match": true
}
