# Control method coverage

finite repository-backed family inventory, not all possible controls worldwide

interfaces can accept estimated quantities; flags are not proof of oracle leakage

| Family | Repository implementation | Common current-only validation |
|---|---|---|
| scalar_vf | scalar_vf.py | Not certified by this inventory |
| foc_current_pi | vector_foc.py, foc_svm_key_baseline.py, current_only_speed_foc.py | Only current_only_speed_foc: averaged-voltage speed-loop/stress holdouts; not all FOC modules |
| deadbeat_current | deadbeat_current_baseline.py | Not certified by this inventory |
| dtc_hysteresis | dtc_baseline.py | Not certified by this inventory |
| dtc_voltage_reference | dtc_svm_baseline.py | Not certified by this inventory |
| fcs_mpc | fcs_mpc_baseline.py, safe_neural_horizon_pwm.py | Not certified by this inventory |
| continuous_mpc | Not implemented | Not certified by this inventory |
| sliding_mode_super_twisting | Not implemented | Not certified by this inventory |
| adrc_disturbance_observer | Not implemented | Not certified by this inventory |
| backstepping_passivity | Not implemented | Not certified by this inventory |
| h_infinity_robust | Not implemented | Not certified by this inventory |
| model_free_ultralocal | Not implemented | Not certified by this inventory |
| neural_policy | safe_neural_horizon_pwm.py, protected_ai_pwm_h1_baseline.py | Not certified by this inventory |
| adaptive_flux_loss_control | lmc_foc.py, esc_foc.py, aff_foc.py | Not certified by this inventory |
| information_seeking_probing | info_optimal_coded_pwm.py, active_belief_rotor_observer.py | Not certified by this inventory |

## Integration Rules

A common observer supplies estimated speed/flux/load to each controller. Never pass actual plant state as measured feedback. A signature accepting measured_state is compatible with an estimated-state adapter, but historical results cannot automatically be relabelled sensorless.
Nearest-vector DTC/FOC modules are not continuous SVM waveforms. Gate-level and averaged-voltage methods require separate, explicitly matched comparisons.
Open-loop V/f is a startup/control baseline, not proof of accurate shaft-speed tracking under unknown load.
Progress means executable trials with common seeds, limits, sampling and tuning budgets, not adding method names to this table.

## Evaluation Axes

Startup; standstill/very low speed; steady load; load steps; acceleration; reversal; field weakening; Rs/Rr/Lm mismatch; drift; saturation; bus variation; delays; ADC noise/quantization/outliers/dropouts; sensor degradation; computational deadline; switching/current/torque/loss tradeoffs.
For each finite experiment freeze the methods/settings and train/test cohorts. Some cross-products are incompatible and must be rejected rather than counted as completed experiments.
