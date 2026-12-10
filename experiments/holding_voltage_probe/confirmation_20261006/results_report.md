# Holding-voltage probe confirmation

NO_CONFIRMED_SINGLE_WINDOW_GAIN

7200 paired scenarios; 21600 decisions; 100 independent seed clusters; zero failures.
Synthetic DC-equilibrium average voltage is preserved by a common SVM carrier.
Frozen training-selected references: {'nominal_scale': 'forward_1', 'drift': 'reverse_0'}.

Primary adaptive-minus-fixed loss difference: -0.00084859; CI95 [-0.001792954334812226, 0.00011428560149046081].
Relative energized normalized-loss reduction: 0.0908%.
Secondary adaptive-minus-holding-SVM difference: 0.00063471; CI95 [3.6458131678650166e-06, 0.0013414054810366091].

| Method | Normalized loss | Flux phase RMSE rad | Speed RMSE rad/s | Current RMS A | Torque SD Nm | Copper energy J | Extra / total transitions |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fixed probing | 0.93475174 | 0.04248836 | 1.84197651 | 0.39938369 | 0.01039866 | 0.001170617 | 8.000 / 10.222 |
| Adaptive probing | 0.93390315 | 0.04241027 | 1.84183732 | 0.41000225 | 0.00952242 | 0.001218590 | 8.000 / 10.222 |
| Holding SVM only | 0.93326845 | 0.04226684 | 1.84225171 | 0.38647446 | 0.00517800 | 0.001145357 | 0.000 / 2.222 |

The `passive` machine-readable arm means holding-SVM only, not an all-zero-voltage relaxation.
Target phase is defined/scored only for energized flux. Speed/cost aggregates include all cases.
Do not interpret a finite-prior local estimate as absolute mechanical position or a full observability proof.
Equal useful mean voltage and extra transition count do not imply identical torque/copper costs. Sampled costs are not total-drive efficiency.
Synthetic anchors, ideal switching, one prior motor and one 350 us window remain. No causal EKF/FOC, ADC blanking or hardware validation.
Source, input and frozen-training hashes verified. Saved statistical analysis independently recomputed from raw trials.
No novelty claim, no true-state feedback, no firmware or power-equipment operation.
