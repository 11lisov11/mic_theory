# Paired predictive-current commissioning

TRAINING ONLY: no confirmation/novelty/hardware guarantee.
128 trajectories; failures:0; infeasible:0; actual1.35A breaches:{'off': 8, 'on': 0}.

| Arm | Case | Selected slow / strong no-slow | Dense MAE change % | Peak change % | Costs pass |
|---|---|---|---:|---:|---|
| off | nominal | none_f80_q00001 / none_f0_q00001 | -43.53 | 4.46 | True |
| off | parameter_drift | none_f40_q00001 / none_f0_q00001 | -18.24 | -0.17 | True |
| off | composite | ramp_100ms_f80_q00001 / none_f0_q00001 | -31.88 | 1.56 | False |
| off | slow_composite | none_f10_q00001 / none_f0_q00001 | -5.65 | -0.21 | True |
| on | nominal | none_f80_q00001 / none_f0_q00001 | -43.70 | 1.54 | True |
| on | parameter_drift | ramp_100ms_f80_q00001 / none_f0_q00001 | -27.28 | 2.12 | True |
| on | composite | ramp_100ms_f80_q00001 / none_f0_q00001 | -32.94 | -1.15 | True |
| on | slow_composite | ramp_100ms_f80_q00001 / none_f0_q00001 | -30.56 | 2.44 | True |

One-step residuals, all on/off paired differences, host timing and rejected/failure cells are retained.
Actual-current protection cannot be inferred from a point-estimate constraint. Reference norm is not actual current.
Conditional training selections do not form a deployable law. Host SLSQP/expm timing is not MCU timing.
