# Jointly tuned speed-loop confirmation

480 complete trials; 20 independent seed clusters, six scenarios, four trained settings.

## Selected Settings

- fixed: fixed_load_q_001_bw80
- coherence_load_gate: coherence_load_gate_bw80
- energy_load_gate: energy_load_gate_bw80
- energy_bounded_gate: energy_bounded_gate_bw80

## Aggregate Means

| Method | Speed MAE rad/s | Estimation MAE rad/s | Mean trial peak A | Steady torque SD Nm | Steady current SD A |
|---|---:|---:|---:|---:|---:|
| fixed | 1.326091 | 1.257578 | 1.293199 | 0.006112 | 0.010572 |
| coherence_load_gate | 1.312968 | 1.259432 | 1.687296 | 0.005536 | 0.009838 |
| energy_load_gate | 1.232352 | 1.171852 | 1.758397 | 0.001693 | 0.003563 |
| energy_bounded_gate | 1.270215 | 1.178738 | 1.433226 | 0.001440 | 0.003122 |

## Paired Ratios To Trained Fixed Baseline

CI95 is pointwise. CI99 is a conservative five-metric screen per comparison (bootstrap approximation), not correction over all three candidates or scenario subgroups.

### coherence_load_gate

- tracking_mae_rad_s: 0.9901; CI95 [0.9779, 1.0038]; CI99 [0.9739, 1.0078].
- estimation_mae_rad_s: 1.0015; CI95 [0.9898, 1.0160]; CI99 [0.9868, 1.0210].
- peak_current_a: 1.3047; CI95 [1.2888, 1.3191]; CI99 [1.2835, 1.3232].
- steady_torque_std_nm: 0.9058; CI95 [0.7857, 1.0229]; CI99 [0.7495, 1.0611].
- steady_current_std_a: 0.9306; CI95 [0.8179, 1.0421]; CI99 [0.7825, 1.0792].

### energy_load_gate

- tracking_mae_rad_s: 0.9293; CI95 [0.8922, 0.9631]; CI99 [0.8796, 0.9742].
- estimation_mae_rad_s: 0.9318; CI95 [0.8941, 0.9662]; CI99 [0.8808, 0.9772].
- peak_current_a: 1.3597; CI95 [1.3417, 1.3760]; CI99 [1.3355, 1.3802].
- steady_torque_std_nm: 0.2770; CI95 [0.2286, 0.3277]; CI99 [0.2159, 0.3418].
- steady_current_std_a: 0.3370; CI95 [0.2939, 0.3815]; CI99 [0.2820, 0.3933].

### energy_bounded_gate

- tracking_mae_rad_s: 0.9579; CI95 [0.9273, 0.9893]; CI99 [0.9175, 0.9989].
- estimation_mae_rad_s: 0.9373; CI95 [0.9036, 0.9687]; CI99 [0.8916, 0.9782].
- peak_current_a: 1.1083; CI95 [1.1004, 1.1166]; CI99 [1.0981, 1.1194].
- steady_torque_std_nm: 0.2356; CI95 [0.2072, 0.2652]; CI99 [0.2000, 0.2734].
- steady_current_std_a: 0.2953; CI95 [0.2719, 0.3185]; CI99 [0.2651, 0.3257].

## Limits

Averaged linear induction-machine simulation, not hardware or switching proof. Circuit/mechanical values are an AIR56B2 simulation prior. Current means alpha-beta magnitude, not line RMS. Finite-window steady deviations are not PWM THD.
Hyperparameters are selected on seeds 75200--75203 only. Confirmation seeds 76200--76219 are not used for tuning. The search is a finite declared grid, not global optimization.
