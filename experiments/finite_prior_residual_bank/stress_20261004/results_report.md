# Frozen prior/noise stress results

57600 windows; 172800 decisions; 100 paired seed clusters; zero failures.
Reference: training-selected fixed_r0_s15, unchanged from the original confirmation.
Five prespecified screens; paired bootstrap CI99, 10000 resamples, seed 97314.

| Scope | Fixed risk | Bank risk | Relative reduction % | Difference CI99 |
|---|---:|---:|---:|---|
| whole stress grid | 0.295028 | 0.275236 | 6.708 | [-0.024000, -0.015729] |
| anchor_sd_x2 | 0.294653 | 0.289347 | 1.801 | [-0.008875, -0.001708] |
| class_sd_x2 | 0.249292 | 0.242542 | 2.708 | [-0.011000, -0.002806] |
| bias_sd_x2 | 0.247000 | 0.241181 | 2.356 | [-0.008445, -0.003236] |
| noise_r08_sx15 | 0.389167 | 0.327875 | 15.749 | [-0.076083, -0.047083] |

All five upper interval endpoints are negative. This concerns diagnostic cost, not motor performance.

| Regime / method | Accepted % | Error among accepted % | Confident wrong % |
|---|---:|---:|---:|
| anchor_sd_x2 / selected_fixed | 54.271 | 20.589 | 1.174 |
| anchor_sd_x2 / noise_bank | 53.514 | 19.323 | 0.722 |
| class_sd_x2 / selected_fixed | 58.354 | 14.174 | 1.368 |
| class_sd_x2 / noise_bank | 57.681 | 12.702 | 0.979 |
| bias_sd_x2 / selected_fixed | 58.319 | 13.765 | 0.403 |
| bias_sd_x2 / noise_bank | 57.986 | 12.611 | 0.118 |
| noise_r08_sx15 / selected_fixed | 60.521 | 38.210 | 9.354 |
| noise_r08_sx15 / noise_bank | 51.833 | 26.085 | 2.625 |

## Per-scenario regressions (22 of 96)

These are descriptive, not separately confirmed inferential endpoints.

- anchor_sd_x2_w3_n16_rho0_scale1.5: bank minus fixed risk +0.000667.
- anchor_sd_x2_w3_n16_rho0.3_scale1: bank minus fixed risk +0.002000.
- anchor_sd_x2_w3_n16_rho0.3_scale1.5: bank minus fixed risk +0.006333.
- anchor_sd_x2_w3_n128_rho0_scale1: bank minus fixed risk +0.020333.
- anchor_sd_x2_w3_n128_rho0.3_scale1: bank minus fixed risk +0.005333.
- anchor_sd_x2_w150_n16_rho0_scale1: bank minus fixed risk +0.003333.
- anchor_sd_x2_w150_n16_rho0_scale1.5: bank minus fixed risk +0.001000.
- anchor_sd_x2_w150_n128_rho0.3_scale1: bank minus fixed risk +0.004667.
- class_sd_x2_w3_n16_rho0_scale1: bank minus fixed risk +0.001333.
- class_sd_x2_w3_n16_rho0_scale1.5: bank minus fixed risk +0.001667.
- class_sd_x2_w3_n16_rho0.3_scale1.5: bank minus fixed risk +0.000333.
- class_sd_x2_w3_n128_rho0_scale1: bank minus fixed risk +0.004000.
- class_sd_x2_w3_n128_rho0.3_scale1: bank minus fixed risk +0.011667.
- class_sd_x2_w3_n128_rho0.3_scale1.5: bank minus fixed risk +0.003667.
- class_sd_x2_w150_n16_rho0_scale1.5: bank minus fixed risk +0.000667.
- bias_sd_x2_w3_n16_rho0_scale1.5: bank minus fixed risk +0.000667.
- bias_sd_x2_w3_n16_rho0.3_scale1.5: bank minus fixed risk +0.003333.
- bias_sd_x2_w3_n128_rho0.3_scale1: bank minus fixed risk +0.003000.
- bias_sd_x2_w150_n16_rho0_scale1: bank minus fixed risk +0.002333.
- bias_sd_x2_w150_n16_rho0_scale1.5: bank minus fixed risk +0.001333.
- bias_sd_x2_w150_n16_rho0.3_scale1: bank minus fixed risk +0.001000.
- bias_sd_x2_w150_n128_rho0.3_scale1: bank minus fixed risk +0.010333.

## Limits

The four mismatch types are separate, not concurrent. Nominal-rho case rows in the rho=0.8 regime duplicate identical data; cluster inference does not treat those rows as independent trials.
Noise-bank acceptance under unknown strong noise is 51.833%, but accepted error remains 26.085%. It is not safe to authorize unrestricted online adaptation from this classifier.
Synthetic anchors, constant voltage history, ideal magnetic physics and exclusive six causes remain. No saturation, converter nonidealities, physical efficiency or MCU deadlines were tested.
The fixed reference was selected on the original training distribution, not optimized for each stress regime. No stress-specific best-fixed superiority is asserted.
Source, input, frozen training and raw-result hashes verified by this report builder. No hardware commands or true-angle feedback were used.
