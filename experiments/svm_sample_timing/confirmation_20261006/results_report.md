# No-extra-switching ADC timing confirmation

SINGLE_WINDOW_TIMING_GAIN

7200 paired scenarios; 28800 decisions; 100 seed clusters; zero failures.
Training-selected compensated fixed rule: {'nominal_scale': 'spread', 'drift': 'spread'}.
All arms: identical SVM waveform/current/torque/copper cost; seven two-axis sampling events, including initial sample (14 scalar current values).

| Primary candidate | Fixed loss | Candidate loss | Reduction % | Difference CI97.5 |
|---|---:|---:|---:|---|
| greedy | 1.0605194 | 1.0494952 | 1.040 | [-0.0214459,-0.0006321] |
| calibration_greedy | 1.0605194 | 1.0500099 | 0.991 | [-0.0214915,0.0004405] |

| Method | Flux phase RMSE rad | Speed RMSE rad/s | Phase coverage95 | Normalized loss |
|---|---:|---:|---:|---:|
| selected_fixed | 0.048384 | 1.806727 | 0.9404 | 1.0605194 |
| greedy | 0.047122 | 1.807485 | 0.9354 | 1.0494952 |
| calibration_greedy | 0.047465 | 1.805467 | 0.9358 | 1.0500099 |
| fixed_naive | 0.048404 | 1.806431 | 0.9417 | 1.0603118 |

Hybrid vs greedy is secondary, not a separate prespecified primary screen:
{
  "candidate": "calibration_greedy",
  "baseline": "greedy",
  "seed_clusters": 100,
  "confidence": 0.95,
  "candidate_loss": 1.050009935417923,
  "baseline_loss": 1.0494952094850898,
  "difference": 0.0005147259328335468,
  "difference_interval": [
    -0.001815894459637138,
    0.0027925031161886013
  ],
  "relative_reduction_percent": -0.049045095983424325,
  "improvement_screen_passed": false
}

The fixed-naive arm has exactly the chosen fixed timestamps but omits aperture/colored-noise/settling/jitter compensation. It is an ablation, not the fair primary baseline.
Calibration weight=0.15 is frozen; this does not prove that physical/sensor-calibration combinations are novel.
Targets concern initial rotor-flux phase and speed from a synthetic prior, not absolute mechanical angle or causal closed-loop EKF/FOC.
Assumed sensor transfer/noise settings are not measured IPM/ADC characteristics. No deadtime, quantization, MCU runtime or drive efficiency has been validated.
Physical costs are exactly equal by construction for one unchanged waveform; subsequent closed-loop control can change costs and is not tested here.
The raw field adc_conversions counts two-axis sample events, not scalar converter transactions. Simultaneous channel acquisition is assumed; real ADC scheduling is not validated.
Offline design is cached per synthetic case. Do not infer per-PWM embedded deadline readiness.

## Provenance

{
  "source_input_match": true,
  "training_match": true,
  "raw_results_sha256": "d4d35d17a6dcc3c4515c42a357c8fa0905199da8685877ace8a79ca615820c40"
}
