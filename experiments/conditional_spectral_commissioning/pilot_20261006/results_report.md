# Conditional spectral commissioning pilot

TWO-SEED TRAINING PILOT: NO NOVELTY OR FINAL CONFIRMATION
Practical screens versus fixed80:{'adaptive_information': False, 'adaptive_command': False}.

| Case | Adaptive method | Dense MAE change vs80,% | Peak change,% | Torque SD change,% | Costs pass |
|---|---|---:|---:|---:|---|
| nominal | adaptive_information | 0.00 | 0.00 | 0.00 | True |
| nominal | adaptive_command | 60.18 | -0.65 | 1.89 | False |
| parameter_drift | adaptive_information | 0.00 | 0.00 | 0.00 | True |
| parameter_drift | adaptive_command | 45.49 | -1.27 | 10.81 | False |
| composite | adaptive_information | 0.00 | 0.00 | 0.00 | True |
| composite | adaptive_command | 27.80 | -2.25 | 4.95 | False |
| slow_composite | adaptive_information | 3.88 | 0.12 | 0.97 | False |
| slow_composite | adaptive_command | 5.82 | 1.35 | 0.83 | True |

All fixed spectra and information-only ablation retained. No case oracle/true shaft angle/future physical state.
Reference budgets are equal, not total electrical losses. Command-risk/Fisher proxies are not a tracking or calibration theorem.
