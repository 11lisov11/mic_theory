# Frozen current-only AIR56B2 speed-loop results

960 trials; 20 seed clusters; 6 scenarios; no failed trials.

## Aggregate Means

| Method | Speed MAE (rad/s) | Estimation MAE (rad/s) | Peak current (A) | Steady torque SD (Nm) | Steady current SD (A) |
|---|---:|---:|---:|---:|---:|
| full_covariance_ekf | 7.955099 | 1.311428 | 1.040021 | 0.000755 | 0.001834 |
| full_covariance_load_ff | 2.788454 | 1.239991 | 1.089882 | 0.000513 | 0.001807 |
| fixed_load_q_0001 | 2.073992 | 1.141867 | 1.068887 | 0.000932 | 0.002258 |
| fixed_load_q_001 | 1.845740 | 1.157107 | 1.091740 | 0.003086 | 0.005245 |
| fixed_load_q_01 | 1.768205 | 1.178163 | 1.198989 | 0.007527 | 0.012625 |
| coherence_load_gate | 1.788631 | 1.180497 | 1.371291 | 0.002923 | 0.005451 |
| energy_load_gate | 1.690154 | 1.078498 | 1.420729 | 0.000730 | 0.002119 |
| energy_bounded_gate | 1.855539 | 1.094081 | 1.187810 | 0.000664 | 0.002009 |

## Paired Comparisons

Ratios below one favor the candidate. CI is pointwise, not multiplicity-adjusted.

### coherence_load_gate / full_covariance_load_ff

- tracking_mae_rad_s: ratio 0.6414, CI95 [0.6204, 0.6652].
- estimation_mae_rad_s: ratio 0.9520, CI95 [0.9270, 0.9778].
- peak_current_a: ratio 1.2582, CI95 [1.2364, 1.2821].
- steady_torque_std_nm: ratio 5.7020, CI95 [4.5493, 6.8515].
- steady_current_std_a: ratio 3.0174, CI95 [2.5116, 3.5262].

### coherence_load_gate / fixed_load_q_001

- tracking_mae_rad_s: ratio 0.9691, CI95 [0.9577, 0.9807].
- estimation_mae_rad_s: ratio 1.0202, CI95 [1.0062, 1.0375].
- peak_current_a: ratio 1.2561, CI95 [1.2418, 1.2707].
- steady_torque_std_nm: ratio 0.9471, CI95 [0.7621, 1.1286].
- steady_current_std_a: ratio 1.0393, CI95 [0.8795, 1.1937].

### coherence_load_gate / fixed_load_q_01

- tracking_mae_rad_s: ratio 1.0116, CI95 [1.0007, 1.0231].
- estimation_mae_rad_s: ratio 1.0020, CI95 [0.9874, 1.0180].
- peak_current_a: ratio 1.1437, CI95 [1.1372, 1.1502].
- steady_torque_std_nm: ratio 0.3884, CI95 [0.3137, 0.4621].
- steady_current_std_a: ratio 0.4318, CI95 [0.3663, 0.4947].

### energy_load_gate / full_covariance_load_ff

- tracking_mae_rad_s: ratio 0.6061, CI95 [0.5839, 0.6287].
- estimation_mae_rad_s: ratio 0.8698, CI95 [0.8440, 0.8912].
- peak_current_a: ratio 1.3036, CI95 [1.2778, 1.3313].
- steady_torque_std_nm: ratio 1.4248, CI95 [1.1067, 1.8315].
- steady_current_std_a: ratio 1.1728, CI95 [1.0348, 1.3480].

### energy_load_gate / fixed_load_q_001

- tracking_mae_rad_s: ratio 0.9157, CI95 [0.8883, 0.9453].
- estimation_mae_rad_s: ratio 0.9321, CI95 [0.8954, 0.9686].
- peak_current_a: ratio 1.3013, CI95 [1.2829, 1.3205].
- steady_torque_std_nm: ratio 0.2367, CI95 [0.1830, 0.3051].
- steady_current_std_a: ratio 0.4039, CI95 [0.3594, 0.4591].

### energy_load_gate / fixed_load_q_01

- tracking_mae_rad_s: ratio 0.9559, CI95 [0.9267, 0.9889].
- estimation_mae_rad_s: ratio 0.9154, CI95 [0.8770, 0.9531].
- peak_current_a: ratio 1.1849, CI95 [1.1771, 1.1928].
- steady_torque_std_nm: ratio 0.0970, CI95 [0.0745, 0.1258].
- steady_current_std_a: ratio 0.1678, CI95 [0.1482, 0.1919].

### energy_bounded_gate / full_covariance_load_ff

- tracking_mae_rad_s: ratio 0.6654, CI95 [0.6487, 0.6819].
- estimation_mae_rad_s: ratio 0.8823, CI95 [0.8604, 0.9004].
- peak_current_a: ratio 1.0899, CI95 [1.0785, 1.1020].
- steady_torque_std_nm: ratio 1.2954, CI95 [1.0680, 1.5812].
- steady_current_std_a: ratio 1.1122, CI95 [1.0212, 1.2271].

### energy_bounded_gate / fixed_load_q_001

- tracking_mae_rad_s: ratio 1.0053, CI95 [0.9801, 1.0336].
- estimation_mae_rad_s: ratio 0.9455, CI95 [0.9111, 0.9797].
- peak_current_a: ratio 1.0880, CI95 [1.0815, 1.0946].
- steady_torque_std_nm: ratio 0.2152, CI95 [0.1770, 0.2634].
- steady_current_std_a: ratio 0.3831, CI95 [0.3539, 0.4185].

### energy_bounded_gate / fixed_load_q_01

- tracking_mae_rad_s: ratio 1.0494, CI95 [1.0189, 1.0839].
- estimation_mae_rad_s: ratio 0.9286, CI95 [0.8922, 0.9641].
- peak_current_a: ratio 0.9907, CI95 [0.9825, 0.9987].
- steady_torque_std_nm: ratio 0.0882, CI95 [0.0721, 0.1085].
- steady_current_std_a: ratio 0.1592, CI95 [0.1457, 0.1752].

### full_covariance_load_ff / full_covariance_ekf

- tracking_mae_rad_s: ratio 0.3505, CI95 [0.3367, 0.3668].
- estimation_mae_rad_s: ratio 0.9455, CI95 [0.9255, 0.9628].
- peak_current_a: ratio 1.0479, CI95 [1.0426, 1.0532].
- steady_torque_std_nm: ratio 0.6791, CI95 [0.6697, 0.6883].
- steady_current_std_a: ratio 0.9852, CI95 [0.9760, 0.9936].

## Scope

Averaged-voltage linear plant; uncertain simulation-prior parameters, not identified hardware.
Absolute mechanical angle, PWM deadtime, switching losses, saturation, field weakening, ADC delay, fault safety and MCU runtime are not certified.
Current is alpha-beta vector magnitude, not line RMS. Steady deviations are finite-window SD, not switching ripple or THD.
